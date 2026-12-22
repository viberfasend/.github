# Releasing

How viberfasend repos make releases. Repo-specific build details are in each
repo's own release doc ([table](../README.md#repos-in-the-scheme)).

## Rollout

As of 2026-12-22: this is the agreed process, not yet in use everywhere. It goes
live per repo, when that repo's own PR is merged and the
[shared rules](../repo-settings/README.md) are applied to it. Until then, follow
that repo's own release doc. clubpub-web's PR
[#22](https://github.com/viberfasend/clubpub-web/pull/22) (the `CI passed` gate)
is merged.

## A normal release

ClubPub differs in places, see [below](#differences-per-repo).

```sh
REPO=viberfasend/<repo>
```

1. Start the workflow "Release PR" on `main`:

   ```sh
   gh workflow run release-pr.yml -R $REPO --ref main -f bump=auto
   ```

   It opens or updates the PR `chore(release): X.Y.Z` from the branch
   `release/next`, with the version and a new `CHANGELOG.md` section.
2. Check the version and edit the changelog in the PR if you like:

   ```sh
   gh pr view release/next -R $REPO --web
   ```

   Running "Release PR" again replaces the branch and **overwrites your edits**.
   Do it if `main` got new commits, then edit again.
3. Merge it with the repo's merge method (`--squash` or `--rebase`):

   ```sh
   gh pr merge release/next -R $REPO --squash
   ```

   The release starts on its own only if the last commit that lands on `main`
   starts with `chore(release): `. In a **rebase** repo, an extra commit with
   your changelog edit breaks that. Either amend the release commit instead of
   adding one, or merge and then start the release by hand:
   `gh workflow run release.yml -R $REPO --ref main`.
4. Approve the environment `release` once the builds are done. In the browser:
   the `Release` run, *Review deployments*. Or:

   ```sh
   gh run list -R $REPO --workflow release.yml --limit 1
   RUN=<run id>
   gh api repos/$REPO/actions/runs/$RUN/pending_deployments --jq '.[].environment.id'
   gh api -X POST repos/$REPO/actions/runs/$RUN/pending_deployments \
     -F 'environment_ids[]=<environment id>' -f state=approved -f comment=ok
   ```
5. The workflow creates a draft release, uploads the packages, publishes it and
   thereby creates the tag `vX.Y.Z`:

   ```sh
   gh release view -R $REPO
   ```

## How the version is worked out

The last `vX.Y.Z` tag plus the biggest change in the Conventional Commits since:

| Commits | from 1.0.0 | on 0.x |
|---|---|---|
| breaking (`!`, or a `BREAKING CHANGE:` / `BREAKING-CHANGE:` footer) | major | minor |
| `feat` | minor | minor |
| `fix`, `perf` | patch | patch |

- With nothing user-facing, the workflow fails, unless you set `bump`.
- `bump` is `auto` (default), `patch`, `minor` or `major`.
- Going from 0.x to 1.0.0 happens only with `bump=major`.

The changelog follows Keep a Changelog: newest first, only user-facing changes,
breaking changes first.

## Retrying a failed release

The tag is created last, so a failed release has none.

- Runner or network problem, or an expired approval:
  `gh run rerun <run id> -R $REPO --failed`
- The fix needed a commit on `main`:
  `gh workflow run release.yml -R $REPO --ref main`. It releases the version in
  the manifest from the tip of `main`, if that version has no tag. Commits that
  came in since the release PR are included, but not in its changelog section.

A leftover draft release is replaced. A published release is never changed.

If the release PR has no checks, start CI for it:
`gh workflow run ci.yml -R $REPO --ref release/next`.

## Why it is built this way

- **A release PR, like Vite and ruff:** you see and can edit version and
  changelog before anything is public, and merging is the decision to release.
- **Only `GITHUB_TOKEN`:** no personal token, GitHub App or extra secret to
  create, rotate or leak for the release process.
- **The workflow starts CI itself:** events made with `GITHUB_TOKEN` start no
  other workflows, so the release PR would get no checks and could not be
  merged. `workflow_dispatch` is the exception, so the last step of "Release PR"
  runs `ci.yml` on the release branch.
- **The approval:** only the publishing job can write. It runs in the
  environment `release`, which allows only `main` and waits for the owner.
- **Cost:** on a normal push to `main`, only a small `plan` job on a
  GitHub-hosted runner runs, and the rest is skipped.

## The `CI passed` gate

The last job of each `ci.yml`, named exactly `CI passed`. It needs all other CI
jobs and fails if one failed or was cancelled; skipped is fine. It is the only
required check, so the [branch rules](../repo-settings/README.md) are the same
in every repo and renaming a job does not touch them.

It must report on **every** pull request, docs-only ones too, because nobody can
bypass the rule: a PR without the check can never be merged. So `ci.yml` must not
have `paths` or `paths-ignore` under `pull_request`. To save runner time, let a
cheap first job find out whether code changed and skip the expensive jobs with
`if:`. If that job fails, the gate must fail.

## Differences per repo

- **ClubPub** keeps [release-plz](https://release-plz.dev): the workflow file is
  `release-plz.yml` (`gh workflow run release-plz.yml -R viberfasend/clubpub --ref main`),
  the PR and commit are titled `chore: release vX.Y.Z` on a `release-plz-*`
  branch, there is no `bump` input, and versions follow Cargo SemVer (on 0.x,
  breaking is a minor and everything else, `feat` too, a patch). A release also
  publishes a container image. Follow
  [its release doc](https://github.com/viberfasend/clubpub/blob/main/docs/maintainers/releasing.md),
  which [PR #104](https://github.com/viberfasend/clubpub/pull/104) brings in line
  with this process.
- **clubpub-web** has no releases. Its container image is built on every push to
  `main`.

## Adding a repo to the scheme

1. `ci.yml`: add the `CI passed` job (see above), with `workflow_dispatch`, and
   no path filter on `pull_request`.
2. With releases: add `release-pr.yml`, `release.yml` and `CHANGELOG.md`, using
   the [repos above](../README.md#repos-in-the-scheme) as models. No step may
   push to `main`; build jobs get a read-only token; one last job in the
   environment `release` has `contents: write`. Write the repo's release doc.
3. Merge that PR.
4. Add the repo to [repos.json](../repo-settings/repos.json) and to the
   [table](../README.md#repos-in-the-scheme).
5. [Apply the settings](../repo-settings/README.md#how-to-run-it).
