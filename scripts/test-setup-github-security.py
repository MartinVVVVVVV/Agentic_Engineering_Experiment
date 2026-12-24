"""Offline tests for the GitHub security setup plan (no live API calls)."""
import importlib.util
import pathlib
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location("setup", pathlib.Path(__file__).with_name("setup-github-security.py"))
setup = importlib.util.module_from_spec(spec)
spec.loader.exec_module(setup)
REPO = "example/sandbox"
SHA = "a" * 40


def fake_api(configured=False, existing=False, private=False, failed=False):
    def call(method, path, body=None, allowed=(200,)):
        assert method == "GET", "planning must never write"
        if path == "user":
            return 200, {"login": "example"}
        root = "repos/" + REPO
        if path == root:
            return 200, {"full_name": REPO, "visibility": "private" if private else "public",
                         "default_branch": "main", "permissions": {"admin": True},
                         "security_and_analysis": {key: {"status": "enabled" if configured else "disabled"}
                             for key in ("secret_scanning", "secret_scanning_push_protection")}}
        suffix = path[len(root):]
        if suffix == "/vulnerability-alerts":
            return (204 if configured else 404), None
        if suffix == "/automated-security-fixes":
            return 200, {"enabled": configured}
        if suffix == "/actions/permissions/workflow":
            return 200, {"default_workflow_permissions": "read" if configured else "write",
                         "can_approve_pull_request_reviews": not configured}
        if suffix == "/code-scanning/default-setup":
            return 200, {"state": "configured" if configured else "not-configured"}
        if suffix.startswith("/rulesets"):
            return 200, [{"id": 123}] if existing else []
        if suffix.endswith("/check-runs?per_page=100"):
            return 200, {"check_runs": [{"name": name, "conclusion": "failure" if failed else "success",
                                        "app": {"slug": "github-actions", "id": 15368}}
                                       for name in ("Repository validation", "Dependency review")]}
        if suffix.endswith("/pulls?per_page=100"):
            return 200, [{"head": {"sha": SHA}, "base": {"ref": "main"}}]
        raise AssertionError(path)
    return call


class TestPlan(unittest.TestCase):
    def test_configured_repo_no_writes(self):
        with patch.object(setup, "api", fake_api(configured=True, existing=True)):
            self.assertEqual(setup.plan(REPO, None, False)["operations"], [])

    def test_new_repo_no_ruleset_without_ci(self):
        with patch.object(setup, "api", fake_api()):
            result = setup.plan(REPO, None, False)
            self.assertEqual([x["method"] for x in result["operations"]], ["PATCH", "PUT", "PUT", "PUT"])

    def test_ruleset_uses_successful_checks_and_no_bypass(self):
        with patch.object(setup, "api", fake_api()):
            result = setup.plan(REPO, SHA, True)
            rules = result["operations"][-1]["body"]
            self.assertEqual(rules["bypass_actors"], [])
            self.assertEqual(rules["rules"][-1]["parameters"]["required_status_checks"][0]["context"], "Repository validation")

    def test_failed_check_blocks_plan(self):
        with patch.object(setup, "api", fake_api(failed=True)):
            with self.assertRaises(RuntimeError):
                setup.plan(REPO, SHA, False)

    def test_private_repo_refused(self):
        with patch.object(setup, "api", fake_api(private=True)):
            with self.assertRaises(RuntimeError):
                setup.plan(REPO, None, False)


if __name__ == "__main__":
    unittest.main()
