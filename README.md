# viberfasend/.github

The one place for what the viberfasend repos share.

- Branch rules and repo settings: [repo-settings/README.md](repo-settings/README.md)
- Releases and the `CI passed` gate: [docs/releasing.md](docs/releasing.md)
- Public organization page: [profile/](profile/README.md)
- Logo: [logo/](logo/README.md)

## Repos in the scheme

| Repo | Merge method | Releases | Its own release doc |
|---|---|---|---|
| [clubpub](https://github.com/viberfasend/clubpub) | squash | yes | [docs/maintainers/releasing.md](https://github.com/viberfasend/clubpub/blob/main/docs/maintainers/releasing.md) |
| [clubpub-web](https://github.com/viberfasend/clubpub-web) | rebase | no | none |
| [feedrico](https://github.com/viberfasend/feedrico) | rebase | yes | [docs/releasing.md](https://github.com/viberfasend/feedrico/blob/main/docs/releasing.md) |
| [primico](https://github.com/viberfasend/primico) | rebase | yes | [docs/how-to/cut-a-release.md](https://github.com/viberfasend/primico/blob/main/docs/how-to/cut-a-release.md) |
| [ferrico_dot_app](https://github.com/viberfasend/ferrico_dot_app) | rebase | yes | `docs/releasing.md`, added by [PR #140](https://github.com/viberfasend/ferrico_dot_app/pull/140) |

We use **Rebase and merge** in every viberfasend repo, also those not listed here, and never
merge commits. ClubPub squashes ([why](repo-settings/README.md#merge-methods)).

The merge methods are set in [repo-settings/repos.json](repo-settings/repos.json);
keep this table in step with it.
