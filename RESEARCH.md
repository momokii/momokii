# Profile README: Research and Rationale

<!-- markdownlint-disable MD013 -->

Every choice in the profile README traces back to a platform rule or a tone decision, recorded here so the reasoning stays settled. The locked theme across all visuals is `tokyonight`, `hide_border=true`, and transparent backgrounds. Everything targets a Stack Specialist and Project Narrator persona that reads as hireable and professional.

## 1. Platform mechanics

GitHub renders a profile README from one specific setup, and the constraints below shape every other decision.

- **The repo must be public and named `<username>/<username>`.** Any other name, or a private repo, does nothing. `README.md` must be non-empty, must sit at the repo root, and must live on the default branch (`main` here).
- **Rendering truncates at 500KiB.** Content past the cap never appears. The README stays lean by design, so this is not a practical risk, but it rules out large inline data URIs.
- **There is no refresh SLA.** GitHub caches profile pages and routes every external image through Camo, its image proxy. Camo serves its cached copy until its own policy expires it. When an image must change now, version the filename or append a query string such as `?v=2`, because a changed URL counts as a new asset to Camo.
- **`profile/README.md` is an org-only feature.** It works inside the `.github` special repo and shows up on organization profiles only. For a personal account, the `<username>/<username>` repo is the one and only mechanism.
- **Pins cap at 6, repos and gists combined.** The pinned row is the only other customizable surface, so each slot has to earn its place.
- **A profile README is not GitHub Pages.** They get confused for each other often enough that the differences are worth a table.

| Aspect | Profile README | GitHub Pages |
| --- | --- | --- |
| What renders | `README.md`, inline on the profile page | A static site at `<username>.github.io` |
| Update path | Camo-cached, no SLA | Jekyll or static build, usually minutes |
| Interactivity | Text and images only | Full HTML, CSS, and JavaScript |
| Best use | A fast overview above the pins | Docs sites, blogs, standalone projects |

- **History note.** The feature shipped in July 2020 through a "Share to profile" button on secret gists. Older tutorials describe that flow. Today the direct path is simply creating the `<username>/<username>` repo.

## 2. Per-widget rationale

Each widget earns its line for one reason. All of them honor the locked theme.

- **capsule-render banner.** A pure URL API with gradient and transparency support, so the `tokyonight` look needs no hand-drawn asset and no build step. It owns the first impression above the fold.
- **typing-svg, max 4 lines (demolab.com).** `https://readme-typing-svg.demolab.com` gives animated typing for free. Four lines is the ceiling: past that, a header turns into a wall of blinking text.
- **skillicons.dev, grouped.** `https://skillicons.dev/icons?i=ts,go,react` renders one consistent image per skill group. One request through Camo per group beats dozens of shields.io badges, and grouped rows say "these tools work together" instead of reading like a checklist.
- **github-readme-stats via Vercel.** `https://github-readme-stats.vercel.app/api?username=<USERNAME>&theme=tokyonight&hide_border=true`. Three caveats shaped its use: the `count_private` parameter was removed upstream, so private contribution counts are gone for everyone; `include_all_commits` counts public commits only; and the shared instance is best-effort under shared rate limits. Self-hosting the Vercel app with a `PAT_1` secret raises those limits when the shared instance starts rejecting.
- **streak-stats (demolab.com).** `https://streak-stats.demolab.com?user=<USERNAME>&theme=tokyo-night&hide_border=true`. Streaks tell a consistency story that a total-commit number can't. Sharing the demolab host with typing-svg also means one less vendor to trust.
- **activity-graph, only the `.vercel.app` domain.** `https://github-readme-activity-graph.vercel.app/graph?username=<USERNAME>&theme=tokyo-night&hide_border=true`. Its older free hosts are dead (see section 3), so the maintained Vercel deployment is the only reliable embed. Note the theme is hyphenated here, `tokyo-night`, unlike `tokyonight` on the stats card. That asymmetry is real and easy to get wrong.
- **komarev ghpvc counter, buried last.** `https://komarev.com/ghpvc/?username=<USERNAME>`. A view counter is vanity. It's a fine one-liner, but it belongs at the bottom, read after the content rather than before it.
- **snk snake via an Actions output branch.** `Platane/snk` runs on a schedule, renders the SVG, and commits it to an `output` branch, and the README embeds it from there. This is the most reliable option because the artifact is self-generated: no third-party host can die and take the image with it. Camo proxies the raw GitHub URL without complaint.

## 3. Rejected alternatives

- **`#gh-dark-mode-only` fragment theming.** Deprecated. The supported replacement is a `<picture>` element with `<source>` tags keyed to `prefers-color-scheme`. Rejected anyway: one theme that works on both palettes beats maintaining two image sets.
- **Dead activity-graph hosts.** The widget floated between free hosts. A herokuapp.com instance died when Heroku ended its free tier. Cyclic.sh followed when the company shut down outright. Only the `.vercel.app` deployment survived, which is why section 2 pins the domain explicitly.
- **Trophy shelf, 40-badge walls, GIF soup.** Multi-row trophy sections, giant shields.io grids, and looping GIFs read as noise. For a hireable, professional archetype they tip into cringe and bury the projects they were meant to highlight. Artifacts support the narrative here; they don't replace it.
- **GitHub Pages as the profile surface.** Wrong tool. Pages adds a build pipeline, a domain, and upkeep for what one cached image row already does. It's the right answer for project docs, not for the overview block above the pins.
- **Fake `base=` counters.** Some endpoints accept a base value that seeds the displayed number. Starting a view counter at 10,000 is dishonest, and any reviewer can spot it. Every counter here starts at zero.

## 4. Sources

GitHub documentation:

- [Managing your profile README](https://docs.github.com/en/account-and-profile/setting-up-and-managing-your-github-profile/customizing-your-profile/managing-your-profile-readme)
- [Pinning items to your profile](https://docs.github.com/en/account-and-profile/setting-up-and-managing-your-github-profile/customizing-your-profile/pinning-items-to-your-profile)
- [Profile customization reference](https://docs.github.com/en/account-and-profile/setting-up-and-managing-your-github-profile/customizing-your-profile)
- [About READMEs](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-readmes)
- [About anonymized URLs](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/about-anonymized-urls)
- [About GitHub Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/about-github-pages)
- [Customizing your organization's profile](https://docs.github.com/en/organizations/collaborating-with-groups-in-organizations/customizing-your-organizations-profile)

Widget repos:

- [`kyechan99/capsule-render`](https://github.com/kyechan99/capsule-render)
- [`DenverCoder1/readme-typing-svg`](https://github.com/DenverCoder1/readme-typing-svg)
- [`tandpfun/skill-icons`](https://github.com/tandpfun/skill-icons)
- [`anuraghazra/github-readme-stats`](https://github.com/anuraghazra/github-readme-stats)
- [`DenverCoder1/github-readme-streak-stats`](https://github.com/DenverCoder1/github-readme-streak-stats)
- [`Ashutosh00710/github-readme-activity-graph`](https://github.com/Ashutosh00710/github-readme-activity-graph)
- [`komarevme/github-profile-views-counter`](https://github.com/komarevme/github-profile-views-counter)
- [`Platane/snk`](https://github.com/Platane/snk)
