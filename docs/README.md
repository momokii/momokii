# Profile repo notes

The published profile is driven by [`README.md`](../README.md), two static SVG headers in [`assets/`](../assets), and one dynamically generated dashboard with light/dark variants.

- [`config/dashboard.json`](../config/dashboard.json): weights, keyword list, curated boost, `latest_ships`/`latest_releases` limits, and `participation_retries` for the weighted ranking and Pulse modules.
- [`scripts/generate_dashboard.py`](../scripts/generate_dashboard.py): fetches public GitHub data and writes `profile-dashboard-light.svg` and `profile-dashboard-dark.svg` to `dist/`, published to the `output` branch. Current modules: weighted **Repository radar**, **Pulse** (recent ships/releases and a 52-week strip labeled weekly public default-branch commit activity via `/stats/participation`), and **Shipping signal** (weekly commits, language mix, stars/forks).
- [`scripts/style_snake.py`](../scripts/style_snake.py): wraps the Platane/snk contribution snakes with a matching theme background and empty-cell colours, producing `profile-snake-light.svg` and `profile-snake-dark.svg`.
- [`.github/workflows/profile.yml`](../.github/workflows/profile.yml): runs every six hours (`17 */6 * * *` UTC), on push to `main`, and on manual dispatch; runs the unit tests, regenerates both dashboard variants and both snake variants, verifies them, and publishes `output`.
- [`research-2026-12-15.md`](research-2026-12-15.md): verified state of the account, widget services, GitHub profile rules, design options, and deployment notes as of 2026-12-15.
- [`research-dynamic-profile-2026-12-16.md`](research-dynamic-profile-2026-12-16.md): primary-source research for the animated weighted dashboard, caching, Actions limits, scoring formula, and motion/contrast guidance.
- [`research-theme-variants-2026-12-16.md`](research-theme-variants-2026-12-16.md): live verification of `<themed-picture>` theme switching, markdown spacing, and the light/dark dashboard palette.
- [`research-dynamic-profile-options-2026-12-16.md`](research-dynamic-profile-options-2026-12-16.md): menu of dynamic/lively setup options (self-generated, Pages, third-party widgets, max-fun, self-hosted) with rules, limits, and trade-offs.
- [`archive/`](archive/): the 2026-09-27 template plan (widget-heavy README, setup guide, personalization sheet). Historical only; the current README replaces it.

The profile repo is public. Keep private working notes and credentials out of this directory.
