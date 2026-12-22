# Shared branch rules and repo settings

The source of truth for how the viberfasend repos are protected.

Organization rulesets would do this on GitHub itself, but they need the Team plan
and the organization is on the free plan. So the rules live here, and
[apply.py](apply.py) copies them to each repo. A change made by hand in a repo's
settings shows up as drift.

## What is shared

- [rulesets/protect-main.json](rulesets/protect-main.json), on the default branch:
  changes only through a PR with all review threads resolved; `CI passed`
  ([what it is](../docs/releasing.md#the-ci-passed-gate)) must be green, the
  branch need not be up to date; linear history; no force push, no deletion. No
  approval is required.
- [rulesets/protect-release-tags.json](rulesets/protect-release-tags.json), for
  repos with releases: `v*` tags cannot be moved or deleted, except by admins.
  Creating them is not restricted, because the release workflow creates the tag
  with `GITHUB_TOKEN`.
- [Squash merge only](#squash-merge-everywhere), branches deleted after merge.
- Secret scanning, push protection, Dependabot security updates.
- Actions: the token is read-only by default and Actions may open pull requests.
- For repos with releases, the environment `release`: only the branch `main` may
  deploy, `andi1984` must approve and may approve their own run.

### Squash merge everywhere

Squash is the only merge method in every viberfasend repo. Merge commits and rebase merges are
switched off. A pull request becomes one commit on `main`: the PR title is its subject, the PR
description its body.

- The **PR title** decides the version and the changelog line, so it must follow Conventional
  Commits (`feat(ui): …`, `fix: …`). The workflow `pr-title.yml` checks it.
- A breaking change needs `!` in the title. A `BREAKING CHANGE:` footer counts only in the PR
  description, not in the PR's commits.
- One user-facing change per PR: a squashed PR gives one changelog line.

Repos the script doesn't cover (new ones, or without CI) get the same setting by hand:

```sh
gh api -X PATCH repos/viberfasend/<repo> \
  -F allow_squash_merge=true -F allow_rebase_merge=false -F allow_merge_commit=false \
  -f squash_merge_commit_title=PR_TITLE -f squash_merge_commit_message=PR_BODY
```

## How to run it

You need Python 3 and `gh`, logged in as an admin of the repos.

```sh
python3 repo-settings/apply.py                      # show what would change, all repos
python3 repo-settings/apply.py feedrico             # one repo
python3 repo-settings/apply.py --check              # exit 1 if anything differs
python3 repo-settings/apply.py --apply feedrico     # change it (names are required)
python3 -m unittest discover -s repo-settings       # tests, against a fake gh
```

In the output, `-` is what the repo has and `+` what it would get. `!` marks
changes that are held back. Exit code 2 means an error, or `--apply` held
something back.

An existing ruleset for the same refs (for example `main protection`) is updated
in place and renamed, so the branch is never unprotected. A second one for the
same refs is deleted afterwards, unless it has rules of its own: then the script
stops and you decide. Rulesets for other refs are left alone.

## Order: merge first, then apply

1. Merge the repo's PR that adds `CI passed` (and, with releases, the release
   workflows).
2. Make sure the check has run on a PR or commit there.
3. `python3 repo-settings/apply.py <repo>`, read the plan, then add `--apply`.
4. Update other open PRs from `main`, so they report `CI passed`.

While no `pull_request` workflow on the default branch has a `CI passed` job, or
the check has not run recently, the script does not apply `protect-main` (every
PR would be blocked for good), the `release` environment (the old release flow
may not run from `main`), or changes to an existing tag ruleset. The other
settings are applied.

## Nobody can bypass protect-main

Admins included. A broken or missing `CI passed` blocks every merge.

In an emergency an admin can still switch the ruleset off:

```sh
gh api repos/viberfasend/<repo>/rulesets --jq '.[] | "\(.id) \(.name)"'
gh api -X PUT repos/viberfasend/<repo>/rulesets/<id> -f enforcement=disabled
# fix the problem, then turn it back on:
gh api -X PUT repos/viberfasend/<repo>/rulesets/<id> -f enforcement=active
```

`--check` reports a disabled ruleset, and `--apply` turns it on again.

## Not covered

- GitHub lets admins skip the environment's approval ("Allow administrators to
  bypass configured protection rules"). The script does not change that box.
- Other settings, such as Pages, secrets and other environments.
