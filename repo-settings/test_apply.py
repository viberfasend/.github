"""Runs apply.py against a fake `gh`: python3 -m unittest discover -s repo-settings"""

import base64
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent

# Keeps the repo's state in $FAKE_STATE and records every write.
FAKE_GH = r'''#!/usr/bin/env python3
import json, os, sys
args = sys.argv[1:]
method, path = args[2], args[3]
body = json.load(sys.stdin) if "--input" in args else None
file = os.environ["FAKE_STATE"]
state = json.load(open(file))
base = "repos/viberfasend/feedrico"

def save():
    json.dump(state, open(file, "w"))

def answer(value):
    print(json.dumps(value))
    sys.exit(0)

def not_found():
    sys.stderr.write("gh: Not Found (HTTP 404)\n")
    sys.exit(1)

if method != "GET":
    state["writes"].append([method, path, body])
    env = f"{base}/environments/release"
    if path == base:
        for key, value in body.items():
            if key == "security_and_analysis":
                state["repo"][key].update(value)
            else:
                state["repo"][key] = value
    elif path.endswith("/automated-security-fixes"):
        state["fixes"] = True
    elif path.endswith("/actions/permissions/workflow"):
        state["actions"] = body
    elif path == env:
        rule = {"type": "required_reviewers", "prevent_self_review": body["prevent_self_review"],
                "reviewers": [{"reviewer": {"login": "andi1984"}}]}
        state["env"] = {"protection_rules": [rule],
                        "deployment_branch_policy": body["deployment_branch_policy"]}
    elif path == f"{env}/deployment-branch-policies":
        state["policies"].append(dict(body, id=2))
    elif path.startswith(f"{env}/deployment-branch-policies/"):
        state["policies"] = [p for p in state["policies"] if str(p["id"]) != path.split("/")[-1]]
    elif path == f"{base}/rulesets":
        state["rulesets"].append(dict(body, id=100 + len(state["rulesets"])))
    elif path.startswith(f"{base}/rulesets/"):
        wanted = int(path.split("/")[-1])
        state["rulesets"] = [r for r in state["rulesets"] if r["id"] != wanted] + (
            [dict(body, id=wanted)] if method == "PUT" else [])
    save()
    sys.exit(0)

plain = path.split("?")[0]
if plain == base: answer(state["repo"])
if plain == f"{base}/automated-security-fixes": answer({"enabled": state["fixes"], "paused": False})
if plain == f"{base}/actions/permissions/workflow": answer(state["actions"])
if plain == f"{base}/environments/release":
    answer(state["env"]) if state["env"] else not_found()
if plain == f"{base}/environments/release/deployment-branch-policies":
    answer({"branch_policies": state["policies"]})
if plain == "users/andi1984": answer({"id": 1077917})
if plain == f"{base}/rulesets": answer([{"id": r["id"]} for r in state["rulesets"]])
if plain.startswith(f"{base}/rulesets/"):
    answer(next(r for r in state["rulesets"] if str(r["id"]) == plain.split("/")[-1]))
if plain == f"{base}/contents/.github/workflows":
    answer([{"name": "ci.yml", "path": ".github/workflows/ci.yml"}])
if plain == f"{base}/contents/.github/workflows/ci.yml": answer({"content": state["workflow"]})
if plain == f"{base}/pulls": answer([{"head": {"sha": "abc"}}])
if plain == f"{base}/commits": answer([{"sha": "def"}])
if plain.endswith("/check-runs"): answer({"total_count": state["check_runs"]})
sys.stderr.write(f"unexpected {method} {path}\n")
sys.exit(1)
'''

WORKFLOW = "on:\n  pull_request:\njobs:\n  gate:\n    name: CI passed\n"


def old_ruleset(number=1, name="main protection", extra=()):
    return {
        "id": number, "name": name, "target": "branch", "enforcement": "active",
        "conditions": {"ref_name": {"include": ["~DEFAULT_BRANCH"], "exclude": []}},
        "bypass_actors": [{"actor_id": 5, "actor_type": "RepositoryRole", "bypass_mode": "always"}],
        "rules": [{"type": "deletion"}, *({"type": kind} for kind in extra)],
    }


class ApplyTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dir = Path(temp.name)
        gh = self.dir / "gh"
        gh.write_text(FAKE_GH)
        gh.chmod(0o755)
        off = {"status": "disabled"}
        self.state = {
            "writes": [],
            "repo": {
                "default_branch": "main", "allow_squash_merge": True, "allow_rebase_merge": True,
                "allow_merge_commit": True, "delete_branch_on_merge": False,
                "squash_merge_commit_title": "COMMIT_OR_PR_TITLE",
                "squash_merge_commit_message": "COMMIT_MESSAGES",
                "security_and_analysis": {"secret_scanning": off,
                                          "secret_scanning_push_protection": off},
            },
            "fixes": False,
            "actions": {"default_workflow_permissions": "write",
                        "can_approve_pull_request_reviews": False},
            "env": {"protection_rules": [],
                    "deployment_branch_policy": {"custom_branch_policies": True}},
            "policies": [{"id": 1, "name": "v*", "type": "tag"}],
            "rulesets": [old_ruleset()],
            "workflow": base64.b64encode(WORKFLOW.encode()).decode(),
            "check_runs": 1,
        }

    def run_script(self, *args):
        file = self.dir / "state.json"
        file.write_text(json.dumps(self.state))
        env = dict(os.environ, FAKE_STATE=str(file), PATH=f"{self.dir}:{os.environ['PATH']}")
        run = subprocess.run([sys.executable, str(HERE / "apply.py"), "feedrico", *args],
                             env=env, capture_output=True, text=True)
        self.state = json.loads(file.read_text())
        return run

    def writes(self):
        return [(method, path.removeprefix("repos/viberfasend/feedrico"))
                for method, path, _ in self.state["writes"]]

    def test_plan_and_check_write_nothing(self):
        self.assertEqual(self.run_script().returncode, 0)
        self.assertEqual(self.run_script("--check").returncode, 1)
        self.assertEqual(self.writes(), [])

    def test_apply_then_no_drift(self):
        run = self.run_script("--apply")
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        # The old ruleset is updated in place: never deleted, no second one for `main`.
        self.assertIn(("PUT", "/rulesets/1"), self.writes())
        self.assertNotIn("DELETE /rulesets/1", [f"{m} {p}" for m, p in self.writes()])
        self.assertEqual(sorted(r["name"] for r in self.state["rulesets"]),
                         ["protect-main", "protect-release-tags"])
        self.assertEqual([p["name"] for p in self.state["policies"]], ["main"])
        self.assertFalse(self.state["repo"]["allow_merge_commit"])
        self.assertFalse(self.state["repo"]["allow_rebase_merge"])
        self.assertTrue(self.state["repo"]["allow_squash_merge"])
        self.assertEqual(self.state["repo"]["squash_merge_commit_title"], "PR_TITLE")

        self.state["writes"] = []
        again = self.run_script("--apply")
        self.assertEqual(again.returncode, 0)
        self.assertIn("no differences", again.stdout)
        self.assertEqual(self.writes(), [])
        self.assertEqual(self.run_script("--check").returncode, 0)

    def assert_held_back(self):
        run = self.run_script("--apply")
        self.assertEqual(run.returncode, 2, run.stdout)
        self.assertIn("protect-main is NOT applied", run.stdout)
        self.assertEqual(self.state["rulesets"][0], old_ruleset())
        self.assertEqual([p["name"] for p in self.state["policies"]], ["v*"])
        self.assertNotIn(("PUT", "/environments/release"), self.writes())

    def test_refuses_when_the_check_was_never_seen(self):
        self.state["check_runs"] = 0
        self.assert_held_back()

    def test_refuses_when_the_gate_is_not_on_main(self):
        self.state["workflow"] = base64.b64encode(b"on:\n  pull_request:\n").decode()
        self.assert_held_back()

    def test_keeps_an_old_tag_ruleset_until_the_gate_is_there(self):
        old = {"id": 7, "name": "protect-release-tags", "target": "tag", "enforcement": "active",
               "conditions": {"ref_name": {"include": ["refs/tags/v*"], "exclude": []}},
               "bypass_actors": [], "rules": [{"type": "creation"}]}
        self.state["rulesets"].append(old)
        self.state["check_runs"] = 0
        run = self.run_script("--apply")
        self.assertIn("protect-release-tags is NOT applied", run.stdout)
        self.assertIn(old, self.state["rulesets"])

    def test_deletes_a_weaker_duplicate_after_the_update(self):
        self.state["rulesets"] = [old_ruleset(2), old_ruleset(3, "protect-main")]
        self.assertEqual(self.run_script("--apply").returncode, 0)
        writes = self.writes()
        self.assertLess(writes.index(("PUT", "/rulesets/3")), writes.index(("DELETE", "/rulesets/2")))

    def test_keeps_a_duplicate_with_rules_of_its_own(self):
        self.state["rulesets"] = [old_ruleset(2), old_ruleset(3, "signed", ["required_signatures"])]
        run = self.run_script("--apply")
        self.assertEqual(run.returncode, 2)
        self.assertIn("required_signatures", run.stdout)
        self.assertEqual(self.writes(), [])

    def test_apply_needs_names(self):
        run = subprocess.run([sys.executable, str(HERE / "apply.py"), "--apply"], capture_output=True)
        self.assertEqual(run.returncode, 2)


if __name__ == "__main__":
    unittest.main()
