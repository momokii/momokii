# Theme-Aware Dashboard & Spacing — Verification Notes

**Date:** 2026-12-16 (UTC)  
**Context:** fixing the dark-only dashboard clashing on GitHub's light theme and tightening the gaps between README blocks.  
**Method:** live GitHub profile HTML/JS inspection, a Playwright session against `github.com/momokii` under light/dark emulation, the local render palette contrast check, and local Chromium screenshots of the light/dark previews. A delegated research run failed with a network error (`EAI_AGAIN opencode.ai`); these checks were done locally instead.

## 1. Light/dark pictures follow the GitHub theme

- GitHub Docs recommend the `<picture>` + `prefers-color-scheme` pattern for README images: [Quickstart for writing on GitHub](https://docs.github.com/en/get-started/writing-on-github/getting-started-with-writing-and-formatting-on-github/quickstart-for-writing-on-github).
- Live profile HTML renders the source as `<themed-picture data-catalyst-inline="true"><picture>...` with the raw `srcset` URLs preserved (not rewritten through Camo).
- The live `<themed-picture>` custom element (read from `customElements.get('themed-picture')` in the page, loaded from GitHub's `core-4d75a05512c789b8.js` bundle) reads `html[data-color-mode]`:
  - when the value is `auto`, it falls back to the browser's `prefers-color-scheme` media queries;
  - when the value is `light` or `dark` (a selected GitHub theme), `applyColorModeToPicture` / `toggleSources` rewrites the source `media` attributes so the matching source is always on and the opposite source is `not all`.
- Playwright confirmed the live behavior in `auto` mode:
  - emulated OS light → page background `rgb(255, 255, 255)`, `img.currentSrc = header-light.svg`;
  - emulated OS dark → page background `rgb(13, 17, 23)`, `img.currentSrc = header-dark.svg`.
- Conclusion: a single `<picture>` with light/dark raw SVG sources is the right mechanism for the dashboard as well. It uses the same pattern already working for the static header.

## 2. Gaps and README structure

- Live profile HTML shows a standalone Markdown image (`<img>`) is wrapped in a paragraph link: `<p><a ...><img ...></a></p>`, adding paragraph margins and an automatic raw-asset link.
- `<picture>` is rendered as a `<themed-picture>` block without that `<p>` wrapper. The dashboard therefore uses one combined `<picture>` sheet instead of two separate cards plus a centered “Browse all repositories” paragraph between them.
- The previous layout had: radar image → centered link paragraph → signal image → heading → snake. The new layout is: one combined radar + signal sheet → snake panel → contact links (including “All repositories”). The snake was initially removed during the gap cleanup, then restored by user request: `scripts/style_snake.py` wraps Platane/snk's light/dark outputs with the dashboard background and matching empty-cell colours so it reads as a continuation of the sheet instead of a sparse floating grid.
- The workflow emits the new assets before the README switches to their URLs, so there is no intentional broken-image window.

## 3. Light palette and contrast

The light dashboard uses the same paper background as the light header (`#EDF2EE`); the dark dashboard uses the same ink background as the dark header (`#091B1C`), so the sheets read as one editorial system in either theme.

| Role | Light value | Contrast on `#EDF2EE` |
|---|---|---:|
| Primary ink | `#0B1E22` | 15.16:1 |
| Body | `#385459` | 7.18:1 |
| Muted | `#486266` | 5.77:1 |
| Faint | `#566F71` | 4.74:1 |
| Accent 1 (teal) | `#0B6F62` | 5.35:1 |
| Accent 2 (ochre) | `#8A5A00` | 5.23:1 |
| Accent 3 (coral) | `#B5432C` | 4.87:1 |
| Accent 4 (indigo) | `#3F55B5` | 5.83:1 |
| Accent 5 (plum) | `#8A3B78` | 6.23:1 |
| Accent 6 (olive) | `#4F6A1E` | 5.43:1 |

WCAG normal-text minimum is 4.5:1; all listed roles pass. The dark palette was rechecked against `#091B1C` and also passes. The unit tests assert these contrast minima for both palettes.

## 4. Caching and deployment

- Raw output SVGs return `cache-control: max-age=300` (5 minutes); new content appeared publicly after about 192 seconds during the earlier refresh verification.
- The new filenames are `profile-dashboard-light.svg`, `profile-dashboard-dark.svg`, `profile-snake-light.svg`, and `profile-snake-dark.svg`; old `repo-radar.svg` / `profile-signal.svg` / old snake filenames are no longer referenced.
- Residual checks: scheduled cron timing is GitHub-controlled and can be delayed; Firefox/Safari were not tested; logged-in GitHub theme switching was verified from the `themed-picture` implementation rather than an account session.
