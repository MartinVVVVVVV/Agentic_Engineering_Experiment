# Story-to-test traceability

| Requirement ID / RFC revision | Jira key | Acceptance criterion / Gherkin scenario | Test path | PR / commit | CI result / artifact | Status / exception |
|---|---|---|---|---|---|---|
| REQ-001, REQ-002, REQ-016 / RFC-001 v0.3 (foundation only) | AE-6 | AE-6-01, AE-6-02, AE-6-03 | `backend/tests/features/foundation.feature`, `backend/tests/acceptance/test_foundation.py`, `backend/tests/unit/test_health.py`, `frontend/tests/unit/home.test.tsx` | AE-6 foundation PR | Application foundation checks | Prepares the application and database boundaries for subsequent stories |
| REQ-001/016 / RFC-001 v0.3 | [AE-24](https://billieblee.atlassian.net/browse/AE-24) | AE-24-01/02 and AE-7-01–04; fail-closed adviser identity, scoped ownership and logout | `backend/tests/features/adviser_access.feature`, `backend/tests/unit/test_adviser_access.py`, `backend/tests/integration/test_adviser_oidc.py` | [PR #13](https://github.com/MartinVVVVVVV/Agentic_Engineering_Experiment/pull/13), `6ca180c` | [Application foundation](https://github.com/MartinVVVVVVV/Agentic_Engineering_Experiment/actions/runs/51993701795) | Merged. Independent security review evidence was not found on the PR. |
| REQ-004/008/009/013 / RFC-001 v0.3 | [AE-12](https://billieblee.atlassian.net/browse/AE-12) | AE-12-01–03; typed life questions, referral precedence and fail-closed evaluation | `backend/tests/features/life_eligibility.feature`, `backend/tests/unit/test_life_eligibility.py` | Pending | Application foundation checks | Internal domain increment. AE-12-04 awaits the life API boundary. |

Record changes, evidence and approved exceptions; Jira owns live status and story content. Keep public Git references sanitised.
