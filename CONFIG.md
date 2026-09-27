# Profile Personalization Quick Reference

<!-- markdownlint-disable MD013 -->

Every placeholder token in README.md in one place. Replace in place, keep the section order. Counts include the legend in the top comment block. Text-position tokens are backslash-escaped in the source (like `\<TAGLINE\>`); drop the backslashes when you replace them.

## Token table

| Token | Where in README | How to find the value | Example |
| --- | --- | --- | --- |
| `<USERNAME>` (x17) | Featured repo links, stats URLs, profile views counter, snake image paths | Slug in your github.com profile URL | `kelanach` |
| `<DISPLAY_NAME>` (x3) | Banner alt text and banner text param | Name as you want it on the waving banner; URL-encode spaces in the text param | `Kelana C.` / `Kelana%20C.` |
| `<TAGLINE>` (x2) | Blockquote under the banner | One-line positioning statement | `Backend engineer who ships small tools.` |
| `<TYPING_LINE_1>` (x2) | Typing SVG, line 1 | Short phrase; URL-encode spaces, no semicolons inside a line | `Hi%2C%20I%20build%20CLIs` |
| `<TYPING_LINE_2>` (x2) | Typing SVG, line 2 | Short phrase; URL-encode spaces | `Go%20and%20TypeScript%20daily` |
| `<TYPING_LINE_3>` (x2) | Typing SVG, line 3 | Short phrase; URL-encode spaces | `Open%20to%20backend%20work` |
| `<TYPING_LINE_4>` (x2) | Typing SVG, line 4 | Short phrase; URL-encode spaces | `Coffee%20driven%20commits` |
| `<LINKEDIN_URL>` (x2) | Connect badge href | Full profile URL from LinkedIn | `https://www.linkedin.com/in/kelanach` |
| `<TWITTER_URL>` (x2) | Connect badge href | Full profile URL from X | `https://x.com/kelanach` |
| `<PORTFOLIO_URL>` (x2) | Connect badge href | Your site root URL | `https://kelanach.dev` |
| `<EMAIL>` (x2) | mailto link in Connect | The address you want contacted at | `me@kelanach.dev` |
| `<SKILLICONS_TOP>` (x2) | Tech Stack, languages row | Slugs from skillicons.dev, comma separated, no spaces | `ts,py,go,rs` |
| `<SKILLICONS_TOOLS>` (x2) | Tech Stack, tools row | Slugs from skillicons.dev, comma separated, no spaces | `docker,git,linux,vscode` |
| `<FEATURED_REPO_1>` (x3) | Featured table, repo 1 link text and URL | Repo name exactly as on GitHub | `dotfiles` |
| `<FEATURED_REPO_2>` (x3) | Featured table, repo 2 link text and URL | Repo name exactly as on GitHub | `todo-cli` |
| `<FEATURED_REPO_3>` (x3) | Featured table, repo 3 link text and URL | Repo name exactly as on GitHub | `k8s-lab` |
| `<FEATURED_DESC_1>` (x2) | Featured table, repo 1 description | One line on what it does | `My machine setup as code.` |
| `<FEATURED_DESC_2>` (x2) | Featured table, repo 2 description | One line on what it does | `Terminal todo app in Go.` |
| `<FEATURED_DESC_3>` (x2) | Featured table, repo 3 description | One line on what it does | `Home Kubernetes playground.` |
| `<STARS_1>` (x2) | Featured table, repo 1 stars | Star count shown on the repo | `12` |
| `<STARS_2>` (x2) | Featured table, repo 2 stars | Star count shown on the repo | `3` |
| `<STARS_3>` (x2) | Featured table, repo 3 stars | Star count shown on the repo | `0` |
| `<CURRENTLY>` (x2) | About bullet "Currently" | What you are working on now | `A CLI for repo hygiene.` |
| `<LEARNING>` (x2) | About bullet "Learning" | Current learning topic | `Rust async internals.` |
| `<ASK_ME_ABOUT>` (x2) | About bullet "Ask me about" | Topics people should ask about | `Go, CI pipelines, dotfiles.` |
| `<FUN_FACT>` (x2) | About bullet "Fun fact" | One human detail | `I read paper maps for fun.` |

## Bulk replace

```bash
sed -i 's/<USERNAME>/kelanach/g' README.md
```

Replace `kelanach` with your real handle. Confirm the handle from your github.com profile URL first; the repo must be named `<handle>/<handle>` for the stats and snake URLs to resolve.

Note: this one-liner only hits unescaped tokens. Text-position tokens are backslash-escaped, so edit those by hand.

## 10-minute checklist

1. Confirm your handle on github.com, then run the sed one-liner above (17 replacements).
2. Replace `<DISPLAY_NAME>` and `<TAGLINE>`.
3. Replace `<TYPING_LINE_1>` through `<TYPING_LINE_4>`, URL-encoding spaces.
4. Replace `<LINKEDIN_URL>`, `<TWITTER_URL>`, `<PORTFOLIO_URL>`, `<EMAIL>`.
5. Pick slugs on skillicons.dev, then fill `<SKILLICONS_TOP>` and `<SKILLICONS_TOOLS>`.
6. Fill `<FEATURED_REPO_1..3>`, `<FEATURED_DESC_1..3>`, `<STARS_1..3>`.
7. Fill `<CURRENTLY>`, `<LEARNING>`, `<ASK_ME_ABOUT>`, `<FUN_FACT>`, removing backslash escapes as you go.
8. Commit and push to main.
9. Dispatch the snake workflow once manually (steps in SETUP.md).
10. Run the grep below (expect no output), then open the profile and check every image renders.

```bash
grep -oE '<[A-Z][A-Z_0-9]*>' README.md | sort | uniq -c
```

## Do not touch

- Theme params `tokyonight` and `tokyo-night` on all four stats URLs.
- `hide_border=true` on the stats images.
- The `<picture>` blocks with dark and light snake sources.
- Workflow refs `Platane/snk/svg-only@v3` and `crazy-max/ghaction-github-pages@v4`.
- The `output` branch in the snake image paths.
- The komarev counter `color=blueviolet` and `style=flat-square`.

Inventory verified against README.md by grep: 26 distinct tokens, no missing, no extra. Counts: `<USERNAME>` x17, `<DISPLAY_NAME>` x3, `<FEATURED_REPO_1..3>` x3 each, all others x2.
