#!/usr/bin/env python3
"""Plan/apply the public synthetic sandbox GitHub baseline using local gh auth.

Run from macOS after repository creation and initial CI PR. No secrets, login,
scope expansion, paid features, visibility changes, bypasses, or merges.
"""
import argparse
import hashlib
import json
import re
import subprocess
import sys


def api(method, path, body=None, allowed=(200,)):
    cmd = ["gh", "api", "--hostname", "github.com", "--include", "--method",
           method, "-H", "Accept: application/vnd.github+json",
           "-H", "X-GitHub-Api-Version: 2022-11-28", path]
    if body is not None:
        cmd += ["--input", "-"]
    result = subprocess.run(cmd, input=json.dumps(body) if body is not None else None,
                            text=True, capture_output=True, check=False, timeout=60)
    match = re.match(r"HTTP/\S+ (\d+)[^\n]*\n", result.stdout)
    if not match or int(match[1]) not in allowed:
        raise RuntimeError(f"{method} {path}: access/API failure; inspect gh auth and settings")
    status = int(match[1])
    if result.returncode and status not in (404,):
        raise RuntimeError(f"{method} {path}: gh failed")
    payload = result.stdout.split("\n\n", 1)
    return status, json.loads(payload[1]) if len(payload) == 2 and payload[1].strip() else None


def plan(repo, ci_sha, enable_codeql):
    root = f"repos/{repo}"
    _, identity = api("GET", "user")
    _, info = api("GET", root)
    if (info.get("full_name", "").lower() != repo.lower()
            or info.get("visibility") != "public" or info.get("default_branch") != "main"
            or info.get("permissions", {}).get("admin") is not True
            or info.get("archived") or info.get("fork")):
        raise RuntimeError("Expected an admin-accessible, public, non-fork synthetic sandbox on main")
    operations, manual = [], []
    def add(method, path, body=None, allowed=(200,)):
        operations.append(dict(method=method, path=path, body=body, allowed=list(allowed)))
    security = info.get("security_and_analysis")
    if not isinstance(security, dict):
        raise RuntimeError("Security settings are not visible; cannot verify permission")
    desired = {key: {"status": "enabled"} for key in
               ("secret_scanning", "secret_scanning_push_protection")
               if security.get(key, {}).get("status") != "enabled"}
    if desired:
        add("PATCH", root, {"security_and_analysis": desired})
    status, _ = api("GET", root + "/vulnerability-alerts", allowed=(204, 404))
    if status == 404:
        add("PUT", root + "/vulnerability-alerts", allowed=(204,))
    _, fixes = api("GET", root + "/automated-security-fixes")
    if fixes.get("enabled") is not True:
        add("PUT", root + "/automated-security-fixes", allowed=(204,))
    _, workflow = api("GET", root + "/actions/permissions/workflow")
    if workflow.get("default_workflow_permissions") != "read" or workflow.get("can_approve_pull_request_reviews") is not False:
        add("PUT", root + "/actions/permissions/workflow",
            {"default_workflow_permissions": "read", "can_approve_pull_request_reviews": False}, (204,))
    _, codeql = api("GET", root + "/code-scanning/default-setup")
    if codeql.get("state") != "configured":
        if enable_codeql:
            add("PATCH", root + "/code-scanning/default-setup", {"state": "configured"}, (202,))
        else:
            manual.append("CodeQL not configured: review existing advanced setup first; explicitly opt in with --enable-codeql only for a new repo without advanced scanning.")
    _, rules = api("GET", root + "/rulesets?includes_parents=true&per_page=100")
    if rules:
        manual.append("Existing rulesets preserved: review main PR/deletion/force-push protection, no bypass, required checks, approval policy and CodeQL merge protection.")
    elif not ci_sha:
        manual.append("No ruleset: supply --ci-sha with a successful Level 0 PR head SHA to create the baseline after observing checks.")
    else:
        _, checks = api("GET", root + f"/commits/{ci_sha}/check-runs?per_page=100")
        required = []
        for name in ("Repository validation", "Dependency review"):
            matches = [c for c in checks["check_runs"] if c["name"] == name
                       and c.get("conclusion") == "success"
                       and c.get("app", {}).get("slug") == "github-actions"]
            if len(matches) != 1:
                raise RuntimeError(f"Exactly one successful GitHub Actions check required: {name}")
            required.append({"context": name, "integration_id": matches[0]["app"]["id"]})
        _, pulls = api("GET", root + f"/commits/{ci_sha}/pulls?per_page=100")
        if not any(p.get("head", {}).get("sha") == ci_sha and
                   p.get("base", {}).get("ref") == "main" for p in pulls):
            raise RuntimeError("CI SHA must be a PR head targeting main")
        add("POST", root + "/rulesets", {
            "name": "Engineering Stack Level 0", "target": "branch",
            "enforcement": "active", "bypass_actors": [],
            "conditions": {"ref_name": {"include": ["refs/heads/main"], "exclude": []}},
            "rules": [{"type": "deletion"}, {"type": "non_fast_forward"},
                      {"type": "pull_request", "parameters": {
                          "required_approving_review_count": 0,
                          "dismiss_stale_reviews_on_push": False,
                          "require_code_owner_review": False,
                          "require_last_push_approval": False,
                          "required_review_thread_resolution": True}},
                      {"type": "required_status_checks", "parameters": {
                          "strict_required_status_checks_policy": True,
                          "required_status_checks": required}}]}, (201,))
    manual += ["Verify dependency graph is enabled, Dependabot workflow/config, CodeQL scan results and code-scanning merge protection; inspect allowed Actions policy and optional AI features manually.",
               "Zero independent approvals is for a solo synthetic sandbox only; human still owns merge. Corporate projects require separately approved policy."]
    return {"identity": identity["login"], "repo": info["full_name"],
            "operations": operations, "manual": manual}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True, help="Explicit OWNER/REPO, public synthetic data only")
    parser.add_argument("--ci-sha", help="Successful Level 0 PR head SHA (for initial ruleset)")
    parser.add_argument("--enable-codeql", action="store_true", help="Only after reviewing absence of advanced CodeQL setup")
    parser.add_argument("--apply", metavar="PLAN_SHA256", help="Apply exactly the plan reviewed by the human")
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", args.repo):
        parser.error("Use OWNER/REPO")
    if args.ci_sha and not re.fullmatch(r"[0-9a-fA-F]{40}", args.ci_sha):
        parser.error("Use the full 40-character PR head SHA")
    current = plan(args.repo, args.ci_sha, args.enable_codeql)
    digest = hashlib.sha256(json.dumps(current, sort_keys=True).encode()).hexdigest()
    print(json.dumps(current, indent=2), flush=True)
    print("Plan SHA256:", digest, flush=True)
    if args.apply is None:
        return
    if args.apply != digest:
        raise RuntimeError("Plan changed or approval hash does not match; review again")
    for op in current["operations"]:
        api(op["method"], op["path"], op["body"], tuple(op["allowed"]))
        print("Applied:", op["method"], op["path"], flush=True)
    remaining = plan(args.repo, args.ci_sha, args.enable_codeql)
    print("Verification:", json.dumps(remaining, indent=2))
    if remaining["operations"]:
        raise RuntimeError("Some settings are not yet confirmed; review, do not retry blindly")
    print("API-managed settings verified; manual items still require review.")


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, OSError, ValueError, KeyError, subprocess.TimeoutExpired) as exc:
        print(f"STOP: {exc}. Re-plan and inspect before any retry.", file=sys.stderr)
        sys.exit(1)
