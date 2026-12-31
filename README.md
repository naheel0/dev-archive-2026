# The 2026 Archive

A personal archive of my 2026: 3,663 GitHub contributions, 2,400 commits, 13 DEV posts, 42 comments written and 148 stars on [dev-skills](https://github.com/naheel0/dev-skills), all on one page.

Built for the [DEV New Year Challenge: Build Your 2026 Archive](https://dev.to/challenges/new-year-2026-12-30).

**Submission post:** [The 2026 Archive: My Year, Rebuilt From My Own Logs](https://dev.to/naheel0/the-2026-archive-my-year-rebuilt-from-my-own-logs-2k48)

> **Live:** https://archive.naheel.me/ (mirror: https://naheel0.github.io/dev-archive-2026/)

![The 2026 Archive](screenshots/cover.png)

## What is on the page

- **The year in numbers** — a 365-day contribution heatmap, active days, busiest day, PRs, issues, repositories and stars.
- **Twelve months, in order** — one entry per month with its contribution count, what the commits were for, new repositories and posts published that month.
- **Things I shipped** — five featured projects with real commit sparklines (12 monthly bars each), stack, commit count, stars and date range, plus the smaller practice repos.
- **The writing desk** — views by publish month, a tag-filterable list of all 13 DEV posts with views, reactions and comments, and the comments I wrote on other people's posts.
- **Nine skills, one loop** — dev-skills, the project that supplied the DEV numbers.
- **Next** — three things 2026 taught me and four goals for 2027.

No cookies, no analytics, no JavaScript frameworks. The page is pre-rendered HTML; the ~100 lines of vanilla JS only handle scroll reveals, the count-up numbers, the heatmap tooltip and the post tag filter.

## How it was built

Every number on the page comes from a file, not from memory.

| Source | What it supplies | Script |
|---|---|---|
| GitHub API + GraphQL via `gh` | Contributions calendar, 2,400 commits, PRs, issues, repositories, repo metadata and per-repo commit history | `scripts/fetch_sources.py` → `data/github_repos.json`, `data/contributions.json`, `data/repo_commits.json` |
| Local [dev-skills](https://github.com/naheel0/dev-skills) data store (`~/.claude/devto/devto.db` + `log.md`) | 13 posts with views/reactions/comments, 42 comments, follower count, last audit time | `scripts/export_devto.py` → `data/devto.json` |
| Hand-written notes | Month titles and notes, project summaries, lessons, 2027 goals | `content.json` |
| `scripts/build.py` | Merges the three above into `site/index.html` and `site/data.json` (Python stdlib only) | — |

Two honest notes about the data:

- Contribution counts include private/restricted contributions (298 of them), because the GitHub contribution calendar counts them. Repository commit counts only include public repositories listed in the snapshot.
- Stars are the count on 31 December 2026. `dev-skills` was created on 18 November 2026 and finished the year at 148 stars.

All 13 DEV posts are linked from the page, and the raw merged model is published at [`site/data.json`](site/data.json).

## Project layout

```
content.json              curated narrative: month notes, project copy, lessons, goals
data/                     committed snapshots (GitHub, DEV export, repo commits)
scripts/fetch_sources.py  refresh GitHub snapshots with the gh CLI
scripts/export_devto.py   export DEV numbers from the local dev-skills store
scripts/build.py          build site/index.html + site/data.json (stdlib only)
scripts/check.py          post-build checks: anchors, assets, counts, placeholders
site/                     the deployable static site (HTML, CSS, JS, fonts, og.png, data.json)
screenshots/              desktop and mobile captures for the challenge post
submission-post.md        draft DEV submission post
.github/workflows/pages.yml  build, check and deploy site/ to GitHub Pages
```

## Run locally

```bash
python scripts/build.py
python scripts/check.py
python -m http.server 8000 --directory site
# open http://localhost:8000
```

The committed `data/` snapshots are enough to rebuild the site from a clean clone. Only refresh them if you want newer numbers.

## Refresh the data

```bash
# needs: gh auth login, and dev-skills initialised at ~/.claude/devto
python scripts/fetch_sources.py
python scripts/export_devto.py
python scripts/build.py
python scripts/check.py
```

Set `DEVTO_HOME` to point `export_devto.py` at a different dev-skills data directory.

The featured five projects, the twelve month notes and the 2027 goals live in `content.json`; edit that file rather than the generated HTML.

## Deploy

### GitHub Pages

1. Create a public repository, for example `naheel0/dev-archive-2026`, and push this folder to `main`.
2. On GitHub: **Settings → Pages → Build and deployment → Source: GitHub Actions**.
3. The included workflow builds, checks and deploys `site/` on every push.

The site uses relative paths, so it works at both `https://archive.naheel.me/` and `https://naheel0.github.io/dev-archive-2026/`. The `og:image` URL in the `HTML_TEMPLATE` at the bottom of `scripts/build.py` points at the custom domain; update it there and rebuild if the domain changes.

### Any static host

`site/` is the whole site; point Cloudflare Pages, Netlify or Vercel at it with no build command (or `python scripts/build.py` if you want Pages to rebuild from `data/`).

## Credits

- The DEV numbers come from **[dev-skills](https://github.com/naheel0/dev-skills)** (MIT), my own agent-skills project. Its SQLite store and markdown log are the source for posts, views, comments and followers.
- Typefaces: **Instrument Serif** (SIL Open Font License) and **Google Sans Flex / Google Sans Code** (SIL Open Font License, self-hosted; licence files are in `site/fonts/`).
- Social preview card source: `site/og-card.html`, rendered to `site/og.png` at 1200×630.
- Everything else (build script, markup, CSS, JS) is in this repository, MIT licensed.
