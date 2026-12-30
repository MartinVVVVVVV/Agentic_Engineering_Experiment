"""Authenticate through real Keycloak and verify the isolated synthetic API."""

import json
import sys
from decimal import Decimal
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit
from uuid import uuid4

import httpx
from ae23_stack import CUSTOMER, ISSUER, MOUNT, PUBLIC_ORIGIN

from app.adviser_access import FLOW_COOKIE, SESSION_COOKIE

API = "http://127.0.0.1:8000"
ROOT = "/api/v1/workspaces"
FIXTURE = Path("/app-src/tests/fixtures/synthetic_life_pricing.json")


class LoginForm(HTMLParser):
    action: str | None = None

    def handle_starttag(self, tag, attrs):
        fields = dict(attrs)
        if tag == "form" and fields.get("id") == "kc-form-login":
            self.action = fields.get("action")


def sign_in(name):
    with httpx.Client(base_url=API, trust_env=False, timeout=10) as client:
        start = client.get("/api/v1/auth/login")
        assert start.status_code == 302
        flow = start.cookies[FLOW_COOKIE]
    with httpx.Client(trust_env=False, timeout=10) as provider:
        login_url = start.headers["location"]
        assert login_url.startswith(ISSUER + "/")
        page = provider.get(login_url)
        assert page.status_code == 200
        form = LoginForm()
        form.feed(page.text)
        assert form.action
        action = urljoin(login_url, form.action)
        assert action.startswith(ISSUER + "/")
        authorised = provider.post(
            action,
            data={
                "username": f"adviser-{name}",
                "password": (MOUNT / "password").read_text(),
            },
            headers={
                "cookie": "; ".join(
                    f"{cookie.name}={cookie.value}" for cookie in provider.cookies.jar
                )
            },
        )
        assert authorised.status_code == 302
        callback_url = authorised.headers["location"]
        assert callback_url.startswith(PUBLIC_ORIGIN + "/api/v1/auth/callback?")
        callback = urlsplit(callback_url)
    with httpx.Client(base_url=API, trust_env=False, timeout=10) as client:
        result = client.get(
            f"{callback.path}?{callback.query}",
            headers={"cookie": f"{FLOW_COOKIE}={flow}"},
        )
        assert result.status_code == 303, "Application callback failed"
        return result.cookies[SESSION_COOKIE]


def signed_client(token):
    return httpx.Client(
        base_url=API,
        trust_env=False,
        timeout=10,
        headers={"origin": PUBLIC_ORIGIN, "cookie": f"{SESSION_COOKIE}={token}"},
    )


def send(client, method, route, status=200, **kwargs):
    response = client.request(method, route, **kwargs)
    assert response.status_code == status, (
        f"{method} expected {status}, got {response.status_code}"
    )
    return response


def workspace(client, customer):
    created = send(client, "POST", ROOT, 201)
    path = created.headers["location"]
    confirmed = {"age": 35, "version": 1, "mode": "prospect"}
    if customer:
        observation = send(
            client, "POST", path + "/customer-lookup", json={"reference": CUSTOMER}
        ).json()
        assert observation["age"] == 35 and observation["freshness"] == "FRESH"
        confirmed |= {
            "mode": "customer",
            "reference": CUSTOMER,
            "observation": observation,
        }
    snapshot = send(
        client, "POST", path + "/fact-confirmations", 201, json=confirmed
    ).json()
    return path, snapshot["snapshot_id"]


def open_product(client, path, product):
    route = path + "/product-sessions"
    session = send(client, "POST", route, json={"product_id": product}).json()
    return f"{route}/{session['id']}"


def evaluate(client, product, snapshot, facts, status=200):
    return send(
        client,
        "POST",
        product + "/evaluate",
        status,
        json={"facts": facts, "snapshot_id": snapshot, "request_id": str(uuid4())},
    )


def select_preferred(client, product):
    revision = send(client, "GET", product + "/revisions").json()["revisions"][0]["id"]
    selected = send(
        client,
        "POST",
        product + "/preference",
        json={
            "revision_id": revision,
            "request_id": str(uuid4()),
            "expected_preference": None,
        },
    ).json()
    assert selected["current"]["reference"]
    return selected


def verify():
    fixture = json.loads(FIXTURE.read_text())
    defaults = fixture["defaults"]
    with (
        signed_client(sign_in("first")) as owner,
        signed_client(sign_in("second")) as foreign,
    ):
        assert send(owner, "GET", "/api/v1/auth/session").json() == {
            "adviser_id": "first"
        }
        for case in fixture["cases"]:
            reviewed = defaults | case["overrides"]
            result = send(
                owner,
                "POST",
                "/api/v1/life-quotes/evaluate",
                json={
                    "schema_version": "1.0",
                    "product_id": "SYN_TERM_LIFE",
                    "facts": reviewed,
                },
            ).json()
            assert result["status"] == "QUOTED", case["id"]
            assert (
                Decimal(result["quote"]["monthly_premium"]) * 100
                == case["expected_cents"]
            )
        print("AE23 golden API comparison: 7/7 authoritative premiums match")

        path, snapshot = workspace(owner, customer=True)
        life = open_product(owner, path, "SYN_TERM_LIFE")
        questions = evaluate(owner, life, snapshot, {}).json()
        assert questions["status"] == "INFORMATION_REQUIRED" and questions["questions"]
        quoted = evaluate(owner, life, snapshot, defaults).json()
        assert quoted["quote"]["monthly_premium"] == "390.29"
        revised = evaluate(
            owner, life, snapshot, defaults | {"cover_amount": 2_000_000}
        )
        assert revised.json()["status"] == "QUOTED"
        preferred = select_preferred(owner, life)
        original_history = send(owner, "GET", life + "/revisions").json()["revisions"]
        assert len(original_history) == 3
        assert original_history[1]["outcome"]["quote"] == quoted["quote"]

        prospect, prospect_snapshot = workspace(owner, customer=False)
        prospect_life = open_product(owner, prospect, "SYN_TERM_LIFE")
        referred = evaluate(
            owner,
            prospect_life,
            prospect_snapshot,
            defaults | {"occupation": "hazardous"},
        ).json()
        assert referred["status"] == "REFERRAL_REQUIRED" and "quote" not in referred

        endowment = open_product(owner, path, "SYN_ENDOWMENT")
        terms = {"monthly_contribution": "1000.00", "term_years": 5}
        fault = MOUNT / "endowment-unavailable"
        fault.touch()
        try:
            failure = evaluate(owner, endowment, snapshot, terms, 503)
        finally:
            fault.unlink(missing_ok=True)
        correlation = failure.headers["x-correlation-id"]
        assert failure.json()["status"] == "TECHNICAL_ERROR"
        case_path = f"{path}/processing-exceptions/{correlation}"
        assert (
            send(owner, "GET", case_path).json()["safe_code"]
            == "ENDOWMENT_TEMPORARY_OUTAGE"
        )
        send(foreign, "GET", path, 404)
        send(foreign, "GET", life + "/revisions", 404)
        send(foreign, "POST", case_path + "/retry", 404)

        resolved = send(owner, "POST", case_path + "/retry").json()
        assert resolved["state"] == "RESOLVED" and resolved["attempts"] == 1
        assert send(owner, "POST", case_path + "/retry").json() == resolved
        recovered = send(owner, "GET", endowment + "/revisions").json()["revisions"]
        assert len(recovered) == 1
        assert recovered[0]["outcome"]["quote"]["illustration"] == "60000.00"
        assert (
            send(owner, "GET", life + "/revisions").json()["revisions"]
            == original_history
        )
        assert send(owner, "GET", life + "/preference").json() == preferred
        send(owner, "POST", "/api/v1/auth/logout", 204)
        send(owner, "GET", path, 401)
    with signed_client(sign_in("first")) as resumed:
        assert send(resumed, "GET", path).json()["id"] == path.rsplit("/", 1)[1]
        assert send(resumed, "GET", life + "/preference").json() == preferred
        assert (
            send(resumed, "GET", endowment + "/revisions").json()["revisions"]
            == recovered
        )
    print(
        "AE23 real stack: Customer and prospect, questions, quote, revision, preference"
    )
    print(
        "AE23 real stack: scope denial, fault preservation, recovery and resume passed"
    )


if __name__ == "__main__":
    if sys.argv[1] == "browser":
        tokens = [sign_in("first") for _ in range(2)]
        assert len(set(tokens)) == 2
        (MOUNT / "browser-sessions.json").write_text(json.dumps(tokens))
        print("Authenticated two fresh synthetic browser sessions")
    elif sys.argv[1] == "tokens":
        tokens = [sign_in("first") for _ in range(20)]
        assert len(set(tokens)) == 20
        (MOUNT / "sessions.json").write_text(json.dumps(tokens))
        print("Authenticated 20 distinct synthetic adviser sessions")
    else:
        verify()
