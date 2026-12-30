# AE-23 synthetic verification

[Jira approval 10051](https://billieblee.atlassian.net/browse/AE-23?focusedCommentId=10051) specifies a disposable loopback stack, 20 concurrent sessions split evenly across the products, three priced journeys per session, one warm-up per product and a two-minute measured cap. The harness targets `https://127.0.0.1:18443` only. Use the authorised commit and scope for each run.

## Disposable stack

Use a clean checkout of the verified application SHA and a separate checkout for this harness. Set `AE23_APP` and `AE23_HARNESS` to those absolute paths, respectively. Use Linux Python 3.13.18 and the application lock with uv 0.14.0 to prepare a disposable environment. Mount the parent of its `venv` directory at `/tools` so the container entry point can use `/tools/venv/bin/python`. The original run used the already locked environment from AE-22.

Create a private runtime directory with `umask 077` and `mktemp -d`. Set `AE23_RUNTIME` to the directory and generate the test fixtures and TLS certificate locally.

```sh
python3 "$AE23_HARNESS/backend/tests/verification/ae23_stack.py" prepare \
    "$AE23_APP" "$AE23_RUNTIME" "$(git -C "$AE23_APP" rev-parse HEAD)"
printf 'functional\n' > "$AE23_RUNTIME/phase"
openssl req -x509 -newkey rsa:2048 -nodes -days 1 -subj /CN=127.0.0.1 \
    -addext subjectAltName=IP:127.0.0.1 \
    -keyout "$AE23_RUNTIME/local.key" -out "$AE23_RUNTIME/local.crt"
```

Use a dedicated Docker network. Start the PostgreSQL image pinned in `tests/acceptance/test_foundation.py` with network alias `db` and `--env-file "$AE23_RUNTIME/db.env"`. Apply the eight migrations from the verified checkout in lexical order with `psql -X -U postgres -v ON_ERROR_STOP=1`. Start the Keycloak image pinned in `tests/integration/run_adviser_oidc.sh` on the same network, mount `realm.json` at `/opt/keycloak/data/import/realm.json:ro`, and run `start-dev --http-port=18080 --hostname=http://127.0.0.1:18080 --import-realm`. Publish only `127.0.0.1:18080:18080` and `127.0.0.1:18000:8000` on the Keycloak container. Give the pinned Python image the Keycloak container's network namespace. Mount the verified backend at `/app-src:ro`, the harness at `/verification:ro`, and the private runtime at `/runtime`. Set `PYTHONPATH=/app-src` and pass `--env-file "$AE23_RUNTIME/app.env"` to the Python container.

Run `/tools/venv/bin/python /verification/ae23_stack.py` with the arguments `customer`, `endowment` and `api` as separate processes in that container. The API loads the verified application, while the harness wraps HTTP calls to the two known local mock ports to record upstream elapsed milliseconds. The Endowment mock supports one local fixture switch for the explicit recovery test.

Build and start the frontend from the verified source with the locked Node and pnpm versions. Set `ADVISOR_BACKEND_ORIGIN=http://127.0.0.1:18000` and `ADVISOR_PUBLIC_ORIGIN=https://127.0.0.1:18443` at build and start. Bind Next to `127.0.0.1:18100` and run `node "$AE23_HARNESS/backend/tests/verification/ae23_proxy.mjs" "$AE23_RUNTIME"`. Keep the generated credentials, cookies, certificate and raw run artifacts in the private runtime.

## Verification commands

- Authenticate 20 separate synthetic sessions with `docker exec <api-container> /tools/venv/bin/python /verification/ae23_api.py tokens`. This uses the real application OIDC flow and the disposable Keycloak realm.
- Inspect the measured configuration with `k6 inspect -e AE23_PHASE=measured -e AE23_RUNTIME="$AE23_RUNTIME" backend/tests/verification/ae23_k6.js` from the harness checkout. Run `k6 run --quiet` with the same arguments for the `cold`, `warmup` and `measured` phases, setting `$AE23_RUNTIME/phase` to the corresponding name before each. A cold phase uses the first business calls after API startup. Authentication takes place before the timer. The complete timer covers workspace creation, prospect confirmation, product session creation, and the business requests through the first quote. Life evaluation samples include both the question and pricing responses. The quoted fixture values are checked on every journey.
- Set the phase marker to `functional`. Run `docker exec <api-container> /tools/venv/bin/python /verification/ae23_api.py verify` then generate two fresh OIDC sessions with `docker exec <api-container> /tools/venv/bin/python /verification/ae23_api.py browser` and run `node backend/tests/verification/ae23_browser.mjs "$AE23_RUNTIME"`. If Chrome is installed in a different location, set `AE23_CHROME`. Run these sequentially because the API test briefly switches the Endowment fixture into its controlled failure mode.
- Retain only sanitised result summaries. Stop the disposable frontend, proxy and containers, remove their test network, and clear their runtime credentials after collecting the evidence.
