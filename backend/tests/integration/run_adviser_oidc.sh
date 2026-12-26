#!/usr/bin/env bash
set -euo pipefail

backend=$(cd "$(dirname "$0")/../.." && pwd -P)
project=$(dirname "$backend")
fixture=$(mktemp -d)
provider=""
cleanup() {
  if [[ -n "$provider" ]]; then docker rm -f "$provider" >/dev/null; fi
  rm -f "$fixture/realm.json"
  rmdir "$fixture"
}
trap cleanup EXIT

export AE24_TEST_OIDC_ISSUER=http://127.0.0.1:8080/realms/advisorone
export AE24_TEST_OIDC_CLIENT_SECRET
export AE24_TEST_OIDC_PASSWORD
AE24_TEST_OIDC_CLIENT_SECRET=$(python3 -c 'import secrets; print(secrets.token_urlsafe(32))')
AE24_TEST_OIDC_PASSWORD=$(python3 -c 'import secrets; print(secrets.token_urlsafe(32))')

python3 - "$fixture/realm.json" <<'PY'
import json
import os
import sys
from pathlib import Path

realm = {
    'realm': 'advisorone',
    'enabled': True,
    'sslRequired': 'none',
    'clients': [{
        'clientId': 'advisorone',
        'enabled': True,
        'secret': os.environ['AE24_TEST_OIDC_CLIENT_SECRET'],
        'standardFlowEnabled': True,
        'directAccessGrantsEnabled': False,
        'redirectUris': ['https://advisorone.test/api/v1/auth/callback'],
        'attributes': {'pkce.code.challenge.method': 'S256'},
    }],
    'users': [{
        'id': f'00000000-0000-4000-8000-00000000000{index}',
        'username': f'adviser-{name}',
        'firstName': 'Synthetic',
        'lastName': name,
        'email': f'{name}@advisorone.test',
        'enabled': True,
        'credentials': [{
            'type': 'password',
            'value': os.environ['AE24_TEST_OIDC_PASSWORD'],
            'temporary': False,
        }],
    } for index, name in enumerate(('first', 'second'), 1)],
}
Path(sys.argv[1]).write_text(json.dumps(realm), encoding='utf-8')
PY

provider=$(docker run --detach \
  -v "$fixture/realm.json:/opt/keycloak/data/import/realm.json:ro" \
  quay.io/keycloak/keycloak:26.8.4@sha256:d6fa62cdbf02f731d58ecc23d26dc90d3696a7bd839d6452189ad19b454bb165 \
  start-dev --hostname=http://127.0.0.1:8080 --import-realm)

docker run --rm --network "container:$provider" \
  --env AE24_TEST_OIDC_ISSUER --env AE24_TEST_OIDC_CLIENT_SECRET --env AE24_TEST_OIDC_PASSWORD \
  -v "$project:/project:ro" -w /project/backend \
  python:3.13.18-slim-bookworm@sha256:e7eb637a371cde6969075753238611dfda78dc9eeea4b5790708ebf4f1addee7 \
  sh -ec '
python -m pip install --disable-pip-version-check --only-binary=:all: uv==0.14.0
export UV_PROJECT_ENVIRONMENT=/tmp/advisor-venv
export RUFF_CACHE_DIR=/tmp/ruff-cache
export PYTHONDONTWRITEBYTECODE=1
uv sync --locked --no-build
python - <<"PY"
import os
import time
import urllib.error
import urllib.request

url = os.environ["AE24_TEST_OIDC_ISSUER"] + "/.well-known/openid-configuration"
deadline = time.monotonic() + 90
while time.monotonic() < deadline:
    try:
        with urllib.request.urlopen(url, timeout=2) as response:
            if response.status == 200:
                break
    except (OSError, urllib.error.URLError):
        time.sleep(1)
else:
    raise SystemExit("Disposable identity provider did not become ready")
PY
uv run --no-sync ruff check app tests
uv run --no-sync ruff format --check app tests
export COVERAGE_FILE=/tmp/ae24.coverage
uv run --no-sync pytest -p no:cacheprovider tests/unit --cov=app --cov-branch --cov-fail-under=80
uv run --no-sync pytest -p no:cacheprovider \
  tests/acceptance/test_adviser_access.py tests/integration/test_adviser_oidc.py -q
'
