# Dynamic GitHub Profile Dashboard — Primary-Source Research

**Research date:** 2026-12-16 (UTC)  
**Target repo:** `/home/kelanach/Public/main-linux-kelanach/code-berkah-titipan-tuhan/code/personal_prjct/github-personal-account` (public `momokii/momokii`)  
**Data snapshot:** cutoff **2026-12-16T06:00:00Z**; REST snapshot fetched ~06:16–06:20 UTC.  
**Method:** live HTTP/HTML fetches, GitHub Docs/Blog, GitHub source/spec, unauthenticated GitHub REST API (`/users/momokii`, `/users/momokii/repos?per_page=100&type=owner`, per-repo commits/languages/participation for four candidates), live profile HTML, Camo/raw header inspection, Chrome for Testing **160.0.8195.19** headless SVG-in-`<img>` tests, and one `POST https://api.github.com/markdown` sanitization probe. No tokens were present in the environment; **no authenticated GraphQL or `GITHUB_TOKEN` test was executed**. No commits, pushes, or changes to other repo files were made.

**State change since `docs/research-2026-12-15.md`:** `momokii/momokii` now **exists** (public, created `2026-12-16T00:47:47Z`, default branch `main`), the snake workflow has run successfully (run 1), and both `main` assets and the `output` snake SVGs return HTTP 200. The prior note that this repo returned 404 is superseded for current state.

---

## Executive summary

- **README mechanics:** A profile README is GFM plus a limited, sanitized subset of HTML. There is **no JavaScript/CSS execution in the README itself**; inline `<svg>` is stripped by GitHub's renderer. External SVGs work through `<img>`/`<picture>` (with `<picture>` + `prefers-color-scheme` documented for light/dark assets), and **`raw.githubusercontent.com` URLs are served directly, not through Camo**, with observed `cache-control: max-age=300` (5 minutes).
- **SVG runtime:** In Chrome 160, an SVG loaded via `<img>` ran CSS and SMIL animation states, honored `@media (prefers-color-scheme: dark)` and `@media (prefers-reduced-motion: reduce)`, and did **not** execute `<script>` or load an external `<image>`. MDN documents JavaScript being disabled and external resources not loading in SVG-as-image. Use internal CSS media queries for reduced motion, but use `<picture>` (two assets) for GitHub light/dark theme reliability.
- **External-host caching:** Third-party images are rewritten through Camo. Camo forwards the origin's `Cache-Control` or, in the archived open-source implementation, defaults to `public, max-age=31536000`; observed live third-party card cache was `max-age=172800` (2 days), while the successor card returned `max-age=255600` (~71 hours). GitHub Docs only document `Cache-Control: no-cache` and a Camo `PURGE` request; refresh is not guaranteed. Self-generated raw SVGs on `output` are much fresher (~5 min CDN cache).
- **Actions:** Scheduled workflows can run **no more often than every 5 minutes** (UTC cron by default; optional IANA timezone), must exist on the default branch, can be delayed (especially at the top of the hour) or dropped under load, and are **automatically disabled in a public repo after 60 days without repository activity**. New personal-repo `GITHUB_TOKEN`s default to **read-only** `contents`/`packages`, so the publisher job needs explicit `contents: write`. Pin actions to full commit SHAs (or adopt the newer workflow dependency lockfile). `GITHUB_TOKEN` is limited to **1,000 REST requests/hour per repository** and **1,000 GraphQL points/hour per repository**.
- **Current workflow is working:** local `snake.yml` pins `Platane/snk/svg-only@d8f671…` (verified equal to tag `v3`) and `crazy-max/ghaction-github-pages@80cf0dd…` (verified equal to tag `v5.1.0`), grants `contents: write` at job level, verifies non-empty SVGs, and publishes to `output`. Its run 1 succeeded, and the output SVGs are live.
- **API data is easy to fetch with stdlib only:** one call to `/users/momokii/repos?per_page=100` returned all **78** public repos (77 project repos + the profile repo): **9 stars total, 7 repos with stars, 6 forks, 0 archived, 0 owned forks, 41 descriptions, 13 license records, 1 topics list, 2 homepages**, and **15 repos pushed in the last 90 days**. Use `pushed_at` for recency (not `updated_at`: `go-cleanarch-api-template` has `updated_at=2026-08-03` but `pushed_at=2024-10-15`). Use `/commits?since=…` (default branch) for activity; `/stats/participation` may return **202** while computing and can be retried/skipped.
- **GraphQL caveat:** `contributionsCollection` exists in the public schema but requires authentication; whether a repository-scoped `GITHUB_TOKEN` can read another user's contribution calendar is **UNVERIFIED** here (no token). Do not make the dashboard depend on it; REST commits are sufficient. A fine-grained PAT is the documented fallback for public GraphQL/user data if ever needed.
- **Hosted alternatives are mostly weak or redundant for this goal:** `github-readme-stats` is explicitly **no longer maintained**; its successor `github-stats-extended` is active (v2.3.1, 2026-11-12) but still a generic static card (observed card says **C+ / 0 PRs / 0 issues / 0 contributed / 9 stars**); the activity-graph Vercel URL is deprecated (HTTP 402) and moved to a Worker; `lowlighter/metrics` is stale since 2023; GitHub Skyline's website is "lights out" with only a CLI STL extension; WakaTime measures editor time and requires OAuth/public-profile setup. A custom workflow-generated SVG is the best fit.
- **Scoring:** Use a transparent weighted score that saturates stars/forks with `log1p`, decays recency with a 90-day half-life, saturates 90-day commit count, scores metadata completeness modestly, and adds a small curated boost. On the cutoff snapshot, **0-star** `kevelry` scores **80.2** and `buktirilis` **68.6**, versus **18.8** for the old 3-star `go-cleanarch-api-template` (4 total commits, no description/license, last push 2024). Raw stars would rank that old template first.
- **Design:** Keep the sage/ink editorial identity. Add an **instrument-panel / field-report** animated dashboard (ranked lollipop/bar list + radar/signal plot), using Georgia + system sans/mono, hairline rules, one mint accent, and a **one-shot ≤5 s reveal that settles to a static frame** rather than an infinite loop or generic gradient/card UI. Respect reduced motion, provide `<picture>` light/dark pairs, and keep body text at ≥4.5:1 contrast (the current light footer `#5F7779` on `#EDF2EE` is **4.21:1**, below normal-text AA; darken it, e.g. `#4F686A` → 5.26:1).

---

## 1. GitHub README image/SVG behavior

### 1.1 What a profile README accepts

| Rule | Verified behavior (2026-12-16) | Primary source |
|---|---|---|
| Profile repo requirements | Repo name must exactly match username; repo public; root `README.md` non-empty. Managed accounts not eligible. | [Managing your profile README](https://docs.github.com/en/account-and-profile/how-tos/profile-customization/managing-your-profile-readme) |
| Current repo | `momokii/momokii` is public, root README exists, default branch `main` (API `GET /repos/momokii/momokii`). | Live API, 2026-12-16 |
| Size limit | README content beyond **500 KiB** is truncated when viewed on GitHub. | [About READMEs](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-readmes) |
| Markdown/HTML surface | GFM plus "some additional HTML tags"; docs demonstrate `<picture>` with `prefers-color-scheme` and require an `alt` description for accessibility. `<picture>` is explicitly supported; `<details>`, tables, comments are also documented. | [Quickstart for writing on GitHub](https://docs.github.com/en/get-started/writing-on-github/getting-started-with-writing-and-formatting-on-github/quickstart-for-writing-on-github), [Basic writing and formatting syntax](https://docs.github.com/en/get-started/writing-on-github/getting-started-with-writing-and-formatting-on-github/basic-writing-and-formatting-syntax) |
| No README JS/CSS | README rendering sanitizes HTML: `github/markup` says HTML is sanitized, "aggressively removing things that could harm you … such as `script` tags, inline-styles, and `class` or `id` attributes." GitHub Pages (which *does* serve HTML/CSS/JS) is a separate product; a README is not a Pages site. | [github/markup README](https://github.com/github/markup), [What is GitHub Pages?](https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages) |
| GFM disallowed raw HTML | GFM's `tagfilter` extension filters `title`, `textarea`, `style`, `xmp`, `iframe`, `noembed`, `noframes`, `script`, `plaintext`. GitHub additionally runs its HTML sanitization pipeline. | [GFM Spec §6.11](https://github.github.com/gfm/#disallowed-raw-html-extension-), [github/markup README](https://github.com/github/markup) |

### 1.2 Direct sanitization probe (`POST https://api.github.com/markdown`)

On 2026-12-16, rendering GFM with `context: "momokii/momokii"` returned:

- Inline `<svg onload="…"><script>…</script><circle …/></svg>`: **SVG block did not survive** (only the script text appeared escaped as `&lt;script&gt;…`); no `onload`.
- `<img src="https://example.com/x.svg" onerror="alert(3)" alt="x">`: `onerror` removed; `src` **rewritten to `https://camo.githubusercontent.com/<hash>/<hex-encoded-origin>`**; `alt` and a renderer-added `style="max-width: 100%"` retained.
- `<a href="javascript:alert(1)">bad</a>`: link removed, text remains.
- `<picture>` with `raw.githubusercontent.com` sources: preserved, wrapped in `<themed-picture data-catalyst-inline="true">`; the raw URLs were **not** rewritten to Camo.
- `github-readme-stats.vercel.app` image URL: rewritten to Camo, same as above.

The live profile page HTML showed the same structure for the current assets: `<picture>` with raw URLs, wrapped in `<themed-picture>`; `<img src="https://raw.githubusercontent.com/momokii/momokii/main/assets/header-light.svg" alt="…" width="100%">` and the snake `<picture>` with `alt="Contribution graph animation"`.

### 1.3 SVG rendered as an image (`<img src="…svg">`)

**Documented restrictions (MDN):** when SVG is used as an image, someone else's document cannot run scripts: `JavaScript is disabled`; external resources (images, stylesheets) cannot be loaded (except inlined `data:` URLs); `:visited` styles do not render; platform-native widget styling is disabled. These restrictions apply to image contexts, not directly viewed SVG documents. — [MDN: SVG as an image](https://developer.mozilla.org/en-US/docs/Web/SVG/Guides/SVG_as_an_image)

**Direct Chrome 160 test** (local SVG inside `<img>`, headless screenshots; not Firefox/Safari):

| Test | Result |
|---|---|
| CSS animation inside SVG | Applied: a paused `@keyframes` animation with `animation-delay: -1s` placed the element at its mid-animation position. |
| SMIL animation inside SVG | Applied: `<animate begin="-1s" …>` placed the circle at its mid-animation `cx` (~70 on a 20→120 path). |
| `prefers-color-scheme: dark` inside SVG | Applied: background switched from white to black and dark-mode marker changed color when Chrome emulated dark mode. |
| `prefers-reduced-motion: reduce` inside SVG | Applied: animation was disabled and a `reduce`-only marker turned green under `--force-prefers-reduced-motion`. |
| `<script>` inside SVG | Did **not** run: the rect that script would have changed from red to green stayed red. |
| External `<image href="external.svg">` | Did **not** load (region remained blank). |

> Caveat: full timed progression of loops was not captured in headless screenshots; the tests confirmed SVG-as-image applies CSS/SMIL animation state and internal media queries, consistent with MDN's restrictions. Tested only in Chrome 160; Firefox/Safari were not tested.

### 1.4 Theme and reduced-motion behavior

- **Light/dark:** GitHub Docs explicitly document `<picture>` with `<source media="(prefers-color-scheme: dark)">`, a light source, and a fallback `<img>`. The live renderer wraps this in `<themed-picture>`, so this is the reliable GitHub theme mechanism. Internal SVG `@media (prefers-color-scheme)` also works in an `<img>` (MDN: [prefers-color-scheme](https://developer.mozilla.org/en-US/docs/Web/CSS/@media/prefers-color-scheme); Chrome test), but GitHub users can choose a GitHub theme independent of their OS/browser (including high-contrast/colorblind themes), so internal media alone may not match GitHub's selected theme. — [GitHub Docs: Quickstart](https://docs.github.com/en/get-started/writing-on-github/getting-started-with-writing-and-formatting-on-github/quickstart-for-writing-on-github), [Managing your theme settings](https://docs.github.com/en/get-started/accessibility/managing-your-theme-settings)
- **Reduced motion:** Put `@media (prefers-reduced-motion: reduce)` inside the SVG CSS to stop/replace animation; Chrome 160 verified it applies inside `<img>`. Also check the page-level standards noted in §6: the SVG is embedded in a README (`<img>`), so there is no interactive pause button inside it; a finite one-shot animation (≤5 s) ending in a readable static frame is the safest design. — [MDN: prefers-reduced-motion](https://developer.mozilla.org/en-US/docs/Web/CSS/@media/prefers-reduced-motion), [WCAG 2.2 SC 2.2.2](https://www.w3.org/WAI/WCAG22/Understanding/pause-stop-hide.html)
- **Accessibility:** GitHub requires an alt description in its `<picture>` example: "To make the image accessible for visitors who are using a screen reader, replace `YOUR-ALT-TEXT` with a description of the image." Keep informative `alt` on the fallback `<img>`, and keep internal `<title>`/`<desc>` on the SVG for standalone viewing (`role="img" aria-labelledby` as in current assets). Do not rely on internal SVG text alone as the accessible name of an `<img>`; screen readers use the `<img alt>`. — [GitHub Quickstart](https://docs.github.com/en/get-started/writing-on-github/getting-started-with-writing-and-formatting-on-github/quickstart-for-writing-on-github), [WCAG 2.2 SC 1.1.1](https://www.w3.org/WAI/WCAG22/Understanding/non-text-content.html)

### 1.5 URLs, caching, and Camo

| Aspect | Verified state | Source / evidence |
|---|---|---|
| Relative links in profile README | GitHub docs say relative links/paths in rendered Markdown files are transformed to work; observed live profile pages (`sindresorhus`, `DenverCoder1`, `anuraghazra`) render relative image paths as `/<user>/<repo>/raw/<branch>/…`. Docs recommend relative links for repository images. | [Basic writing and formatting syntax: Images](https://docs.github.com/en/get-started/writing-on-github/getting-started-with-writing-and-formatting-on-github/basic-writing-and-formatting-syntax), [About READMEs](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-readmes) |
| Relative paths vs `output` branch | Relative paths resolve against the current repository/branch (the profile README is on `main`). Generated assets on `output` therefore need an absolute URL (`https://raw.githubusercontent.com/momokii/momokii/output/…` or `/momokii/momokii/raw/output/…`). `<picture>` with relative `srcset` was not separately tested; absolute raw URLs avoid the ambiguity. | Docs above; current README uses absolute raw URLs; live profile HTML |
| `raw.githubusercontent.com` | Served directly (not Camo) in live profile HTML and in Markdown API output. Headers observed: `content-type: image/svg+xml`, `cache-control: max-age=300`, `content-security-policy: default-src 'none'; style-src 'unsafe-inline'; sandbox`, `x-content-type-options: nosniff`, `x-frame-options: deny`. | Direct `curl` tests of `assets/header-light.svg`, `assets/header-dark.svg`, and `output/github-contribution-grid-snake.svg`, 2026-12-16 |
| External host images / Camo | GitHub Docs: GitHub uses open-source Camo as an anonymizing image proxy; it hides browser details from third parties. Troubleshooting: verify origin `Content-Type` against Camo's supported list; if an image does not refresh, set `Cache-Control: no-cache` at the source or contact support; `curl -X PURGE <camo-url>` forces re-request (use sparingly). No freshness SLA is documented; query-string cache-busting is not the documented mechanism. | [About anonymized URLs](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/about-anonymized-urls), [GitHub Blog: Proxying User Images](https://github.blog/2010-11-13-proxying-user-images/) |
| Camo implementation | `atmos/camo` is a **public archive** (last commit 2017-09-09), but GitHub's service is live and Docs still describe Camo. Reference implementation forwards origin `Cache-Control`, else sets `public, max-age=31536000`; its MIME list includes `image/svg+xml`. Live Camo response for a hosted stats card had `cache-control: max-age=172800` and CSP `default-src 'none'; img-src data:; style-src 'unsafe-inline'`. | [atmos/camo server.coffee](https://github.com/atmos/camo/blob/master/server.coffee), [mime-types.json](https://github.com/atmos/camo/blob/master/mime-types.json), direct header check 2026-12-16 |
| Freshness consequence | Raw output-branch SVGs: ~5-minute CDN cache; external hosted cards: upstream cache headers (observed 2–71 hours), plus Camo behavior and no guaranteed purge. | Observed headers + Camo docs |
| Privacy | Camo hides visitor browser/IP from the third-party image host; GitHub itself still handles the request and README URLs are public. Never put tokens, secrets, or sensitive query data in image URLs. | [About anonymized URLs](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/about-anonymized-urls), [GitHub Blog 2010](https://github.blog/2010-11-13-proxying-user-images/) |

**Recommendation:** publish generated SVGs to the repo's `output` branch and reference them via absolute `raw.githubusercontent.com` URLs, as the snake currently does. Do not rely on third-party Camo-cached cards for time-sensitive ranking data.

---

## 2. GitHub Actions constraints for a scheduled generator

### 2.1 Schedule triggers

Primary source: [Events that trigger workflows § schedule](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule), [Disable and enable workflows](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/disable-and-enable-workflows).

| Constraint | Exact behavior |
|---|---|
| Cron syntax / timezone | POSIX cron; **UTC by default**; optionally specify an IANA timezone. |
| Minimum interval | **Once every 5 minutes** shortest interval. |
| Branch requirement | Scheduled workflows run on the **latest commit on the default branch**; the workflow file must exist on the default branch. `schedule` only runs on the default branch. |
| Delays / drops | "The `schedule` event can be delayed during periods of high loads … High load times include the start of every hour. If the load is sufficiently high enough, some queued jobs may be dropped. To decrease the chance of delay, schedule your workflow to run at a different time of the hour." |
| 60-day inactivity | "In a public repository, scheduled workflows are automatically disabled when no repository activity has occurred in 60 days." Disabled workflows can be re-enabled. Whether a workflow's own `GITHUB_TOKEN` push to `output` counts as "repository activity" is **not defined in the docs (UNVERIFIED)**. Forked public repos have scheduled workflows disabled by default. |
| Manual runs | Add `workflow_dispatch` for on-demand runs; current snake workflow has both. |

**Implication:** A daily `cron: "0 0 * * *"` or a non-top-of-hour slot (e.g. `17 6 * * *`) is adequate; do not schedule every 5 minutes for profile data. Because scheduled workflows stop after 60 days of repos inactivity, keep the repo active or re-enable via UI/API; also keep `workflow_dispatch`.

### 2.2 Token permissions and action supply chain

| Topic | Verified state | Source |
|---|---|---|
| New personal repo default token | "By default, when you create a new repository in your personal account, `GITHUB_TOKEN` only has read access for the `contents` and `packages` scopes." A publisher job must declare `contents: write`. | [Managing GitHub Actions settings](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/enabling-features-for-your-repository/managing-github-actions-settings-for-a-repository) |
| Job-level permissions | `permissions` can be set workspace-wide or per job; unspecified scopes default to `none` when you specify any; job-level overrides workflow-level. Least privilege: top-level `contents: read` (or `{}`) and grant `contents: write` only to the publishing job. | [Workflow syntax: permissions](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax#permissions), [Security hardening](https://docs.github.com/en/actions/reference/security/secure-use), [Use GITHUB_TOKEN](https://docs.github.com/en/actions/tutorials/authenticate-with-github_token) |
| What `GITHUB_TOKEN` is | Unique secret created per job; GitHub App installation access token; permissions limited to the repository containing the workflow; expires when job finishes (or earlier). | [GITHUB_TOKEN concept](https://docs.github.com/en/actions/concepts/security/github_token) |
| Push recursion | Events triggered by `GITHUB_TOKEN` do not create new workflow runs, with exceptions including `workflow_dispatch` and `repository_dispatch`. A workflow pushing to `output` (or updating README) will not create a recursive workflow loop. | [GITHUB_TOKEN concept: When GITHUB_TOKEN triggers workflow runs](https://docs.github.com/en/actions/concepts/security/github_token) |
| Action pinning | GitHub recommends pinning third-party actions to a **full-length commit SHA** (verifying it's from the action repo, not a fork), or adopting a dependency lockfile. Repo settings can enforce "Require actions to be pinned to a full-length commit SHA." | [Security hardening](https://docs.github.com/en/actions/reference/security/secure-use), [Managing Actions settings](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/enabling-features-for-your-repository/managing-github-actions-settings-for-a-repository) |
| Newer lockfile option | Workflow dependency lockfiles at `.github/workflows/actions.lock` (generated by `gh actions-lock`) pin every action, including transitive dependencies, and verify repository identity. Docs say for repositories adopting a lockfile, SHA pinning in workflow files is no longer necessary and the lockfile is the better option. | [Workflow dependency lockfiles](https://docs.github.com/en/actions/concepts/security/workflow-dependency-lockfiles) |
| `workflow_run` chaining | `workflow_run` lets a workflow run after another completes and can access secrets/write tokens even if the first could not; docs warn of cache-poisoning/privilege risks. Not needed for a single trusted generator/publisher workflow; use job-level permissions instead. | [Events: workflow_run](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#workflow_run) |

### 2.3 Concurrency

Primary source: [Control workflow concurrency](https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/control-workflow-concurrency).

- A concurrency group allows **at most one running and one pending** job/workflow at a time; if another arrives, the pending one is canceled and replaced unless `cancel-in-progress` rules differ.
- `cancel-in-progress: true` cancels a running job/workflow in the same group.
- Group names are case-insensitive; FIFO ordering is not guaranteed; up to 100 jobs/runs can queue with `queue` support in some contexts; unique group names across workflows prevent unintended cancellation.
- Current `snake.yml` uses `concurrency: group: snake-${{ github.ref }}, cancel-in-progress: true`. For a generator that may also be triggered by `push` and `schedule`, a single repo-wide group (e.g. `profile-dashboard`) avoids overlapping publishes to `output`.

### 2.4 Rate limits, quotas, and cost

| Resource | Limit | Source |
|---|---|---|
| `GITHUB_TOKEN` REST | **1,000 requests/hour per repository** (15,000/hour per repository for GitHub Enterprise Cloud resources) | [REST rate limits](https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api) |
| `GITHUB_TOKEN` GraphQL | **1,000 points/hour per repository** (15,000/hour for Enterprise Cloud) | [GraphQL rate limits](https://docs.github.com/en/graphql/overview/rate-limits-and-query-limits-for-the-graphql-api) |
| PAT / user tokens | 5,000 REST requests/hour per user; 5,000 GraphQL points/hour per user | REST and GraphQL docs above |
| GitHub App installation | 5,000 REST requests/hour (scales for non-Enterprise orgs; enterprise 15,000); 5,000 GraphQL points/hour (50 more per repo/user in some cases; cap 12,500) | REST and GraphQL docs above |
| Unauthenticated | 60 REST requests/hour per IP; GraphQL requires auth (rate-limit resource reported `limit: 0`) | REST docs; live `/rate_limit` on 2026-12-16 |
| Secondary limits | e.g. no more than 900 REST points/minute or 2,000 GraphQL points/minute; content creation limits (80/min, 500/hour); 403/429 with `retry-after`; otherwise wait ≥1 minute, exponential backoff; avoid concurrency | [REST rate limits](https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api), [Best practices](https://docs.github.com/en/rest/using-the-rest-api/best-practices-for-using-the-rest-api) |
| Conditional requests | `ETag`/`If-None-Match` returning `304 Not Modified` does not count against the primary rate limit | [Best practices](https://docs.github.com/en/rest/using-the-rest-api/best-practices-for-using-the-rest-api) |
| Actions billing | Standard GitHub-hosted runners in **public repositories are free**; larger runners are billed. Standard runners in private repos draw from included compute usage. | [Billing for GitHub Actions](https://docs.github.com/en/billing/concepts/product-billing/github-actions) |

**Budget:** one 78-repo pass = 1 repos call + ~77 commit-count calls (skip user call if not needed) ≈ **78–80 REST calls/day**; well under 1,000/hour. Even hourly runs are ~80/hour. A 5-minute cadence could exceed the token budget/trigger delays; daily or 6-hourly is sane.

### 2.5 Publishing to `output` with `ghaction-github-pages`

Primary source: [crazy-max/ghaction-github-pages README](https://github.com/crazy-max/ghaction-github-pages) (release `v5.1.0`, 2026-12-06).

- Inputs include `target_branch` (default `gh-pages`), `build_dir` (required; directory copied), `keep_history` (default `false`: creates incremental commit instead of push force; so default is a **force push** to the target branch), `commit_message`, `committer`/`author`, `dry_run`.
- `GITHUB_TOKEN` is documented for the current repository; `GH_PAT` or a GitHub App token is only needed for a different destination repo. Use `contents: write` on the publishing job.
- It works as a branch publisher for the `output` branch; no GitHub Pages site was needed for raw SVGs to be served from `output`. Multiple files are handled by placing them all in `build_dir`.
- Current workflow verification (2026-12-16): `git ls-remote` confirms pin SHAs equal tags (`d8f671…` = `Platane/snk` `v3`; `80cf0dd…` = `ghaction-github-pages` `v5.1.0`); the GitHub Actions page showed run 1 completed successfully; `output/github-contribution-grid-snake.svg` returned HTTP 200 with `image/svg+xml` and `max-age=300`.
- If more than one job is used for generate and publish, pass files with `actions/upload-artifact`/`download-artifact`; the current one-job layout is simpler and avoids that failure mode.

**Generator workflow shape (recommended):** one job on `ubuntu-latest`, `timeout-minutes: 5–10`, top-level `contents: read`, job-level `contents: write`; `actions/checkout` pinned to SHA; Python stdlib script fetches data and writes light/dark SVGs to `dist/`; validate files exist/non-empty and contain expected `<svg` and labels; publish with pinned `ghaction-github-pages`; optionally cache ETag data between runs via cache or a committed file (not required at this call volume).

---

## 3. GitHub API data sources

### 3.1 Live account/repo snapshot

Fetched 2026-12-16 ~06:16–06:20 UTC from unauthenticated REST API:

- **User** `/users/momokii`: name `Kelana Chandra Helyandika`; `public_repos: 78`, `public_gists: 2`, `followers: 5`, `following: 1`, created `2021-01-25T08:50:19Z`, blog `https://kelanach.xyz`, bio `null`, twitter `null`.
- **Repos** `/users/momokii/repos?per_page=100&type=owner&sort=pushed&direction=desc`: **78** repos (includes `momokii/momokii`; **77 project repos**), **9** total stars, **7** repos with ≥1 star, **6** total forks, **0** archived, **0** owned forks, **0** forks flag true, **41** descriptions, **13** license records (includes `NOASSERTION`/other), **1** topics array, **2** homepages, **31** created in 2026; pushed in last 7/30/90 days = **6 / 10 / 15**. Top primary languages: Go 16, JavaScript 13, TypeScript 9, Python 8, Shell 7, None 7, HTML 7, CSS 3.
- Repo fields present in the list response include `name`, `full_name`, `description`, `homepage`, `language`, `stargazers_count`, `forks_count`, `watchers_count`, `open_issues_count`, `size`, `created_at`, `updated_at`, `pushed_at`, `default_branch`, `archived`, `fork`, `license`, `topics`, `has_issues`, `has_projects`, `has_wiki`.
- **Do not use `updated_at` for recency:** `go-cleanarch-api-template` has `updated_at: 2026-08-03T07:17:22Z` but `pushed_at: 2024-10-15T05:52:41Z`; `kevelry` has `updated_at: 2026-11-11T18:15:20Z` but `pushed_at: 2026-12-14T11:56:32Z`.

### 3.2 Endpoint reference

| Endpoint | What it gives / caveats | Docs |
|---|---|---|
| `GET /users/{username}` | Public profile metadata. | [Get a user](https://docs.github.com/en/rest/users/users#get-a-user) |
| `GET /users/{username}/repos?per_page=100&page=1&type=owner` | Public repo list; default `per_page=30`, max `100`; paginate with `Link` header; `type` options include `owner`; includes all metadata above; public endpoints can be used without auth when only public data is requested. One request returned all 78. | [List repositories for a user](https://docs.github.com/en/rest/repos/repos#list-repositories-for-a-user) |
| `GET /repos/{owner}/{repo}/commits?since={ISO8601}&per_page=1` | Commit activity on default branch (`sha` optional). `since`/`until` accept ISO 8601 `YYYY-MM-DDTHH:MM:SSZ`; default branch unless `sha`; API returns `200`, `409 Conflict` (empty repo), `404`, `429`; pagination in `Link`. Tip: `per_page=1` + last page number from `Link` gives commit count in one small request; cap/saturate at threshold to avoid extra pages. | [List commits](https://docs.github.com/en/rest/commits/commits#list-commits) |
| `GET /repos/{owner}/{repo}/languages` | Map of language → bytes. Example `kevelry`: TypeScript 3,150,974; CSS 160,796; HTML 104,566; Shell 32,456; JavaScript 13,433; Dockerfile 8,654. | [List repository languages](https://docs.github.com/en/rest/repos/repos#list-repository-languages) |
| `GET /repos/{owner}/{repo}/stats/participation` | 52-week weekly commit counts (`all`, `owner`); array oldest week → most recent; most recent week is 7 days ago UTC midnight to today UTC midnight. **Computing behavior:** if not cached, returns **202** and starts a background job; retry after a short wait. Cache keyed by default-branch SHA; pushing to default branch resets cache. Statistics exclude merge commits. Public endpoints usable without auth for public data. | [Get the weekly commit count](https://docs.github.com/en/rest/metrics/statistics#get-the-weekly-commit-count) |
| `GET /repos/{owner}/{repo}` | Single repo metadata (same fields; not needed if list already fetched). | [Get a repository](https://docs.github.com/en/rest/repos/repos#get-a-repository) |

**Permissions note:** REST docs list `Contents: read` as the fine-grained permission for commits and `Metadata: read` for repo listing; public resources can be called without auth. With the workflow's repo-scoped `GITHUB_TOKEN` and top-level `permissions: contents: read`, public REST reads (repo metadata/stars, commits) are the intended path; do not fall back to unauthenticated calls from a shared runner IP (60/hour budget). Authenticated `GITHUB_TOKEN` access to public repos other than the workflow repo was not executed here, so verify in the first Actions run (see §7).

### 3.3 Live per-candidate observations

Snapshot cutoff `2026-12-16T06:00:00Z`.

| Repo | Stars | Forks | License (API) | Desc / topics / homepage | Size KB | Lang | `pushed_at` | Commits since `2026-09-17T00:00:00Z` | Participation 52w sum |
|---|---:|---:|---|---|---:|---|---|---|---:|
| `kevelry` | 0 | 0 | Apache-2.0 | yes / [] / null | 5,738 | TypeScript | 2026-12-14T11:56:32Z | **301–400** (`Link` last page 4 at `per_page=100`; page 1 had 100; exact page-4 count not fetched) | 373 (200 cached) |
| `buktirilis` | 0 | 0 | null | yes / [] / null | 45,405 | Python | 2026-11-23T16:38:58Z | **46** (Nov 14–Nov 23) | 46 (200 cached) |
| `shirudo-poc` | 0 | 0 | BSD-2-Clause | yes / [] / null | 345 | Shell | 2026-12-13T05:51:07Z | **59** (Nov 28–Dec 13) | 59 (200 cached) |
| `go-cleanarch-api-template` | 3 | 1 | null | no / [] / null | 20 | Go | 2024-10-15T05:52:41Z | **0**; total commits **4** (`Link` last page 4 at `per_page=1`) | 0 (200 cached) |

Note `kevelry` commits response: page 1 dates ranged `2026-11-28` to `2026-11-17`, with 4 pages total under the `since` filter; exact date ordering/commit count beyond "301–400" was not fetched because API budget was exhausted. For scoring, activity saturates at ≥100 commits, so exact total is not needed.

### 3.4 GraphQL `contributionsCollection`

- GraphQL endpoint is `https://api.github.com/graphql`; docs say authenticate with a personal access token, GitHub App, or OAuth app. Fine-grained PATs include read access to public repositories; classic PAT needs `public_repo` for public repos. — [Forming calls with GraphQL](https://docs.github.com/en/graphql/guides/forming-calls-with-graphql)
- Schema (`https://docs.github.com/public/fpt/schema.docs.graphql`, fetched 2026-12-16) defines `User.contributionsCollection(from: DateTime, to: DateTime): ContributionsCollection!`; fields include `contributionCalendar { totalContributions weeks { contributionDays { contributionCount date } } }`, `commitContributionsByRepository(maxRepositories: Int = 25)`, `restrictedContributionsCount`/`restrictedContributions`-style private visibility fields, and `endedAt`. `from` defaults to a year ago; `to` defaults to now.
- Rate limits: 5,000 points/hour for users; 5,000/hour per GitHub App installation (higher in enterprise; caps apply); **1,000 points/hour per repository for `GITHUB_TOKEN`**; max 500,000 nodes/call; 10-second server timeout. — [GraphQL rate limits](https://docs.github.com/en/graphql/overview/rate-limits-and-query-limits-for-the-graphql-api)
- **UNVERIFIED:** Whether a repository-scoped `GITHUB_TOKEN` can query another user's `contributionsCollection` for public contributions. Docs only say GraphQL requires auth and tokens are scoped to the containing repository. The older `lowlighter/metrics` setup docs explicitly say a PAT is required because some user/org/activity data "cannot be accessed through repository-scoped tokens (like `GITHUB_TOKEN`)" ([metrics action setup](https://github.com/lowlighter/metrics/blob/master/.github/readme/partials/documentation/setup/action.md)); that project is stale (last release 2023), so treat it as a caution, not proof. **Recommendation:** fetch REST commits for activity; if a contribution calendar is ever required, add a fine-grained read-only PAT secret, test the query, and label the contribution data source in the footer. Do not depend on `GITHUB_TOKEN` + GraphQL.

### 3.5 Robust stdlib-only fetch/error-handling design

- **HTTP layer:** `urllib.request` with a `User-Agent`; headers `Accept: application/vnd.github+json`, optional `Authorization: Bearer ${{ secrets.GITHUB_TOKEN }}`, `X-GitHub-Api-Version` (current docs default 2026-03-10; our snapshot used 2022-11-28 successfully). No third-party Python packages needed (`json`, `datetime`, `math`, `re`, `time`, `xml.sax.saxutils`).
- **Rate-limit handling:** on every response inspect `x-ratelimit-remaining`, `x-ratelimit-reset`, `x-ratelimit-used`, `retry-after`; on `403`/`429` wait per `retry-after` or ≥60 seconds, exponential backoff, bounded retries; fail the job **before** publishing if core data cannot be fetched (keep previous good output). Requests serial, not concurrent, per best practices; optionally send `If-None-Match` with stored ETags for 304s.
- **Repo pagination:** follow `Link` `rel="next"` until absent; currently 78 repos fit in one `per_page=100` page, but do not hardcode ≤100. Record `Link` last page or total if needed.
- **Commit count:** call `/commits?since=<ISO8601 cutoff>&per_page=1`; if response is a list and `Link` has `rel="last"`, parse page number as count; if no `Link`, count = `len(list)` (0 or 1). On `409` treat empty repo as 0 commits; on `404` skip repo (deleted); on `202` for stats, retry with backoff up to N times, then omit participation and use commits count; cap activity contribution at threshold (e.g. 100 commits) so no further pages are fetched. Note commits endpoint's default branch only; use `sha` if a specific branch is desired.
- **Metadata/derived identities:** exclude `fork == true`, `archived == true`, and `name == username` (profile repo) before scoring. Use repo `name`/`full_name` keys; escape all dynamic text in SVG (`&`, `<`, `>`), truncate descriptions by characters/grapheme safely, and compute scores deterministically in Python before templating.
- **Timestamp contract:** define `cutoff = datetime.now(timezone.utc)` (or an explicit scheduled snapshot time); API timestamps are UTC `Z`; compute `age_days = max(0, (cutoff - pushed_at).total_seconds()/86400)`; pass `since` as explicit UTC ISO 8601 `YYYY-MM-DDTHH:MM:SSZ`; render `updated <YYYY-MM-DD HH:MM> UTC` in the SVG and record the natural-language cutoff in docs. Never use local time or naive datetimes.
- **Caching/no polling:** daily runs don't need polling/webhooks; stats participation is cached by branch SHA server-side; conditional GETs can reduce quota on repeated runs. Do not fetch `/stats/participation` for all 77 repos if commits counts are enough; it is an optional cross-check or 52-week sparkline data source (extra 77 calls and possible 202 retries).
- **Failure modes:** `5xx`/timeouts → retry bounded; per-repo failure → exclude that repo from ranking or mark missing, do not fail entire dashboard unless core repos list fails; if output SVG fails validation (`<svg`, light/dark variants, timestamp, top entries), exit non-zero and do not push so last good `output` remains.

---

## 4. Dynamic-service alternatives (status verified 2026-12-16)

| Option / project | Status & evidence | Tradeoffs vs self-generated SVG |
|---|---|---|
| [`anuraghazra/github-readme-stats`](https://github.com/anuraghazra/github-readme-stats) | README carries an explicit **"This repository is no longer maintained"** caution pointing to `stats-organization/github-stats-extended` or `github-readme-stats-action`. Last release `v1.0.0` (2022-09-16); repo still gets occasional README commits (2026-12-11). Public Vercel instance is best-effort and rate-limit-prone per README. | Hosted card cache is long (README: stats 24 h, top langs 144 h, pin 240 h, gist 48 h, WakaTime 24 h). Generic card design; stale "C+" rank and zeros; don't build on it. |
| [`stats-organization/github-stats-extended`](https://github.com/stats-organization/github-stats-extended) | Actively maintained successor; release `v2.3.1` (2026-11-12); hosted `https://github-stats-extended.vercel.app/api?…` returned HTTP 200, `image/svg+xml`; observed `cache-control: max-age=255600` (~71 h); card content for `momokii` was static SVG (0 `<animate>` tags) showing **C+, 9 stars, 2.4k commits, 0 PRs, 0 issues, 0 contributed**. | Better maintained, but still generic stat wall and long cache; not a weighted repo ranking; same hosted-service dependency. |
| [`stats-organization/github-readme-stats-action`](https://github.com/stats-organization/github-readme-stats-action) | Active companion action (release `v2.1.1`, 2026-11-29); generates stats/top-langs/pin/wakatime/gist SVGs and commits them into the profile repo. Accepts `GITHUB_TOKEN` for public stats; README says private repo stats need a PAT with `repo` + `read:user`, gist needs `gist`. | A reasonable fallback if standard cards are wanted (removes hosted endpoint dependency), but still standard cards, external action dependency, and action pinning required. Not custom scoring. |
| [`Ashutosh00710/github-readme-activity-graph`](https://github.com/Ashutosh00710/github-readme-activity-graph) | Active (last commit 2026-11-15). Old `github-readme-activity-graph.vercel.app` URL returns **HTTP 402** (README says deprecated/no longer serves graphs); replacement Cloudflare Worker `github-readme-activity-graph.ashutosh-dwivedi0710.workers.dev` returns 200 `image/svg+xml`, `cache-control: public, max-age=1800` (30 min). README warns shared instance can hit GitHub API rate limits; self-host on Cloudflare Worker (uses a `TOKEN` PAT secret; edge cache only on custom domains per README). | GraphQL contribution graph over last 31 days; not repo ranking; shared instance reliability risk; PAT secret if self-hosted. |
| [`lowlighter/metrics`](https://github.com/lowlighter/metrics) | **Stale/unmaintained in practice:** last commit 2023-12-18, latest release `v3.34` 2023-10-03 (repo not archived). Heavy 47 plugins/335 options; setup docs require a PAT because user/org/activity data can't be accessed by repo-scoped tokens. | Large configuration surface, stale API compatibility risk, PAT requirement, generic infographic look; not recommended for a new lightweight dashboard. |
| [`Platane/snk`](https://github.com/Platane/snk) | Active (release `v3.5.0`, 2026-04-25); self-hosted action `Platane/snk/svg-only@v3` generates contribution snake SVG; used in current repo successfully. | Playful motion, but no repo ranking/telemetry; still a reasonable secondary visual. |
| [`DenverCoder1/github-readme-streak-stats`](https://github.com/DenverCoder1/github-readme-streak-stats) | Active (release `v1.8.2`, 2026-11-05); hosted + self-host options. | Streak metric is 0 or weak for this account; generic card; not relevant to ranking. |
| [`DenverCoder1/readme-typing-svg`](https://github.com/DenverCoder1/readme-typing-svg) / [`kyechan99/capsule-render`](https://github.com/kyechan99/capsule-render) | Repos live, not archived; typing SVG 9.5k stars, capsule-render 1.9k stars; hosted demos exist. | Recognizable 2021 template tells (typing text, waving gradient); decorative, not data-bearing; adds external host dependency. |
| [`antonkomarev/github-profile-views-counter`](https://github.com/antonkomarev/github-profile-views-counter) | Live service; last commit 2025-09-22; README explicitly calls it a **proof of concept**; counts page hits, not unique visitors; README notes visitor IP/UA unavailable because GitHub proxies images through Camo. | Vanity metric, spoofable/resettable; not appropriate for a security-focused profile. |
| **WakaTime** ([developers docs](https://wakatime.com/developers)) | API docs: do **not** use secret API key on a public website; use OAuth 2.0 tokens for "personal scripts, GitHub README stats"; API keys are write-only for plugins. Public profile settings needed for public stats cards (github-readme-stats README notes both public-display options must be enabled). | Measures editor/code time, not shipped repos; requires OAuth token if self-generated; adds privacy/secret handling; optional at best. |
| **GitHub Skyline** | `https://skyline.github.com/` now displays "The lights are out for now… They may come back on in the future…" and points to the official [`github/gh-skyline`](https://github.com/github/gh-skyline) CLI extension (not archived, ~1.4k stars; latest release feed 2026-05-22). Extension generates 3D-printable STL + ASCII preview. | Not a live/README image; web product unavailable; fun CLI art, not a dashboard replacement. |

**Verdict:** build the ranking dashboard as a self-generated SVG in the profile repo workflow (raw `output` branch, 5-minute cache, no third-party host or PAT), using the snake as an optional secondary visual. Keep third-party cards out unless a standard metric is explicitly wanted; if so, prefer the maintained action and pin its SHA.

---

## 5. Weighted repo scoring design

### 5.1 Why raw stars mislead on this account

Live snapshot: only 7 of 77 project repos have any stars (max 3), while 31 repos were created in 2026 and 15 pushed in the last 90 days. The most-starred repo, `go-cleanarch-api-template` (3★, 1 fork), has **4 total commits**, **no description**, **no license**, size 20 KB, and last push **2024-10-15**. Conversely, `kevelry` (0★) was created `2026-10-29`, pushed `2026-12-14`, has **≥301 commits** since Sep 17, Apache-2.0, 6 languages, and a clear security-tooling description. A raw star ranking puts the old template first and hides the current security/backend story. Stars are cumulative, lag new work, have high relative variance at 0–3, and are gameable; forks can be self-forks or incidental.

### 5.2 Proposed transparent formula (v1)

All signals normalized 0–1 at an explicit UTC cutoff. Filters first: exclude `fork == true`, `archived == true`, `name == username` (the profile repo), and optionally `size == 0`/no commits.

```
I = min(1, ln(1 + stars + 2*forks) / ln(11))               # impact; 10 weighted stars saturate
R = 0.5 ** (max(0, age_days) / 90)                          # recency; 90-day half-life, from pushed_at
A = min(1, ln(1 + commits_90d) / ln(101))                  # activity; 100 commits/90d saturate
C = 0.35*[description] + 0.25*[license]
  + 0.15*[homepage] + 0.15*[topics] + 0.10*[size >= 100KB] # metadata completeness
T = 1.00 if description/topics matches theme keywords      # security, CVE, bpf, DevSecOps,
                                                          # self-hosted, vulnerability, etc.
    0.50 if has any description
    0.25 if no description but has a language
    0.00 otherwise

base  = 100 * (0.20*I + 0.25*R + 0.25*A + 0.15*C + 0.15*T)
score = min(100, base + (5 if repo in curated_featured else 0))
```

- Weights sum to 1.00. `curated_featured` is a small explicit allowlist (`+5`) reviewed alongside the README's "Selected work" line; it can break close ties but cannot rescue a stale/empty repo from a bad score.
- `age_days = max(0, (cutoff - pushed_at).total_seconds()/86400)`; cutoff is UTC (`2026-12-16T06:00:00Z` for this snapshot).
- Optional variants: half-life 60/120 days depending on how much "currently building" matters; `log` base arbitrary (ratio is base-independent); `stars + 2*forks` is a policy choice and should be documented; license check treats `null`/`NOASSERTION`/`other` as absent; size threshold is a completeness indicator only, never a positive quality reward above 100 KB (large repos can be bloated assets/notebooks, e.g. old `Proyek` at 106 MB).
- Display 1 decimal and round only at presentation; show the cutoff timestamp and formula/version in footer or a `docs/` note. Ties: sort by score desc, then `pushed_at` desc, then name asc.

### 5.3 Explicit example calculation (real 2026-12-16 data)

Cutoff `2026-12-16T06:00:00Z`. Curated featured for this example: `kevelry`, `buktirilis` (both listed in current README Selected work); `go-cleanarch-api-template` not curated.

| Signal | `kevelry` | `buktirilis` | `go-cleanarch-api-template` |
|---|---:|---:|---:|
| Stars / forks | 0 / 0 | 0 / 0 | 3 / 1 |
| `pushed_at` / age at cutoff | 2026-12-14T11:56Z / **1.75 d** | 2026-11-23T16:38Z / **22.56 d** | 2024-10-15T05:52Z / **792.01 d** |
| Commits since 2026-09-17 | 301–400 | 46 | 0 (4 total all time) |
| Description / license | yes / Apache-2.0 | yes / null | no / null |
| Size ≥100 KB / homepage / topics | yes / no / no | yes / no / no | no / no / no |
| Language | TypeScript | Python | Go |
| `I` | `ln(1)/ln(11)=0.000` | `0.000` | `ln(1+3+2)/ln(11)=0.747` |
| `R` | `0.5^(1.75/90)=0.987` | `0.5^(22.56/90)=0.841` | `0.5^(792.01/90)=0.002` |
| `A` | `min(1, ln(1+301)/ln(101))=1.000` | `ln(47)/ln(101)=0.834` | `0.000` |
| `C` | 0.35+0.25+0.10 = **0.70** | 0.35+0.10 = **0.45** | **0.00** |
| `T` | 1.00 (security/CVE/self-hosted) | 1.00 (security/self-hosted) | 0.25 (no desc, has Go) |
| Base | `100*(0.20*0 + 0.25*0.987 + 0.25*1 + 0.15*0.70 + 0.15*1)` = **75.2** | `100*(0.20*0 + 0.25*0.841 + 0.25*0.834 + 0.15*0.45 + 0.15*1)` = **63.6** | `100*(0.20*0.747 + 0.25*0.002 + 0.25*0 + 0.15*0 + 0.15*0.25)` = **18.8** |
| Curated boost / **Score** | +5 / **80.2** | +5 / **68.6** | 0 / **18.8** |

Sanity check: `shirudo-poc` (0★, BSD-2-Clause, pushed 2026-12-13, 59 commits/90d) scores a base **72.1** / **77.1** with curated boost, showing recent security work clusters near the top even at 0 stars. A full ranking needs commit counts for all eligible repos; do not extrapolate this three-repo sample as the complete leaderboard.

### 5.4 Pitfalls and guardrails

- **Raw stars/forks:** dominated by legacy repos here; saturate with `log1p` and cap; forks weighted lower and can be gamed. Display "why" (score breakdown or tooltip in docs) rather than a naked number.
- **Recency source:** use `pushed_at`, not `updated_at`; note `pushed_at` can change from pushes to any branch/tag and does not measure default-branch commits, hence the separate `A` signal. Isolate date parsing to UTC ISO 8601.
- **Activity:** `/commits?since=` returns default branch only and includes non-owner commits; acceptable for personal repos but document it. If count via `per_page=1` + Link last page, be aware of empty repo `409`; if paginating `per_page=100`, cap requests after activity saturates. `/stats/participation` excludes merge commits and may return `202`; treat as optional.
- **Completeness:** many repos lack topics/homepage/license; keep metadata weight modest (15%) so missing metadata doesn't outweigh current shipping. `NOASSERTION`/`other` license should not count as a full license. Do not reward huge binary/notebook repos as "quality".
- **Theme fit:** keyword matching is gameable/ambiguous; keep it explicit and auditable; allow manual `curated_featured` addition (small +5) for strategic projects, with a reviewed list and date. Do not use a minimum stars threshold: with a 3-star maximum it would hide nearly everything; use a minimum score / missing-data policy if filtering is desired. Exclude forks/archived/profile repo explicitly; never silently include private/non-public data.
- **Precision/honesty:** do not show a "C+" or composite rank label; show the transparent score, its timestamp, and formula version/link. API data can lag by minutes; record cutoff in the artifact and README note. If fetch fails, keep last published output rather than publishing zeros/partial ranking.
- **Rate-limit-safe runs:** ~78 repo calls/day is cheap; cache ETags if you re-run; avoid parallel calls; do not use GraphQL for core signals unless token path is proven.

---

## 6. Design research: animated telemetry/radar dashboard

### 6.1 Current visual system (observed in repo assets)

- Two static headers, `1600×420`, 1,752 bytes each: `assets/header-light.svg` (paper `#EDF2EE`, ink `#0B1E22`, muted `#385459`, footer `#5F7779`, accent `#0C7C6B`) and `assets/header-dark.svg` (ink-bg `#091B1C`, ink `#F2F5EF`, muted `#B9D0C9`, footer `#85A29D`, accent `#6FC7B2`). Georgia serif display with system sans details; hairline rules at 16–18% opacity; role/img/title/desc set. README includes header + selected-work table + "also building" + contact links + snake at bottom.
- **Contrast (WCAG 2.1/2.2 SC 1.4.3: 4.5:1 normal text, 3:1 large text):**
  - Light: ink/bg **15.16:1**, muted/bg **7.18:1**, accent `#0C7C6B`/bg **4.51:1**, footer `#5F7779`/bg **4.21:1** (fails normal-text AA).
  - Dark: ink/bg **16.10:1**, muted/bg **10.91:1**, footer/bg **6.46:1**, accent/bg **8.85:1**.
  - At ~850 px GitHub desktop render width, 24 px text in a 1600-wide SVG becomes ≈**12.8 px** (22 px → ≈11.7 px). The current footer is small *and* below 4.5:1 in light mode; for the dashboard, use larger type and darken the light footer (e.g. `#4F686A` = 5.26:1, or `#4A6264` = 5.75:1). — [WCAG SC 1.4.3](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html)

### 6.2 What reads gimmicky vs delightful

- **Gimmicky / generic AI aesthetic:** purple-to-blue gradient hero banners, glassmorphism cards with drop shadows, neon glow/scanlines, emoji/rocket/sparkle icons, fake terminal "SYSTEM ONLINE" chrome, infinite spinning radar with no data meaning, typewriter text, animated numbers that loop forever, badge/icon walls, stacking multiple animated widgets (snake + typing + radar) on one page.
- **Delightful / credible for this profile:** motion that encodes the actual ranking change (bars grow once by score, a radar/sweep traces the latest active repo, a timestamp ticks to the snapshot), editorial typography, generous whitespace, hairline rules/ticks, restrained sage/ink palette, a static frame that still tells the whole story, visible methodology and UTC timestamp, respect for reduced motion. The current `Platane/snk` snake is a successful playful example because it maps directly to contribution cells; a ranking dashboard should similarly make motion **data-shaped**, not ambient decoration.
- **Evidence for template tells:** typing SVG/capsule-render are live and popular but are the recognizable decorative stack; GitHub's own quickstart/resume guidance emphasizes substantive profile content, images with alt, tables, and `<picture>` — [Quickstart](https://docs.github.com/en/get-started/writing-on-github/getting-started-with-writing-and-formatting-on-github/quickstart-for-writing-on-github). Editorial/data-viz craft (strong hierarchy, honesty about data, restrained animation) fits a security/backend engineer better than another card wall.

### 6.3 Recommended visual direction: "Field instrument / signal report"

Keep the sage/ink editorial identity and avoid SaaS-dashboard cards. A concrete composition for a 1400×560 (or 1280×520) SVG in both light/dark variants:

1. **Masthead row:** small-caps mono label `FIELD REPORT / REPOSITORY SIGNAL`, serif/sans title `Selected work, ranked`, right-aligned `2026-12-16 06:00 UTC` + `v1 formula`.
2. **Left column (~58%):** top 5 ranked rows. Big tabular rank (`01`…`05`), repo name in bold sans/Georgia, one-line outcome (truncated description, no emoji), a hairline lollipop/bar scaled to score, score value, and tiny component strip (`impact / recency / activity / completeness / fit`) or a compact legend. This is directly readable as a table if animation fails.
3. **Right column (~42%):** "signal plot": a clean radar/sonar dial or x/y scatter (x = recency, y = commit activity, radius or ring = score) with one dot per ranked repo, repo labels on top 3, concentric tick rings, and a single sweep highlight. Use radio/telemetry marks (ticks, crosshairs, small caps) rather than cards.
4. **Footer line:** `score = 0.20 impact + 0.25 recency + 0.25 activity + 0.15 completeness + 0.15 theme fit · +5 curated · source: GitHub REST · snapshot UTC`. This is the "editorial telemetry" hook: data journalism / observatory instrument, not neon sci-fi.
5. **Palette/type:** use the existing light/dark pairs; one accent (mint `#6FC7B2` on dark, deep teal `#0C7C6B` on light); no gradients, no shadows, no glass, no purple/neon; Georgia display + system sans body + system monospace (`ui-monospace, SFMono-Regular, Menlo, Consolas, monospace`) for labels/numerals. Keep total SVG lightweight (target <100 KB; no filters/blurs or external fonts).

### 6.4 Motion, contrast, and interaction constraints

- **Motion budget:** make the animation a **one-shot entrance** — bars extend with stagger (~60–100 ms), plot dots settle, a 90°–180° sweep/trace travels once — finishing within **≤5 seconds** and holding a fully readable static final frame. This avoids the WCAG 2.2 SC 2.2.2 trigger for auto-moving content lasting >5 s with no pause mechanism (embedded `<img>` cannot provide a pause button) and reduces the chance of distraction; include `@media (prefers-reduced-motion: reduce)` to render the final static state immediately (verified to work inside SVG `<img>`). Avoid flashing ≥3 Hz (WCAG 2.3.1), continuous spinning, bouncing, large parallax, or looping numbers. — [WCAG SC 2.2.2](https://www.w3.org/WAI/WCAG22/Understanding/pause-stop-hide.html), [WCAG SC 2.3.3](https://www.w3.org/WAI/WCAG22/Understanding/animation-from-interactions.html)
- **Implementation:** pure SVG + internal CSS/SMIL (no `<script>`, no external resources); verified that CSS animation state and SMIL state render inside `<img>` and script/external image are blocked; GitHub strips inline SVG in README, so ship the SVG as a file in `output` and embed with `<picture>` + absolute raw URLs. Keep animations as transform/opacity (translate/scale/stroke-dashoffset/opacity) rather than layout-heavy filters.
- **Light/dark:** generate the same data into light and dark SVGs, embed:
  ```html
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/momokii/momokii/output/repo-radar-dark.svg">
    <source media="(prefers-color-scheme: light)" srcset="https://raw.githubusercontent.com/momokii/momokii/output/repo-radar-light.svg">
    <img alt="Animated field-report ranking of momokii's repositories by recency, commit activity, metadata completeness, and security/infra theme fit; top entries kevelry, buktirilis, shirudo-poc; snapshot 2026-12-16 06:00 UTC." src="https://raw.githubusercontent.com/momokii/momokii/output/repo-radar-light.svg">
  </picture>
  ```
  Use `<picture>` rather than relying only on SVG-internal `prefers-color-scheme` because GitHub users can select a GitHub theme separately from OS/browser (high-contrast/colorblind themes also exist; don't encode meaning by color alone — add labels/values).
- **Accessibility:** `alt` must describe the dashboard's purpose and current top entries/timestamp (important if the image fails or for screen readers); internal `<title>/<desc>` + `role="img"` help standalone viewing. All key values must exist as SVG `<text>` in the final static frame; no essential text only in animated opacity-0 elements. Test with dark/light, reduced motion, zoomed view, and GitHub mobile width (~350–400 px).
- **Placement:** adding this dashboard directly under the header gives the profile a distinctive data story; consider **replacing** the snake with it or keeping snake as a small secondary footer visual — avoid two perpetual animations competing. Keep the header static so first paint is instant; the dashboard is the single motion moment.

---

## 7. UNVERIFIED / open checks

1. **Authenticated `GITHUB_TOKEN` + GraphQL `contributionsCollection`** for public user data: not executed (no token; GraphQL rate resource unauthenticated = 0). Docs say GraphQL requires auth; `lowlighter/metrics` (stale) says PAT required for some user/activity data. Test with a temporary fine-grained PAT if a contribution calendar is required.
2. **GITHUB_TOKEN reading public REST endpoints of other repos in this repo's workflow:** docs say public endpoints can be used unauthenticated; in Actions the token is repo-scoped and has a 1,000/hour repo budget. Not directly tested with a token here; validate in the first workflow run. If any endpoint rejects GITHUB_TOKEN, a fine-grained public-read PAT is the documented fallback (avoid classic broad PATs).
3. **Whether a `GITHUB_TOKEN` push to `output` counts as "repository activity"** for the 60-day scheduled-workflow disable rule: docs say "no repository activity" but do not define the exact activity set. Keep `workflow_dispatch` and verify scheduled runs remain enabled.
4. **Full timed animation loop progression** inside `<img>`: Chrome 160 confirmed CSS/SMIL mid-animation states and reduced-motion override, not long-running loop frame capture; Firefox/Safari behavior not tested (MDN restrictions apply broadly).
5. **Relative `<picture>` `srcset` paths in profile README:** relative `img` paths were observed working on live profiles; use absolute raw URLs for `output` branch assets regardless.
6. **WakaTime card current live behavior** not exercised (no account); docs/README claims about public-profile toggles and OAuth token are cited, not live-tested. WakaTime is not recommended for this repo-ranking use case.
7. **Exact `kevelry` commit count** is 301–400 (Link last page 4 at 100/page; page 4 not fetched); activity score saturates at 100 so ranking is unaffected.
8. **`stats-organization/github-stats-extended` self-host deploy docs** page is client-rendered; status verified via repo/action README and live hosted card, not a full deploy test.

---

## 8. Primary source index

**GitHub profile README / Markdown / images / Camo**
- [Managing your profile README](https://docs.github.com/en/account-and-profile/how-tos/profile-customization/managing-your-profile-readme)
- [About READMEs](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-readmes)
- [Quickstart for writing on GitHub](https://docs.github.com/en/get-started/writing-on-github/getting-started-with-writing-and-formatting-on-github/quickstart-for-writing-on-github)
- [Basic writing and formatting syntax](https://docs.github.com/en/get-started/writing-on-github/getting-started-with-writing-and-formatting-on-github/basic-writing-and-formatting-syntax)
- [About anonymized URLs (Camo)](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/about-anonymized-urls)
- [GitHub Blog: Proxying User Images](https://github.blog/2010-11-13-proxying-user-images/)
- [github/markup README](https://github.com/github/markup), [GFM Spec §6.11](https://github.github.com/gfm/#disallowed-raw-html-extension-)
- [atmos/camo (archived source)](https://github.com/atmos/camo) — [`server.coffee`](https://github.com/atmos/camo/blob/master/server.coffee), [`mime-types.json`](https://github.com/atmos/camo/blob/master/mime-types.json)
- [MDN: SVG as an image](https://developer.mozilla.org/en-US/docs/Web/SVG/Guides/SVG_as_an_image), [prefers-color-scheme](https://developer.mozilla.org/en-US/docs/Web/CSS/@media/prefers-color-scheme), [prefers-reduced-motion](https://developer.mozilla.org/en-US/docs/Web/CSS/@media/prefers-reduced-motion)
- [Managing your theme settings](https://docs.github.com/en/get-started/accessibility/managing-your-theme-settings), [What is GitHub Pages?](https://docs.github.com/en/pages/getting-started-with-github-pages/what-is-github-pages)
- Live checks: `https://github.com/momokii`, `POST https://api.github.com/markdown` (context `momokii/momokii`), raw headers for `https://raw.githubusercontent.com/momokii/momokii/{main,output}/…` on 2026-12-16.

**GitHub Actions**
- [Events that trigger workflows](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows) (`#schedule`, `#workflow_run`)
- [Disable and enable workflows](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/disable-and-enable-workflows)
- [Use GITHUB_TOKEN for authentication](https://docs.github.com/en/actions/tutorials/authenticate-with-github_token), [GITHUB_TOKEN concept](https://docs.github.com/en/actions/concepts/security/github_token)
- [Security hardening / secure use](https://docs.github.com/en/actions/reference/security/secure-use)
- [Workflow dependency lockfiles](https://docs.github.com/en/actions/concepts/security/workflow-dependency-lockfiles)
- [Managing GitHub Actions settings for a repository](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/enabling-features-for-your-repository/managing-github-actions-settings-for-a-repository)
- [Workflow syntax: permissions](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax#permissions)
- [Control workflow concurrency](https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/control-workflow-concurrency)
- [Billing for GitHub Actions](https://docs.github.com/en/billing/concepts/product-billing/github-actions)
- [crazy-max/ghaction-github-pages](https://github.com/crazy-max/ghaction-github-pages), [Platane/snk](https://github.com/Platane/snk)

**API / rate limits / GraphQL**
- [REST rate limits](https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api), [REST best practices](https://docs.github.com/en/rest/using-the-rest-api/best-practices-for-using-the-rest-api)
- [List repositories for a user](https://docs.github.com/en/rest/repos/repos#list-repositories-for-a-user), [List repository languages](https://docs.github.com/en/rest/repos/repos#list-repository-languages)
- [List commits](https://docs.github.com/en/rest/commits/commits#list-commits)
- [Get the weekly commit count (`stats/participation`)](https://docs.github.com/en/rest/metrics/statistics#get-the-weekly-commit-count)
- [Get a user](https://docs.github.com/en/rest/users/users#get-a-user)
- [Forming calls with GraphQL](https://docs.github.com/en/graphql/guides/forming-calls-with-graphql), [GraphQL rate limits](https://docs.github.com/en/graphql/overview/rate-limits-and-query-limits-for-the-graphql-api)
- [GraphQL schema docs](https://docs.github.com/public/fpt/schema.docs.graphql)

**Alternatives / design / standards**
- [anuraghazra/github-readme-stats](https://github.com/anuraghazra/github-readme-stats), [stats-organization/github-stats-extended](https://github.com/stats-organization/github-stats-extended), [github-readme-stats-action](https://github.com/stats-organization/github-readme-stats-action)
- [Ashutosh00710/github-readme-activity-graph](https://github.com/Ashutosh00710/github-readme-activity-graph), [lowlighter/metrics](https://github.com/lowlighter/metrics), [DenverCoder1/github-readme-streak-stats](https://github.com/DenverCoder1/github-readme-streak-stats)
- [antonkomarev/github-profile-views-counter](https://github.com/antonkomarev/github-profile-views-counter), [WakaTime developers/API docs](https://wakatime.com/developers), [skyline.github.com](https://skyline.github.com/), [github/gh-skyline](https://github.com/github/gh-skyline)
- [WCAG 2.2 SC 1.4.3 Contrast (Minimum)](https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html), [SC 1.1.1 Non-text Content](https://www.w3.org/WAI/WCAG22/Understanding/non-text-content.html), [SC 2.2.2 Pause, Stop, Hide](https://www.w3.org/WAI/WCAG22/Understanding/pause-stop-hide.html), [SC 2.3.3 Animation from Interactions](https://www.w3.org/WAI/WCAG22/Understanding/animation-from-interactions.html)
