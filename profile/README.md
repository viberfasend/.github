<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/viberfasend/.github/main/logo/wordmark-dark.svg">
  <img alt="viberfasend" src="https://raw.githubusercontent.com/viberfasend/.github/main/logo/wordmark-light.svg" width="480">
</picture>


**Vibe-coded side projects by [Andreas Sander](https://andi1984.dev).**

Ideas that turned into working software with an AI pair programmer in the loop.
Local-first by habit, shipped when they're useful, polished when they're fun.

</div>

---

## What lives here

Everything in this org started as a "what if…" and was built largely by talking to a coding agent. That means:

- **Fast from idea to something runnable.** Most projects went from empty repo to daily use in days, not months.
- **Real engineering underneath.** Tests, CI, ADRs, and docs where they earn their keep. Vibe-coded, not throwaway.
- **Local-first, no accounts.** Data stays on your device unless you explicitly opt into sync.
- **Scratching my own itches.** If a project is useful to you too, great. If not, that's fine as well.

## Projects

| Project | What it is | Stack | Try it |
| --- | --- | --- | --- |
| [**Ferrico**](https://github.com/viberfasend/ferrico_dot_app) | Fast, local-first bookmark manager for macOS, Linux, and Windows. Folders, tags, fuzzy search, duplicate and dead-link detection, optional Google Drive sync, browser extension, read-only Android companion. | Tauri 2 · Rust · React 19 · SQLite | [Website](https://viberfasend.github.io/ferrico_dot_app/) |
| [**Feedrico**](https://github.com/viberfasend/feedrico) | Fast, local-only desktop RSS reader. Import your OPML and read: no account, no backend, no telemetry. Everything lives in one portable Library folder you can carry around on a USB stick. Early design. | Tauri 2 · Rust · Svelte 5 · SQLite | [Website](https://viberfasend.github.io/feedrico/) |
| [**Kann ich lüften?**](https://github.com/viberfasend/kann-ich-lueften) | Should I open the windows right now? Compares *absolute* humidity inside and outside, checks for condensation on cold surfaces, and suggests how long to air the room. Installable PWA, works offline. German UI. | TypeScript · Vite · Vitest · Open-Meteo | [Open app](https://viberfasend.github.io/kann-ich-lueften/) |
| [**Racing game**](https://github.com/viberfasend/love2dgame) | 2D racing game with neuroevolution AI opponents. Started in Love2D/Lua, ported to Rust on Bevy. The pure simulation lives in its own engine-free, unit-tested crate. | Rust · Bevy 0.16 · Lua (legacy) | `cargo run` |
| [**Primico**](https://github.com/viberfasend/primico) | Local-first todo app for Android and the desktop (formerly Cadence). Importance first, due date breaks ties, with recurrence that understands both calendar rules and "n days after completion". Fully usable offline and signed out; sync is an optional sign-in against a database you control. | Kotlin · Compose Multiplatform · SQLDelight | [Website](https://viberfasend.github.io/primico/) |

## Latest releases

<!-- releases:start (written by scripts/release_timeline.py, don't edit) -->

| Date | Releases |
| --- | --- |
| 31 Dec 2026 | **Feedrico** [0.9.0](https://github.com/viberfasend/feedrico/releases/tag/v0.9.0) · **Ferrico** [0.18.3](https://github.com/viberfasend/ferrico_dot_app/releases/tag/v0.18.3) · **Primico** [4.15.2](https://github.com/viberfasend/primico/releases/tag/v4.15.2) |
| 29 Dec 2026 | **Primico** [4.15.1](https://github.com/viberfasend/primico/releases/tag/v4.15.1), [4.15.0](https://github.com/viberfasend/primico/releases/tag/v4.15.0), [4.14.0](https://github.com/viberfasend/primico/releases/tag/v4.14.0) |
| 27 Dec 2026 | **ClubPub** [0.5.0](https://github.com/viberfasend/clubpub/releases/tag/v0.5.0) |
| 23 Dec 2026 | **Feedrico** [0.8.0](https://github.com/viberfasend/feedrico/releases/tag/v0.8.0), [0.7.0](https://github.com/viberfasend/feedrico/releases/tag/v0.7.0) · **Primico** [4.13.0](https://github.com/viberfasend/primico/releases/tag/v4.13.0) |
| 22 Dec 2026 | **ClubPub** [0.4.0](https://github.com/viberfasend/clubpub/releases/tag/v0.4.0), [0.3.0](https://github.com/viberfasend/clubpub/releases/tag/v0.3.0) |
| 21 Dec 2026 | **Primico** [4.12.0](https://github.com/viberfasend/primico/releases/tag/v4.12.0) |
| 19 Dec 2026 | **ClubPub** [0.2.0](https://github.com/viberfasend/clubpub/releases/tag/v0.2.0) |
| 18 Dec 2026 | **ClubPub** [0.1.0](https://github.com/viberfasend/clubpub/releases/tag/v0.1.0) · **Primico** [4.11.0](https://github.com/viberfasend/primico/releases/tag/v4.11.0) |
| 12 Dec 2026 | **Feedrico** [0.6.1](https://github.com/viberfasend/feedrico/releases/tag/v0.6.1) |
| 11 Dec 2026 | **Feedrico** [0.6.0](https://github.com/viberfasend/feedrico/releases/tag/v0.6.0) |
| 10 Dec 2026 | **Primico** [4.10.0](https://github.com/viberfasend/primico/releases/tag/v4.10.0), [4.9.0](https://github.com/viberfasend/primico/releases/tag/v4.9.0) |
| 7 Dec 2026 | **Primico** [4.8.0](https://github.com/viberfasend/primico/releases/tag/v4.8.0) |
| 6 Dec 2026 | **Primico** [4.7.0](https://github.com/viberfasend/primico/releases/tag/v4.7.0) |

<!-- releases:end -->

## How these get built

The workflow is roughly the same across repos:

1. Describe the thing. Argue with the agent about the design until it's sane.
2. Let it write the boring parts, review the interesting ones.
3. Tests and CI from the first commit, so the next vibe session doesn't break the last one.
4. Write down decisions (ADRs) so future-me and future-agent know *why*.

Most repos carry a `CLAUDE.md` or similar agent guide that explains the architecture and commands. That file is usually the best place to start reading.

## Contributing

Issues and pull requests are welcome, but expectations should match the label on the box: these are hobby projects, maintained in evenings and weekends. Bug reports with reproduction steps get looked at. Feature ideas are read with interest and implemented on vibes.

## Elsewhere

- Blog and everything non-vibe: [andi1984.dev](https://andi1984.dev)
- Main GitHub account: [@andi1984](https://github.com/andi1984)

<div align="center">
<sub>Built with curiosity, coffee, and a very patient language model.</sub>
</div>
