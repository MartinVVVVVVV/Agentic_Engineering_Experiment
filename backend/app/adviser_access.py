"""Local synthetic adviser identity and server-side session boundary."""

import os
from dataclasses import dataclass
from http import HTTPStatus
from logging import Filter, LogRecord
from secrets import compare_digest, token_urlsafe
from threading import Lock
from time import time
from typing import Annotated, Any
from urllib.parse import urlsplit

import httpx
from authlib.integrations.base_client import OAuthError
from authlib.integrations.starlette_client import OAuth
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.responses import RedirectResponse
from joserfc.errors import JoseError
from pydantic import BaseModel, TypeAdapter, ValidationError

router = APIRouter(prefix="/api/v1/auth", tags=["adviser access"])
SESSION_COOKIE = "__Host-advisorone-session"
FLOW_COOKIE = "__Host-advisorone-sign-in"
FLOW_SECONDS = 300
SESSION_SECONDS = 1800
MAX_ENTRIES = 2048
NO_STORE = {"Cache-Control": "no-store"}
CALLBACK_PATH = "/api/v1/auth/callback"


class HideSensitiveQuery(Filter):
    def filter(self, record: LogRecord) -> bool:
        args = record.args
        if isinstance(args, tuple) and len(args) == 5:
            address, method, target, version, status = args
            if isinstance(target, str) and target.startswith(
                (
                    "/api/v1/auth/",
                    "/api/v1/life-quotes/",
                    "/api/v1/workspaces",
                    "/api/v1/experiment/",
                )
            ):
                record.args = (
                    address,
                    method,
                    target.partition("?")[0],
                    version,
                    status,
                )
        return True


class AdviserRegistration(BaseModel, extra="forbid", strict=True):
    adviser_id: str
    active: bool


adviser_directory = TypeAdapter(dict[str, AdviserRegistration])


@dataclass(frozen=True)
class Settings:
    issuer: str
    origin: str
    client_id: str
    client_secret: str
    advisers: dict[str, AdviserRegistration]

    @property
    def callback_url(self) -> str:
        return f"{self.origin}{CALLBACK_PATH}"


def valid_url(value: str, *, origin: bool) -> bool:
    try:
        url = urlsplit(value)
        port = url.port
    except ValueError:
        return False
    if not url.hostname or "@" in url.netloc or url.query or url.fragment or port == 0:
        return False
    if origin:
        return url.scheme == "https" and not url.path
    loopback = url.hostname in {"localhost", "127.0.0.1", "::1"}
    return url.scheme == "https" or (url.scheme == "http" and loopback)


def load_settings() -> Settings:
    issuer = os.getenv("ADVISOR_OIDC_ISSUER", "").rstrip("/")
    origin = os.getenv("ADVISOR_PUBLIC_ORIGIN", "").rstrip("/")
    client_id = os.getenv("ADVISOR_OIDC_CLIENT_ID", "")
    client_secret = os.getenv("ADVISOR_OIDC_CLIENT_SECRET", "")
    try:
        advisers = adviser_directory.validate_json(
            os.getenv("ADVISOR_OIDC_ADVISERS", "")
        )
    except ValidationError:
        raise unavailable() from None
    if not (
        valid_url(issuer, origin=False)
        and valid_url(origin, origin=True)
        and client_id
        and client_secret
        and advisers
    ):
        raise unavailable()
    ids = {item.adviser_id for item in advisers.values()}
    if "" in advisers or "" in ids or len(ids) != len(advisers):
        raise unavailable()
    return Settings(issuer, origin, client_id, client_secret, advisers)


class ExpiringStore[T]:
    def __init__(self) -> None:
        self._items: dict[str, tuple[float, T]] = {}
        self._lock = Lock()

    def add(self, value: T, expires: float) -> str:
        with self._lock:
            now = time()
            self._items = {
                key: item for key, item in self._items.items() if item[0] > now
            }
            if len(self._items) >= MAX_ENTRIES or expires <= now:
                raise unavailable()
            key = token_urlsafe(32)
            self._items[key] = (expires, value)
            return key

    def get(self, key: str, *, consume: bool = False) -> T | None:
        with self._lock:
            item = self._items.get(key)
            if item is None:
                return None
            expires, value = item
            if consume or expires <= time():
                del self._items[key]
            return value if expires > time() else None


@dataclass
class SignIn:
    issuer: str
    origin: str
    client_id: str
    state: str
    oauth_session: dict[str, Any]


@dataclass(frozen=True)
class Session:
    issuer: str
    client_id: str
    subject: str


@dataclass(frozen=True)
class Adviser:
    adviser_id: str

    def require_owner(self, owner_id: str) -> None:
        """Check a server-loaded resource's owner before returning or changing it."""
        if self.adviser_id != owner_id:
            raise HTTPException(HTTPStatus.NOT_FOUND, "Resource not found", NO_STORE)


class AdviserSessions:
    def __init__(self) -> None:
        self.sign_ins = ExpiringStore[SignIn]()
        self.sessions = ExpiringStore[Session]()


def authentication_required() -> HTTPException:
    return HTTPException(HTTPStatus.UNAUTHORIZED, "Authentication required", NO_STORE)


def unavailable() -> HTTPException:
    return HTTPException(
        HTTPStatus.SERVICE_UNAVAILABLE, "Sign-in unavailable", NO_STORE
    )


def resolve_adviser(settings: Settings, subject: str) -> Adviser:
    entry = settings.advisers.get(subject)
    if entry is None or not entry.active:
        raise authentication_required()
    return Adviser(entry.adviser_id)


def require_adviser(request: Request) -> Adviser:
    key = request.cookies.get(SESSION_COOKIE, "")
    session = request.app.state.adviser_sessions.sessions.get(key)
    if session is None:
        raise authentication_required()
    try:
        settings = load_settings()
    except HTTPException:
        raise authentication_required() from None
    if session.issuer != settings.issuer or session.client_id != settings.client_id:
        raise authentication_required()
    return resolve_adviser(settings, session.subject)


def oauth_client(settings: Settings):
    oauth = OAuth()
    return oauth.register(
        "synthetic_adviser",
        client_id=settings.client_id,
        client_secret=settings.client_secret,
        server_metadata_url=f"{settings.issuer}/.well-known/openid-configuration",
        client_kwargs={
            "scope": "openid",
            "code_challenge_method": "S256",
            "timeout": 5.0,
            "trust_env": False,
        },
    )


def set_cookie(response: Response, name: str, value: str, max_age: int) -> None:
    response.set_cookie(
        name, value, max_age=max_age, secure=True, httponly=True, samesite="lax"
    )


@router.get("/login", include_in_schema=False)
async def login(request: Request) -> Response:
    settings = load_settings()
    flow = SignIn(
        settings.issuer, settings.origin, settings.client_id, token_urlsafe(32), {}
    )
    request.scope["session"] = flow.oauth_session
    try:
        response = await oauth_client(settings).authorize_redirect(
            request, settings.callback_url, state=flow.state
        )
    except (httpx.HTTPError, OAuthError, JoseError, ValueError):
        raise unavailable() from None
    key = request.app.state.adviser_sessions.sign_ins.add(flow, time() + FLOW_SECONDS)
    set_cookie(response, FLOW_COOKIE, key, FLOW_SECONDS)
    response.headers.update(NO_STORE)
    return response


@router.get("/callback", include_in_schema=False)
async def callback(request: Request) -> Response:
    settings = load_settings()
    state = request.query_params.get("state", "")
    code = request.query_params.get("code", "")
    stores: AdviserSessions = request.app.state.adviser_sessions
    flow = stores.sign_ins.get(request.cookies.get(FLOW_COOKIE, ""), consume=True)
    if (
        flow is None
        or not code
        or not state.isascii()
        or not compare_digest(flow.state, state)
        or (flow.issuer, flow.origin, flow.client_id)
        != (settings.issuer, settings.origin, settings.client_id)
    ):
        raise authentication_required()
    request.scope["session"] = flow.oauth_session
    try:
        token = await oauth_client(settings).authorize_access_token(
            request,
            claims_options={"iss": {"essential": True, "value": settings.issuer}},
        )
    except (httpx.TransportError, httpx.HTTPStatusError):
        raise unavailable() from None
    except (OAuthError, JoseError, ValueError):
        raise authentication_required() from None
    claims = token.get("userinfo")
    if claims is None or not isinstance(claims.get("sub"), str):
        raise authentication_required()
    audience = claims.get("aud")
    if isinstance(audience, list):
        permitted = settings.client_id in audience and (
            len(audience) == 1 or claims.get("azp") == settings.client_id
        )
    else:
        permitted = audience == settings.client_id
    if claims.get("iss") != settings.issuer or not permitted:
        raise authentication_required()
    subject = claims["sub"]
    resolve_adviser(settings, subject)
    now = time()
    expires = claims.get("exp")
    if type(expires) is not int or expires <= now:
        raise authentication_required()
    max_age = min(int(expires - now), SESSION_SECONDS)
    key = stores.sessions.add(
        Session(settings.issuer, settings.client_id, subject), now + max_age
    )
    stores.sessions.get(request.cookies.get(SESSION_COOKIE, ""), consume=True)
    response = RedirectResponse(settings.origin + "/", status_code=HTTPStatus.SEE_OTHER)
    response.headers.update(NO_STORE)
    set_cookie(response, SESSION_COOKIE, key, max_age)
    response.delete_cookie(FLOW_COOKIE, secure=True, httponly=True, samesite="lax")
    return response


@router.get("/session")
def session(
    adviser: Annotated[Adviser, Depends(require_adviser)], response: Response
) -> dict[str, str]:
    response.headers.update(NO_STORE)
    return {"adviser_id": adviser.adviser_id}


@router.post("/logout", status_code=HTTPStatus.NO_CONTENT)
def logout(request: Request) -> Response:
    require_same_origin(request)
    stores: AdviserSessions = request.app.state.adviser_sessions
    stores.sessions.get(request.cookies.get(SESSION_COOKIE, ""), consume=True)
    stores.sign_ins.get(request.cookies.get(FLOW_COOKIE, ""), consume=True)
    response = Response(status_code=HTTPStatus.NO_CONTENT, headers=NO_STORE)
    for name in (SESSION_COOKIE, FLOW_COOKIE):
        response.delete_cookie(name, secure=True, httponly=True, samesite="lax")
    return response


def require_same_origin(request: Request) -> None:
    origin = load_settings().origin
    if request.headers.getlist("origin") != [origin]:
        raise HTTPException(HTTPStatus.FORBIDDEN, "Request origin denied", NO_STORE)
