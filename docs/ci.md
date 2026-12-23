# CI and runners

Which runner a job uses, in every viberfasend repo. All repos with CI on Blacksmith are public, and
GitHub's standard runners are free for public repos. Blacksmith is faster, but billed per minute.

| What runs | Runner |
|---|---|
| Pull requests: your own, Dependabot's, from forks, and the release PR | GitHub-hosted |
| Workflows started by hand on a branch | GitHub-hosted |
| Docs and website builds, small helper jobs | GitHub-hosted |
| CI on `main` | Blacksmith allowed |
| Release builds | Blacksmith allowed |
| Benchmarks that need the same machine each time | Blacksmith allowed |

For a job that runs both on pull requests and on `main`:

```yaml
runs-on: ${{ github.ref == 'refs/heads/main' && 'blacksmith-4vcpu-ubuntu-2404' || 'ubuntu-latest' }}
```

On a pull request `github.ref` is `refs/pull/<number>/merge`, so the job never lands on Blacksmith.
This also keeps code from forks off paid third-party machines.

The catch: pull requests wait longer for CI, and they can't use build caches that Blacksmith runners
saved on `main`.

A private repo has only a limited number of free GitHub minutes. Check that before copying this.

## What a pull request builds

The minimum that shows the code still compiles. Everything else waits for the release.

| What runs | Builds |
|---|---|
| Pull requests | Lints, tests and one build; a second system only where the app has code for it. Never macOS |
| The release PR, or CI started by hand | Every system the app ships for |
| Release | The packages |

- **No macOS on pull requests.** GitHub's macOS runners are short: jobs wait, and are then cancelled.
- **Don't compile the same code twice** in one pull request if one job can do both.
- For a change to platform code, start the full CI by hand on the branch.

A repo without a release PR builds its packages only for the release tag.

## Dependabot

Security updates come as **one** pull request per package manager and folder, not one per package.
That needs an entry in `.github/dependabot.yml`:

```yaml
version: 2
updates:
  - package-ecosystem: npm
    directory: /
    schedule:
      interval: weekly
    # Security updates only, all in one pull request.
    open-pull-requests-limit: 0
    groups:
      security:
        applies-to: security-updates
        patterns: ["*"]
    commit-message:
      prefix: "chore(deps)"
      prefix-development: "chore(deps)"
```

`open-pull-requests-limit: 0` switches off ordinary version updates; it does not affect security
updates. The prefix keeps the PR title a valid Conventional Commit.
