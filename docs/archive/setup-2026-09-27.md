# GitHub Profile Setup Guide

<!-- markdownlint-disable MD013 -->

This guide takes the project folder from fresh local repo to a finished GitHub profile page. The profile is driven by a public repository named exactly `<USERNAME>/<USERNAME>`, for example `kelanach/kelanach`. A scheduled workflow keeps a contribution "snake" animation updated on the `output` branch. Work through the parts in order: A creates the repo, B puts the files on GitHub, C pins repositories, D runs the snake workflow, E verifies the result.

Section names in "Fill in the README.md tokens" match the headings in `README.md`, so you can map every step of this guide to the exact spot in the file it edits.

## Prerequisites

- A GitHub account. Wherever this guide writes `<USERNAME>`, substitute your handle. The worked example handle is `kelanach`.
- `git` installed locally. Check it:

```bash
git --version
```

- SSH access to GitHub, needed for path B2. Test it:

```bash
ssh -T git@github.com
```

If that fails, use the web upload path (B1), or set up an SSH key before continuing.

- The `gh` CLI is not installed on this machine. Path B3 documents the `gh` commands anyway and is marked optional for that reason.

## Files in this project

| File | Purpose |
| --- | --- |
| `README.md` | The profile page itself. Contains `<TOKEN>` placeholders to fill in. |
| `RESEARCH.md` | Research and design notes. |
| `CONFIG.md` | Token worksheet holding your final values. Deliverable; create it if it does not exist yet. |
| `SETUP.md` | This guide. |
| `.github/workflows/snake.yml` | Workflow named `Generate Snake`. Builds the snake SVGs and publishes them to the `output` branch. |

## Fill in the README.md tokens

`README.md` opens with a token table inside an HTML comment. Replace every bracketed token in place, keep the section order, and keep the `<!-- markdownlint-disable MD013 MD033 MD041 -->` line. Store your decisions in `CONFIG.md` as you go. The subsections below carry the same titles as the `README.md` sections.

### Top of file (banner and tagline)

`<DISPLAY_NAME>`, `<TAGLINE>`, and `<TYPING_LINE_1>` through `<TYPING_LINE_4>` feed the waving banner and the typing animation. URL-encode spaces in any value that ends up inside a URL, so a space becomes `%20`.

### About

Four plain-text values: `<CURRENTLY>`, `<LEARNING>`, `<ASK_ME_ABOUT>`, `<FUN_FACT>`. One line each.

### Connect

Full URLs, nothing left placeholder-shaped: `<LINKEDIN_URL>`, `<TWITTER_URL>`, `<PORTFOLIO_URL>`, and `<EMAIL>`.

### Tech Stack

Two comma-separated id lists from skillicons.dev: `<SKILLICONS_TOP>` for languages, for example `js,ts,py`, and `<SKILLICONS_TOOLS>` for tools, for example `git,docker,linux`.

### Featured Projects

`<FEATURED_REPO_1>` through `<FEATURED_REPO_3>`, their `<FEATURED_DESC_1>` through `<FEATURED_DESC_3>` descriptions, and `<STARS_1>` through `<STARS_3>`. Repo names must match real repositories under your account, because each name turns into a link.

### Stats and footer

`<USERNAME>` appears in every stats image URL, the profile views counter, and the two snake images at the bottom. Once the top-of-file and section tokens are done, this block needs no further edits. The stats images come from third-party services and render from public data only.

## Part A: Create the `<USERNAME>/<USERNAME>` repository

GitHub renders a profile README only from a public repo whose name exactly matches your username. That exact match is the whole trick, so be precise here.

1. Open <https://github.com/new>.
2. Owner: your personal account, not an organization.
3. Repository name: your exact username, for example `kelanach`. GitHub shows a hint when the name matches your handle, because this is the special profile-repo name.
4. Visibility: **Public**. A private repo never renders on the profile.
5. Check **Add a README**. This creates an initial commit and gives the repo a real default branch.
6. Leave every other option off. Click **Create repository**.
7. New repositories default to the `main` branch. Confirm the branch selector on the repo page reads `main`.

If the name is taken: open `github.com/<USERNAME>/<USERNAME>` and look at whose repo it is. In practice it is almost always your own older repo, in which case reuse it: make it public, confirm the default branch is `main`, and continue at Part B. If it genuinely belongs to someone else, contact GitHub Support.

If you created it with the wrong name: open the repo, go to Settings, edit **Repository name** to your exact username, click **Rename**. GitHub redirects old links after a rename.

If the default branch is not `main`: go to Settings and use the **Default branch** control to switch it to `main`.

## Part B: Put the files on GitHub

End state: branch `main` of `<USERNAME>/<USERNAME>` contains `README.md`, `RESEARCH.md`, `CONFIG.md`, `SETUP.md`, and `.github/workflows/snake.yml`. Pick exactly one of the three paths below. Path B1 needs no local tools, B2 uses plain git, B3 uses `gh` and is optional.

### B1. Web UI upload (no local tools needed)

1. Open the repo page. Click **Add file**, then **Upload files**.
2. Drag in `README.md`, `RESEARCH.md`, and `SETUP.md` from the project folder. Add `CONFIG.md` here too once you have written it. Uploading `README.md` over the one created in Part A replaces it; GitHub shows that in the file list before you commit.
3. Type a commit message such as `Add profile files`, keep **Commit directly to the `main` branch** selected, and click **Commit changes**.
4. The workflow file cannot be created by drag and drop into a new folder. Click **Add file**, then **Create new file**. In the filename box type `.github/workflows/snake.yml`, where typing the `/` characters creates the folders. Paste the full contents of your local `.github/workflows/snake.yml`. Add a commit message and click **Commit changes**.

### B2. git CLI

Run these from the project folder. First confirm the local branch:

```bash
git branch --show-current
```

Expect `main`. If it prints anything else, rename the branch:

```bash
git branch -M main
```

Stage and commit the files. If `CONFIG.md` does not exist yet, drop it from the `git add` line and add it later:

```bash
git add README.md RESEARCH.md CONFIG.md SETUP.md .github/workflows/snake.yml
git commit -m "Add profile files"
```

Point the repo at GitHub and push:

```bash
git remote add origin git@github.com:<USERNAME>/<USERNAME>.git && git push -u origin main
```

Two situations to expect:

- `remote origin already exists`: check what it points at with `git remote -v`, then reset it with `git remote set-url origin git@github.com:<USERNAME>/<USERNAME>.git` and push again.
- The push is rejected because the remote already has the README created in Part A. Reconcile with `git pull --rebase origin main` and then `git push -u origin main`. If the rebase stops with a README.md conflict, keep your local version with `git checkout --theirs README.md && git add README.md && git rebase --continue`, then push. If you are certain your local copies are the ones you want to keep, `git push --force -u origin main` replaces the remote files.

### B3. gh CLI (optional)

`gh` is not installed on this machine, so this path is optional. Install `gh` and run `gh auth login` first, then:

```bash
gh repo create <USERNAME>/<USERNAME> --public --source=. --push
```

This creates the repo and pushes the current branch in one step. If you already created the repository in Part A, skip B3 entirely; the command stops with an "already exists" error rather than damaging anything.

## Part C: Pin repositories to your profile

1. Open your profile at `github.com/<USERNAME>`.
2. Click **Customize your pins**.
3. Select up to 6. Eligibility: public repositories you own, or repositories you contributed to within the last year. Forks cannot be pinned.
4. A sensible set: `<USERNAME>/<USERNAME>` itself, plus the repos named in the Featured Projects table of `README.md`.

## Part D: Enable and run the Generate Snake workflow

The file `.github/workflows/snake.yml` defines a workflow named `Generate Snake`. It triggers on every push to `main`, on a daily schedule at 00:00 UTC, and on manual dispatch. It renders two SVGs, `github-contribution-grid-snake.svg` and `github-contribution-grid-snake-dark.svg`, and publishes them to a branch named `output`. It uses the built-in `GITHUB_TOKEN` with `contents: write`, already declared in the file, so no extra secrets are needed.

1. Open the **Actions** tab on the repo page. If GitHub shows a banner asking you to confirm workflow runs, click **I understand my workflows, go ahead and enable them**.
2. In the left sidebar, click **Generate Snake**.
3. Open the **Run workflow** dropdown, keep branch `main` selected, and click the **Run workflow** button.
4. Wait about a minute, then refresh. The run should finish with a green check. Note that the push to `main` in Part B already triggered a run on its own, so a completed run may exist before you dispatch one.
5. Confirm the output branch: on the code tab, open the branch dropdown and look for `output`. It contains the two SVG files.
6. Confirm the image resolves: open `https://raw.githubusercontent.com/<USERNAME>/<USERNAME>/output/github-contribution-grid-snake.svg` in a browser. You should see the snake.

Until this branch exists, the snake picture at the bottom of the profile shows broken-image text. That is expected before the first run.

## Part E: Verify the profile

Open `github.com/<USERNAME>` in a normal window and once in a private window, or hard-refresh, to bypass your browser cache. Checklist:

- Banner and typing animation render.
- About, Connect, Tech Stack, and Featured Projects show your values with no leftover `<TOKEN>` brackets.
- Stats images render. They are third-party services and are occasionally rate-limited; if one is blank, retry later.
- The snake appears at the bottom, in both light and dark color schemes.
- Your pinned repositories show.

To catch forgotten tokens, search the file:

```bash
grep -n "<[A-Z_]" README.md
```

The only hits you may ignore are inside the token-table comment block at the top of `README.md`; delete that block once every token is replaced.

## Troubleshooting

| Symptom | Cause | Fix |
| --- | --- | --- |
| Profile shows no README at all | The `<USERNAME>/<USERNAME>` repo is private | Repo Settings, Danger Zone, Change visibility, make it public. Profile READMEs render from public repos only. |
| Profile ignores the repo although it exists | Repo name is not exactly your username | Settings, edit Repository name to your exact username, Rename. The match is what flips the profile rendering on. |
| Profile area is blank under your username | `README.md` is empty | A non-empty `README.md` is required. Add content through B1 or B2, commit to `main`, refresh the profile. |
| Pushes do not trigger the snake; files landed on a different branch | Default branch is not `main`, and the workflow only triggers on pushes to `main` | Settings, Default branch, set it to `main`. Re-run `Generate Snake` per Part D. |
| Old versions of the snake or stats images keep showing after edits | GitHub's Camo proxy caches images and serves stale copies | Change the URL so the cache misses: version the filename, or append `?v=1` (then `?v=2`, and so on) to the image `src`. Camo purges automatically when the URL changes; there is no manual purge button. |
| Everything is set up correctly, but the profile README will not appear on a public repo named after your username created before July 2020 | Repos with that name created before July 2020 do not get profile READMEs automatically | Open the `<USERNAME>/<USERNAME>` repo and use the **Share to profile** prompt GitHub shows there, once. Repos with that name created July 2020 or later need no opt-in. |
| README renders on an organization page but not on your personal profile | Organization profile READMEs use a different mechanism: a public repo named `.github` containing `profile/README.md`, and that mechanism is org-only | For your personal profile, the README must live in `<USERNAME>/<USERNAME>` under your personal account. The `.github` plus `profile/README.md` setup does nothing for user profiles. |
| Uncertainty: is any of this GitHub Pages? | Profile README and GitHub Pages are two different features | No Pages involved here. See the comparison box directly below this table. |

### Profile README vs GitHub Pages

| | Profile README, this guide | GitHub Pages |
| --- | --- | --- |
| Repository | `<USERNAME>/<USERNAME>`, exact username match | Any repo; the classic one is named `<owner>.github.io` |
| What you write | Markdown in `README.md`, rendered by GitHub as-is | A full static site, HTML or Markdown built through Pages |
| Where it appears | Directly on your profile page at `github.com/<USERNAME>` | A separate website at `https://<owner>.github.io` |
| Setup | Parts A through E of this guide | Pages settings, a theme or site builder, and its own deploys |

If you only want the profile page and the snake, skip GitHub Pages entirely. The snake images are served from the `output` branch through raw.githubusercontent.com, which has nothing to do with Pages.
