<!--
DEV submission draft (not published yet).

Before publishing:
1. Confirm the public repo and deployed site are still reachable.
2. Upload screenshots/cover.png as the cover image in the DEV editor.
3. Read once for anything that does not sound like you.
4. This file is a draft only; it has not been published.
-->

---
title: "The 2026 Archive: My Year, Rebuilt From My Own Logs"
published: true
tags: devchallenge, newyearchallenge
cover_image: https://img.naheel.me/img/new-year-2026-archive-cover.png
---

*This is a submission for the [DEV New Year Challenge: Build Your 2026 Archive](https://dev.to/challenges/new-year-2026-12-30)*

## What I Built

[The 2026 Archive](https://naheel0.github.io/dev-archive-2026/) is a single page that keeps my whole year: 3,663 GitHub contributions, 2,400 commits, 13 DEV posts, 42 comments I wrote on other people's posts and 148 stars on dev-skills.

It has six sections:

- **The year in numbers.** A 365-day contribution heatmap and six totals: 363 active days, 12 February as the busiest day (62 contributions), 261 pull requests, 188 issues, 55 repositories and 159 stars.
- **Twelve months, in order.** Every month gets its contribution count, what the commits were for, new repositories and posts published that month.
- **Things I shipped.** Five projects with real commit sparklines, one bar per month. The smaller practice repos are listed below them.
- **The writing desk.** Views by publish month, all 13 DEV posts with views, reactions and comments, and a tag filter.
- **Nine skills, one loop.** dev-skills, the project that supplied every DEV number on the page.
- **Next.** Three things 2026 taught me and four goals for 2027.

The year was not loud for most of it. I published my first DEV post on 29 October. Almost everything on the writing side happened in the last ten weeks.

## Demo

Live: **https://naheel0.github.io/dev-archive-2026/**

![The 2026 Archive hero: 3,663 contributions, 2,400 commits, 13 posts and 148 stars](https://img.naheel.me/img/archive-2026-desktop-hero.png)

![The 2026 Archive on mobile](https://img.naheel.me/img/archive-2026-mobile-hero.png)

![The 2026 Archive year in numbers: contribution heatmap, 363 active days, 261 pull requests](https://img.naheel.me/img/archive-2026-desktop-numbers.png)

![The 2026 Archive: projects shipped with commit sparklines](https://img.naheel.me/img/archive-2026-desktop-projects.png)

![The 2026 Archive writing desk: 13 posts, 491 views, 20 reactions, 61 comments](https://img.naheel.me/img/archive-2026-desktop-writing.png)

![The 2026 Archive dev-skills section: 148 stars, 45 commits, 43 days, 9 skills](https://img.naheel.me/img/archive-2026-desktop-skills.png)

## Code

Public repository: **https://github.com/naheel0/dev-archive-2026**

The archive is plain HTML, CSS and vanilla JS. Python stdlib builds it. There is no framework, no analytics and no cookies.

## How I Built It

I did not type any of these numbers in from memory. Each one was already being logged somewhere, so the project was mostly plumbing.

**GitHub.** `scripts/fetch_sources.py` calls the GraphQL API for the 2026 contribution calendar and the REST API for repository metadata and commit history. Commit history paging is capped at 800 commits per repo, which is enough for everything here. The biggest featured repo, GameHub, has 106 commits in 2026.

**DEV.** This part is dev-skills, my own agent-skills project from November. Its SQLite store and markdown log keep every post with its views, reactions and comments, plus a log of the comments I leave on other posts. `scripts/export_devto.py` reads `~/.claude/devto/devto.db` and `log.md` and writes `data/devto.json`. No API key is needed for the export.

**The build.** `scripts/build.py` merges the committed snapshots with `content.json` (my month notes, project copy and goals) and writes `site/index.html` and `site/data.json`. The page is pre-rendered, so it reads fine without JavaScript. The ~100 lines of JS handle the heatmap tooltip, the count-up stats, the tag filter and scroll reveals.

```bash
python scripts/export_devto.py   # DEV numbers from the local dev-skills store
python scripts/fetch_sources.py  # GitHub graph, repos and commit history
python scripts/build.py          # render site/index.html + site/data.json
python scripts/check.py          # anchors, assets, counts, no placeholders
```

**Credit where it is due.** dev-skills existed before this challenge and is not new work submitted as new. The archive is a new project: the data pipeline, the page, the copy and the design. The DEV stats come straight from dev-skills, and the archive links to it in the skills section and in the colophon.

**Two data notes.**

- The GitHub contribution total includes 298 private or restricted contributions, because the contribution calendar counts them. Repository commit counts only cover public repos.
- Stars are the count on 31 December 2026. dev-skills was created on 18 November and finished the year at 148 stars.

**What surprised me when the numbers came in:**

- 363 active days out of 365. The quietest month was June with 123 contributions, yet the graph never really flatlined.
- March was the biggest month by contributions (577). December was the loudest by everything else: nine posts, 42 comments and two releases, with 355 contributions.
- 105 of FarmClaim's 115 commits landed in July and August. A harvest month looks like a wall of green on the graph.
- 29 October is the day I published my first DEV post. It is also the last commit day of job-mail-tracker, which took 32 commits in two days.
- 148 stars in 43 days for dev-skills. I would not have guessed that on 18 November.

## Prize Categories

None. I am only submitting for the overall winner spots.

---

*Built solo for the DEV New Year Challenge. The archive is at https://naheel0.github.io/dev-archive-2026/ and the source is at [naheel0/dev-archive-2026](https://github.com/naheel0/dev-archive-2026).*
