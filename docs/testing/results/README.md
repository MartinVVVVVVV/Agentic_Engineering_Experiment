# Curated test result summaries

Keep reviewed summaries, baselines, release evidence and approved exceptions here.
Store raw JUnit, coverage, k6 reports and logs in access-controlled CI artifacts;
link to the relevant run/artifact and comply with retention policy. Never commit
credentials, customer data or sensitive logs.

## Result record template
- Story/release key:
- Commit SHA / PR / CI run link:
- Environment and date:
- Commands and suites:
- RED assertion and GREEN outcome (if applicable):
- Pass / fail / skipped counts:
- Coverage line/branch, agreed thresholds, uncovered risks:
- Lint/type/format/build and security results:
- BDD/integration/E2E/k6 results and performance thresholds if applicable:
- Artifact links and retention (including failed and retest runs):
- Failure symptom, cause or hypothesis, fix and verification/regression test:
- Prevention / lessons record link (if applicable):
- Open risks, approved exceptions, reviewer/approval:
- Overall status: not run / pass / fail / blocked

Only record observed results. Copy this format into a suitably named summary
when meaningful evidence is produced.
