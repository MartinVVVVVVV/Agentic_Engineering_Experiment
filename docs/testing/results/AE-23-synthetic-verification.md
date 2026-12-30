# AE-23 synthetic verification

Application revision `95902ba7d78faf639b3789365759a0da553b6ae7`, the verified AE-22 merge. [Jira approval 10051](https://billieblee.atlassian.net/browse/AE-23?focusedCommentId=10051) governs the disposable workload and thresholds. [AE-22 merge evidence](https://billieblee.atlassian.net/browse/AE-22?focusedCommentId=10052) records the exact prerequisites.

## Functional checks

- AE-23-01. The isolated stack with real Keycloak, PostgreSQL and synthetic HTTP mocks passed the Customer and prospect journeys, Life questions, quote revision, preferred quote selection, Endowment and authenticated resume.
- AE-23-02. The second synthetic adviser received 404 on the original workspace, revisions and retry command. The Endowment temporary outage was durably correlated. Two explicit retry submissions produced one recovered Endowment revision and retained the Life history and selected preference.
- The live Chrome keyboard-only journey passed on 30 December with fresh synthetic OIDC sessions. It checked keyboard workspace creation and prospect confirmation, the pinned Life question label and focus, native select choices, status messages, Life quote revision and preference, exact Endowment illustration, and reopening the saved Life history after logout. The browser harness waits for the confirmed workspace refresh. An earlier immediate Start Life action during that refresh lost its focus and prompt. Native dropdown type-ahead resolved the driver's selection issue while retaining the complete keyboard submission.
- The independently reviewed golden-case verifier recalculated all seven prices and verified the five pinned release files. The live authoritatively priced HTTP route matched all seven expected cent values too.

## AE-23-03 benchmark

Run on 29 December 2026 using the loopback TLS proxy, one API worker, PostgreSQL 17.12, Keycloak 26.8.4, CPython 3.13.18, Node 24.16.0 and k6 1.7.1. The host was an Intel macOS 26.0.1 workstation with Docker 29.10.2, eight virtual CPUs and 8,322,723,840 bytes of Docker VM memory. The pricing fixture SHA-256 was `7fc436dc9b0f29ee116f8de5187864caccd0b1291d66e775e8736c4529eac69f`. The manifest digest was `0858721b4082633bc885de0399fc5542d91a122e5e3ab943bdd272e2646ab874`.

The measured run completed 60 of 60 priced prospect journeys in approximately 8.46 seconds with zero unexpected failures. Twenty separate authenticated sessions ran concurrently, ten per product, with three journeys each. A separate warm-up executed one journey per product. Complete journey timing included workspace creation, prospect confirmation, product-session creation, and the requests through the first indicative quote. Authentication and human input time were outside the timed window. Life evaluation samples include the question response and the priced response.

| Measured metric | Samples | p95 | Approved limit | Result |
|---|---:|---:|---:|---|
| Life evaluation | 60 | 1,286.84 ms | ≤500 ms | Fail |
| Complete Life journey | 30 | 3,291.40 ms | ≤2,000 ms | Fail |
| Complete Endowment journey | 30 | 2,678.65 ms | ≤5,000 ms | Pass |
| Unexpected failures | 60 journeys | 0 failures | 0 failures | Pass |

k6 returned exit 99 for the two Life thresholds. The observed timings establish the miss on this local setup. Profiling and a root-cause finding remain open.

| Observation | Life evaluation | Complete Life | Complete Endowment | Endowment upstream |
|---|---:|---:|---:|---:|
| Cold, first business requests after API restart | 112.81 and 137.43 ms | 486 ms | 468 ms | 15.07 ms |
| One warm-up per product | 97.25 and 284.94 ms | 565 ms | 515 ms | 9.75 ms |
| Measured p95 | 1,286.84 ms | 3,291.40 ms | 2,678.65 ms | 536.10 ms across 30 calls |

The Life engine ran in process. The timed prospect journeys made no Customer calls. A separate functional Life referral recorded one 32 ms evaluation in the application’s audit measurements. It was outside the measured workload and has no percentile or pass verdict. Endowment upstream time spans the application's HTTP send to the isolated mock and receipt of its response. Cold observations are single journeys and have no pass threshold.

An initial cold preflight produced a Life HTTP 503 and stopped before the warm-up or measured run. The temporary directory name differed from the manifest release ID. Staging the same approved files under their release ID, then checking pricing context after API restart, corrected the fixture setup. The measured run used the original approved caps and thresholds.

The commands and isolated harness are under `backend/tests/verification/`. The Life latency acceptance criteria remain open.
