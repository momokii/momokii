# Profile repo notes

The published profile is driven by [`README.md`](../README.md) and two static SVG headers in [`assets/`](../assets).

- [`config/dashboard.json`](../config/dashboard.json): weights, keyword list, and curated boost for the weighted repository ranking.
- [`scripts/generate_dashboard.py`](../scripts/generate_dashboard.py): fetches public GitHub data and writes `repo-radar.svg` and `profile-signal.svg`.
- [`.github/workflows/snake.yml`](../.github/workflows/snake.yml): every six hours (and on push), runs the tests, regenerates both dashboard cards plus the snake SVGs, and publishes them to the `output` branch.
- [`research-2026-12-15.md`](research-2026-12-15.md): verified state of the account, widget services, GitHub profile rules, design options, and deployment notes as of 2026-12-15.
- [`research-dynamic-profile-2026-12-16.md`](research-dynamic-profile-2026-12-16.md): primary-source research for the animated weighted dashboard, caching, Actions limits, scoring formula, and motion/contrast guidance.
- [`archive/`](archive/): the 2026-09-27 template plan (widget-heavy README, setup guide, personalization sheet). Historical only; the current README replaces it.

The profile repo is public. Keep private working notes and credentials out of this directory.
