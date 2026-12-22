#!/usr/bin/env python3
"""Compare the repos in repos.json with the shared settings, and apply them with --apply.

Needs `gh`, logged in as an admin of the repos. See README.md.
"""

import argparse
import base64
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
GATE = "CI passed"
ACTIONS_APP_ID = 15368


class Failed(Exception):
    pass


def api(path, method="GET", body=None, missing_ok=False):
    """Call the GitHub API. Returns None for a 404 when missing_ok, {} for an empty answer."""
    args = ["gh", "api", "--method", method, path]
    if body is not None:
        args += ["--input", "-"]
    run = subprocess.run(
        args,
        input=None if body is None else json.dumps(body),
        capture_output=True,
        text=True,
    )
    if run.returncode != 0:
        if missing_ok and "HTTP 404" in run.stderr:
            return None
        raise Failed(f"{method} {path}: {run.stderr.strip() or run.stdout.strip()}")
    return json.loads(run.stdout) if run.stdout.strip() else {}


class Change:
    def __init__(self, what, old, new, calls):
        self.what, self.old, self.new = what, old, new
        self.calls = calls  # [(method, path, body)], run in this order


# --- repo, security and Actions settings ------------------------------------


def repo_changes(base, repo, config):
    info = api(base)
    squash = config["merge"] == "squash"
    wanted = {
        "allow_squash_merge": squash,
        "allow_rebase_merge": not squash,
        "allow_merge_commit": False,
        "delete_branch_on_merge": True,
    }
    if squash:
        wanted["squash_merge_commit_title"] = "PR_TITLE"
        wanted["squash_merge_commit_message"] = "PR_BODY"
    missing = [key for key in wanted if key not in info]
    if missing or "security_and_analysis" not in info:
        raise Failed(f"{repo}: cannot read the settings. Is `gh` logged in as an admin?")

    changes = []
    drift = {key: value for key, value in wanted.items() if info[key] != value}
    if drift:
        # One PATCH: GitHub rejects some of these values when sent one by one.
        call = ("PATCH", base, wanted)
        for index, (key, value) in enumerate(drift.items()):
            changes.append(Change(key, info[key], value, [call] if index == 0 else []))

    security = info["security_and_analysis"]
    for key in ("secret_scanning", "secret_scanning_push_protection"):
        status = security.get(key, {}).get("status")
        if status != "enabled":
            body = {"security_and_analysis": {key: {"status": "enabled"}}}
            changes.append(Change(key, status, "enabled", [("PATCH", base, body)]))

    fixes = api(f"{base}/automated-security-fixes", missing_ok=True) or {}
    if not fixes.get("enabled") or fixes.get("paused"):
        calls = [
            # Security updates need the alerts to be on first.
            ("PUT", f"{base}/vulnerability-alerts", None),
            ("PUT", f"{base}/automated-security-fixes", None),
        ]
        old = "paused" if fixes.get("paused") else "disabled"
        changes.append(Change("dependabot_security_updates", old, "enabled", calls))

    path = f"{base}/actions/permissions/workflow"
    actions = api(path)
    wanted = {"default_workflow_permissions": "read", "can_approve_pull_request_reviews": True}
    drift = [key for key, value in wanted.items() if actions.get(key) != value]
    for index, key in enumerate(drift):
        calls = [("PUT", path, wanted)] if index == 0 else []
        changes.append(Change(f"actions.{key}", actions.get(key), wanted[key], calls))
    return info["default_branch"], changes


# --- the `release` environment ----------------------------------------------


def environment_changes(base, reviewer):
    path = f"{base}/environments/release"
    env = api(path, missing_ok=True)
    rules = {rule["type"]: rule for rule in (env or {}).get("protection_rules", [])}
    review = rules.get("required_reviewers", {})
    reviewers = [entry["reviewer"].get("login") or entry["reviewer"].get("slug")
                 for entry in review.get("reviewers", [])]
    custom = bool(((env or {}).get("deployment_branch_policy") or {}).get("custom_branch_policies"))
    policies = []
    if custom:
        policies = api(f"{path}/deployment-branch-policies?per_page=100")["branch_policies"]
    current = [f"{p.get('type', 'branch')}:{p['name']}" for p in policies]

    protect = (env is None or reviewers != [reviewer]
               or review.get("prevent_self_review") is not False or not custom)
    if not protect and current == ["branch:main"]:
        return []

    calls = []
    if protect:
        body = {
            # PUT replaces the protection rules, so carry the wait timer over.
            "wait_timer": rules.get("wait_timer", {}).get("wait_timer", 0),
            "prevent_self_review": False,
            "reviewers": [{"type": "User", "id": api(f"users/{reviewer}")["id"]}],
            "deployment_branch_policy": {"protected_branches": False, "custom_branch_policies": True},
        }
        calls.append(("PUT", path, body))
    if "branch:main" not in current:
        calls.append(("POST", f"{path}/deployment-branch-policies", {"name": "main", "type": "branch"}))
    calls += [("DELETE", f"{path}/deployment-branch-policies/{p['id']}", None)
              for p, name in zip(policies, current) if name != "branch:main"]

    old = "missing" if env is None else (
        f"reviewers={reviewers} prevent_self_review={review.get('prevent_self_review')} "
        f"deploy={current if custom else 'any or protected branches'}")
    new = f"reviewers={[reviewer]} prevent_self_review=False deploy=['branch:main']"
    return [Change("environment release", old, new, calls)]


# --- rulesets ----------------------------------------------------------------


def refs(ruleset, default_branch):
    """The refs a ruleset targets, with the two spellings of the default branch made equal."""
    names = (ruleset.get("conditions") or {}).get("ref_name") or {}
    same = f"refs/heads/{default_branch}"
    return tuple(
        sorted("~DEFAULT_BRANCH" if ref == same else ref for ref in names.get(key, []))
        for key in ("include", "exclude")
    )


def differences(wanted, actual, default_branch):
    """What differs, as (name, old, new). Extra parameters GitHub adds are ignored."""
    found = []
    for key in ("name", "enforcement"):
        if actual.get(key) != wanted[key]:
            found.append((key, actual.get(key), wanted[key]))
    if refs(actual, default_branch) != refs(wanted, default_branch):
        found.append(("conditions", actual.get("conditions"), wanted["conditions"]))

    def actors(ruleset):
        return sorted((a["actor_type"], a.get("actor_id") or 0, a["bypass_mode"])
                      for a in ruleset["bypass_actors"])

    if "bypass_actors" not in actual:
        raise Failed("cannot read bypass actors. Is `gh` logged in as an admin?")
    if actors(actual) != actors(wanted):
        found.append(("bypass_actors", actors(actual), actors(wanted)))

    old_rules = {rule["type"]: rule.get("parameters", {}) for rule in actual["rules"]}
    new_rules = {rule["type"]: rule.get("parameters", {}) for rule in wanted["rules"]}
    for kind in sorted(old_rules.keys() | new_rules.keys()):
        if kind not in old_rules:
            found.append((f"rule {kind}", "absent", new_rules[kind] or "present"))
        elif kind not in new_rules:
            found.append((f"rule {kind}", old_rules[kind] or "present", "absent"))
        else:
            for key, value in new_rules[kind].items():
                old = old_rules[kind].get(key)
                if canonical(old) != canonical(value):
                    found.append((f"rule {kind}.{key}", old, value))
    return found


def canonical(value):
    if isinstance(value, list):
        return sorted(json.dumps(item, sort_keys=True) for item in value)
    return json.dumps(value, sort_keys=True)


def ruleset_changes(base, wanted, existing, default_branch):
    """Plan one shared ruleset. `existing` holds the repo's rulesets in full."""
    name = wanted["name"]
    same = [r for r in existing
            if r["target"] == wanted["target"]
            and refs(r, default_branch) == refs(wanted, default_branch)]
    for other in existing:
        if other["name"] == name and other not in same:
            raise Failed(f"ruleset '{name}' exists but targets other refs; fix it by hand")

    if not same:
        call = ("POST", f"{base}/rulesets", wanted)
        return [Change(f"ruleset {name}", "absent", "created", [call])]

    same.sort(key=lambda r: (r["name"] != name, r["id"]))
    keep, extra = same[0], same[1:]
    changes = []
    found = differences(wanted, keep, default_branch)
    for index, (key, old, new) in enumerate(found):
        calls = [("PUT", f"{base}/rulesets/{keep['id']}", wanted)] if index == 0 else []
        changes.append(Change(f"ruleset {keep['name']}: {key}", old, new, calls))

    # Duplicates go last, after the kept one is in place. One with a rule of its own stays.
    known = {rule["type"] for rule in wanted["rules"]}
    for duplicate in extra:
        own = sorted({rule["type"] for rule in duplicate["rules"]} - known)
        if own:
            raise Failed(f"ruleset '{duplicate['name']}' targets the same refs as '{name}' and "
                         f"has other rules ({', '.join(own)}); merge or delete it by hand")
        call = ("DELETE", f"{base}/rulesets/{duplicate['id']}", None)
        changes.append(Change(f"ruleset {duplicate['name']}", "duplicate", "deleted", [call]))
    return changes


# --- the CI gate -------------------------------------------------------------


def gate_problem(base, default_branch):
    """Why requiring `CI passed` would block pull requests, or None if it would not."""
    job = re.compile(rf"""^[ \t]+name:[ \t]*(['"]?){GATE}\1[ \t]*(#.*)?$""", re.M)
    listing = api(f"{base}/contents/.github/workflows?ref={default_branch}", missing_ok=True) or []
    for entry in listing:
        if not entry["name"].endswith((".yml", ".yaml")):
            continue
        content = api(f"{base}/contents/{entry['path']}?ref={default_branch}")["content"]
        text = base64.b64decode(content).decode()
        if job.search(text) and re.search(r"\bpull_request\b", text):
            break
    else:
        return f"no pull_request workflow on {default_branch} has a job named '{GATE}'"

    def shas():
        for pull in api(f"{base}/pulls?state=all&sort=updated&direction=desc&per_page=10"):
            yield pull["head"]["sha"]
        for commit in api(f"{base}/commits?sha={default_branch}&per_page=10"):
            yield commit["sha"]

    query = f"check_name={GATE.replace(' ', '%20')}&app_id={ACTIONS_APP_ID}"
    for sha in shas():
        if api(f"{base}/commits/{sha}/check-runs?{query}")["total_count"]:
            return None
    return f"the check '{GATE}' has not run on a recent pull request or commit"


# --- one repo ----------------------------------------------------------------


def plan(repo, settings):
    """Returns (changes, blocked). `blocked` lists what must wait, and why."""
    config = settings["repos"][repo]
    base = f"repos/{settings['owner']}/{repo}"
    default_branch, changes = repo_changes(base, repo, config)

    existing = [api(f"{base}/rulesets/{r['id']}")
                for r in api(f"{base}/rulesets?includes_parents=false&per_page=100")]

    def shared(file):
        wanted = json.loads((HERE / "rulesets" / file).read_text())
        return ruleset_changes(base, wanted, existing, default_branch)

    environment = []
    if config["releases"]:
        environment = environment_changes(base, settings["release_reviewer"])
    protect = shared("protect-main.json")

    blocked = []
    problem = gate_problem(base, default_branch) if protect or environment else None
    if problem:
        # The repo's PR that adds the gate also moves its releases to `main`.
        if environment:
            blocked.append(("environment release", problem, environment))
            environment = []
        if protect:
            blocked.append(("protect-main", problem, protect))
            protect = []

    changes += environment
    if config["releases"]:
        tags = shared("protect-release-tags.json")
        # A new tag ruleset only adds protection. Changing an old one may loosen it
        # (the old release flow can restrict who creates tags), so that waits too.
        if tags and any(r["target"] == "tag" for r in existing):
            problem = problem or gate_problem(base, default_branch)
            if problem:
                blocked.append(("protect-release-tags", problem, tags))
                tags = []
        changes += tags
    return changes + protect, blocked


def show(change, mark=" "):
    print(f" {mark} {change.what}")
    print(f"     - {json.dumps(change.old)}")
    print(f"     + {json.dumps(change.new)}")


def main():
    settings = json.loads((HERE / "repos.json").read_text())
    parser = argparse.ArgumentParser(description="Compare or apply the shared repo settings.")
    parser.add_argument("repos", nargs="*", help="repo names from repos.json (default: all)")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--apply", action="store_true", help="change the repos named")
    mode.add_argument("--check", action="store_true", help="exit 1 if any repo differs")
    args = parser.parse_args()
    unknown = [r for r in args.repos if r not in settings["repos"]]
    if unknown:
        parser.error(f"not in repos.json: {', '.join(unknown)}")
    if args.apply and not args.repos:
        parser.error("--apply needs repo names")

    drift = refused = failed = False
    for repo in args.repos or settings["repos"]:
        print(f"== {settings['owner']}/{repo}")
        try:
            changes, blocked = plan(repo, settings)
            for change in changes:
                show(change)
            for what, problem, held in blocked:
                print(f" ! {what} is NOT applied: {problem}. It would change:")
                for change in held:
                    show(change, "!")
            if not changes and not blocked:
                print("   no differences")
            drift = drift or bool(changes or blocked)
            refused = refused or bool(blocked)
            if args.apply:
                for change in changes:
                    for method, path, body in change.calls:
                        api(path, method, body)
                if changes:
                    print("   applied")
        except Failed as error:
            failed = True
            print(f" ! error: {error}")

    if failed or (args.apply and refused):
        return 2
    return 1 if args.check and drift else 0


if __name__ == "__main__":
    sys.exit(main())
