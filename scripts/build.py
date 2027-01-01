#!/usr/bin/env python3
"""Build the 2026 archive site from content.json + data/*.json.

    python scripts/build.py

Writes site/index.html and site/data.json. No third-party packages.
"""

from __future__ import annotations

import calendar
import html
import json
import re
import sys
from collections import Counter
from datetime import date, datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
SITE = ROOT / "site"
YEAR = 2026
SNAPSHOT = "31 December 2026"

MONTH_SHORT = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def load(name: str):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def esc(value) -> str:
    return html.escape(str(value), quote=True)


def num(value) -> str:
    return f"{int(value):,}"


def int_or_zero(value) -> int:
    try:
        return int(str(value).strip())
    except (TypeError, ValueError):
        return 0


def main() -> None:
    content = json.loads((ROOT / "content.json").read_text(encoding="utf-8"))
    devto = load("devto.json")
    contrib = load("contributions.json")
    repos = {r["name"]: r for r in load("github_repos.json")}
    repo_commits = load("repo_commits.json")

    # ------------------------------------------------------------ derive
    posts = []
    for p in devto["posts"]:
        posts.append({
            "date": p["date"],
            "title": p["title"],
            "url": p["published"],
            "views": int_or_zero(p["views"]),
            "reactions": int_or_zero(p["reactions"]),
            "comments": int_or_zero(p["comments"]),
            "tags": [t.strip() for t in (p["tags"] or "").split(",") if t.strip()],
            "formula": p["formula_id"] if p["formula_id"] not in ("", "n/a") else "",
            "series": "" if p["series"] in ("none", "") else p["series"],
            "human": int_or_zero(p["human_score"]) if p["human_score"] else None,
            "first_line": p["first line"],
        })
    posts.sort(key=lambda p: p["date"])

    comments = devto["comments"]
    comment_words = sum(c["words"] for c in comments)
    comment_scores = [c["human_score"] for c in comments if c["human_score"]]
    comment_threads = len({c["post"] for c in comments})

    days = contrib["days"]
    day_counts = {d["date"]: d["contributionCount"] for d in days}
    month_contrib = Counter()
    for d in days:
        month_contrib[d["date"][:7]] += d["contributionCount"]
    best_day, best_count = max(day_counts.items(), key=lambda kv: (kv[1], kv[0]))
    active_days = sum(1 for v in day_counts.values() if v > 0)

    def repo_months(name: str) -> dict:
        return {k: v for k, v in repo_commits.get(name, {}).get("months", {}).items() if k.startswith(str(YEAR))}

    def repo_year_commits(name: str) -> int:
        return sum(repo_months(name).values())

    def first_2026_date(name: str, repo: dict) -> str:
        first = repo_commits.get(name, {}).get("first", "")
        if first.startswith(str(YEAR)):
            return first
        months = sorted(repo_months(name))
        return f"{months[0]}-01" if months else repo["created"]

    projects = []
    for idx, meta in enumerate(content["projects"], start=1):
        repo = repos[meta["name"]]
        months = repo_months(meta["name"])
        active = sorted(months)
        projects.append({
            **meta,
            "index": idx,
            "url": repo["html_url"],
            "description": repo["description"],
            "language": repo["language"],
            "stars": repo["stars"],
            "created": repo["created"],
            "commits": repo_year_commits(meta["name"]),
            "first": first_2026_date(meta["name"], repo),
            "last": repo["pushed"],
            "months": months,
        })

    smaller = []
    for meta in content["smaller_repos"]:
        repo = repos[meta["name"]]
        months = repo_months(meta["name"])
        active = sorted(months)
        smaller.append({
            **meta,
            "url": repo["html_url"],
            "description": repo["description"],
            "language": repo["language"],
            "stars": repo["stars"],
            "commits": repo_year_commits(meta["name"]),
            "first": first_2026_date(meta["name"], repo),
            "last": repo["pushed"],
        })

    stars_total = sum(r["stars"] for r in repos.values())
    stars_2026 = sum(r["stars"] for r in repos.values() if r["created"].startswith(str(YEAR)))
    dev_skills = repos["dev-skills"]
    dev_skills_days = (date(YEAR, 12, 31) - date.fromisoformat(dev_skills["created"])).days

    tag_counts = Counter(t for p in posts for t in p["tags"])
    total_views = sum(p["views"] for p in posts)
    total_reactions = sum(p["reactions"] for p in posts)
    total_post_comments = sum(p["comments"] for p in posts)
    top_post = max(posts, key=lambda p: p["views"])
    first_post = posts[0]

    # ------------------------------------------------------------ months
    months = []
    for i, mm in enumerate(content["months_order"]):
        key = f"{YEAR}-{mm}"
        meta = content["months"][mm]
        month_posts = [p for p in posts if p["date"][:7] == key]
        highlights = []
        for extra in meta.get("extras", []):
            highlights.append(extra)
        for name, repo in repos.items():
            if repo["created"][:7] == key:
                proj = next((p for p in projects if p["name"] == name), None)
                highlights.append({
                    "date": repo["created"],
                    "kind": "repo",
                    "title": proj["display"] if proj else name,
                    "meta": f"New repository · {repo['language'] or 'code'}",
                    "href": repo["html_url"],
                })
        for p in month_posts:
            highlights.append({
                "date": p["date"],
                "kind": "post",
                "title": p["title"],
                "meta": f"{p['views']} views · {p['comments']} comments",
                "href": p["url"],
            })
        highlights.sort(key=lambda h: (h.get("date", ""), {"moment": 0, "repo": 1, "post": 2}.get(h["kind"], 3)))
        months.append({
            "key": key,
            "num": mm,
            "name": content["month_names"][i],
            "short": MONTH_SHORT[i],
            "title": meta["title"],
            "note": meta["note"],
            "contributions": month_contrib.get(key, 0),
            "posts": len(month_posts),
            "highlights": highlights,
        })
    max_month = max(m["contributions"] for m in months)

    # ------------------------------------------------------------ html
    heatmap_months = []
    seen_months = set()
    for idx, d in enumerate(days):
        mk = d["date"][:7]
        if mk not in seen_months:
            seen_months.add(mk)
            heatmap_months.append({"label": MONTH_SHORT[int(mk[5:7]) - 1], "week": idx // 7})

    heat_cells = []
    for d in days:
        c = d["contributionCount"]
        level = 0 if c == 0 else 1 if c <= 4 else 2 if c <= 9 else 3 if c <= 19 else 4
        dt = date.fromisoformat(d["date"])
        label = f"{dt.strftime('%d %b %Y')}: {c} contribution{'s' if c != 1 else ''}"
        heat_cells.append(
            f'<span class="hm__cell hm__cell--{level}" data-date="{d["date"]}" data-count="{c}" '
            f'data-label="{esc(label)}" aria-hidden="true"></span>'
        )
    # pad the first week so columns start on Sunday
    first_wd = (date(YEAR, 1, 1).weekday() + 1) % 7  # Sunday=0
    heat_padding = '<span class="hm__cell hm__cell--void" aria-hidden="true"></span>' * first_wd
    last_wd = (date(YEAR, 12, 31).weekday() + 1) % 7
    heat_padding_end = '<span class="hm__cell hm__cell--void" aria-hidden="true"></span>' * (6 - last_wd)
    heat_month_labels = "".join(
        f'<span style="--w:{m["week"]}">{m["label"]}</span>' for m in heatmap_months
    )

    hero_stats = [
        (num(contrib["totalContributions"]), "contributions", "GitHub graph, 2026"),
        (num(contrib["totalCommitContributions"]), "commits", "public and private"),
        (num(len(posts)), "posts", "published on DEV"),
        (num(dev_skills["stars"]), "stars", "on dev-skills"),
    ]
    hero_stats_html = "".join(
        f'<div class="stat reveal"><span class="stat__num" data-count="{v.replace(",", "")}">{v}</span>'
        f'<span class="stat__label">{esc(label)}</span><span class="stat__note">{esc(note)}</span></div>'
        for v, label, note in hero_stats
    )

    number_cells = [
        (f"{active_days}<span>/365</span>", "active days", "Only two dates without a contribution."),
        (esc(datetime.strptime(best_day, "%Y-%m-%d").strftime("%d %b")), "busiest day", f"{best_count} contributions on {datetime.strptime(best_day, '%Y-%m-%d').strftime('%d %B %Y')}."),
        (num(contrib["totalPullRequestContributions"]), "pull requests", "opened or merged this year."),
        (num(contrib["totalIssueContributions"]), "issues", "filed and closed in 2026."),
        (num(contrib["totalRepositoriesWithContributedCommits"]), "repositories", "received at least one commit from me."),
        (num(stars_total), "stars", f"across public repos; {stars_2026} of them on repos created this year."),
    ]
    number_cells_html = "".join(
        f'<div class="numcell reveal"><span class="numcell__num">{v}</span>'
        f'<span class="numcell__label">{esc(label)}</span><span class="numcell__note">{esc(note)}</span></div>'
        for v, label, note in number_cells
    )

    months_html = []
    for m in months:
        bar = round(m["contributions"] / max_month * 100) if max_month else 0
        hl = []
        for h in m["highlights"]:
            tag = {"post": "Wrote", "repo": "Repo", "moment": "Peak"}.get(h["kind"], "Note")
            title = esc(h["title"])
            if h.get("href"):
                title = f'<a href="{esc(h["href"])}" target="_blank" rel="noopener">{title}</a>'
            hl.append(
                f'<li class="hl hl--{h["kind"]}"><span class="hl__kind">{tag}</span>'
                f'<span class="hl__title">{title}</span><span class="hl__meta">{esc(h.get("meta", ""))}</span></li>'
            )
        months_html.append(f"""
        <li class="month reveal" id="m-{m['num']}">
          <div class="month__side">
            <span class="month__num">{m['num']}</span>
            <h3 class="month__name">{m['name']}</h3>
            <span class="month__contrib">{num(m['contributions'])} contributions</span>
            <span class="month__bar" aria-hidden="true"><i style="--w:{bar}%"></i></span>
          </div>
          <div class="month__body">
            <h4 class="month__title">{esc(m['title'])}</h4>
            <p class="month__note">{esc(m['note'])}</p>
            {f'<ul class="hls">{"".join(hl)}</ul>' if hl else ''}
          </div>
        </li>""")
    months_section_html = "".join(months_html)

    def spark(months_map: dict) -> str:
        peak = max(months_map.values(), default=0) or 1
        bars = []
        for i in range(1, 13):
            v = months_map.get(f"{YEAR}-{i:02d}", 0)
            h = round(v / peak * 100)
            bars.append(
                f'<span class="spark__bar" style="--h:{h}%" data-v="{v}" title="{MONTH_SHORT[i - 1]}: {v} commits"></span>'
            )
        labels = "".join(f"<span>{s}</span>" for s in MONTH_SHORT)
        return (
            f'<div class="spark" role="img" aria-label="Commits per month in 2026">'
            f'<div class="spark__bars">{"".join(bars)}</div><div class="spark__labels">{labels}</div></div>'
        )

    span_label = lambda a, b: (
        f"{datetime.strptime(a, '%Y-%m-%d').strftime('%d %b')} – {datetime.strptime(b, '%Y-%m-%d').strftime('%d %b %Y')}"
        if a and b else ""
    )

    project_cards = []
    for p in projects:
        chips = "".join(f"<li>{esc(s)}</li>" for s in p["stack"])
        project_cards.append(f"""
        <article class="project reveal">
          <header class="project__head">
            <span class="project__idx">{p['index']:02d}</span>
            <span class="project__kicker">{esc(p['kicker'])}</span>
          </header>
          <h3 class="project__name">{esc(p['display'])}</h3>
          <p class="project__note">{esc(p['note'])}</p>
          <ul class="chips" aria-label="Stack">{chips}</ul>
          {spark(p['months'])}
          <dl class="project__stats">
            <div><dt>commits in 2026</dt><dd>{p['commits']}</dd></div>
            <div><dt>stars</dt><dd>{p['stars']}</dd></div>
            <div><dt>language</dt><dd>{esc(p['language'])}</dd></div>
            <div><dt>active</dt><dd>{esc(span_label(p['first'], p['last']))}</dd></div>
          </dl>
          <a class="textlink" href="{esc(p['url'])}" target="_blank" rel="noopener">github.com/naheel0/{esc(p['name'])} <span aria-hidden="true">↗</span></a>
        </article>""")
    projects_html = "".join(project_cards)

    smaller_items = []
    for s in smaller:
        smaller_items.append(f"""
          <li class="smallrepo reveal">
            <div class="smallrepo__top"><a href="{esc(s['url'])}" target="_blank" rel="noopener">{esc(s['name'])} <span aria-hidden="true">↗</span></a><span class="smallrepo__lang">{esc(s['language'] or '—')}</span></div>
            <p class="smallrepo__desc">{esc(s['description'])}</p>
            <span class="smallrepo__meta">{s['commits']} commit{'s' if s['commits'] != 1 else ''} in 2026 · {esc(span_label(s['first'], s['last']))}</span>
          </li>""")
    smaller_html = "".join(smaller_items)

    post_month_views = Counter()
    post_month_count = Counter()
    for p in posts:
        post_month_views[p["date"][:7]] += p["views"]
        post_month_count[p["date"][:7]] += 1
    max_post_views = max(post_month_views.values(), default=1)
    view_bars = []
    for i in range(1, 13):
        key = f"{YEAR}-{i:02d}"
        v = post_month_views.get(key, 0)
        c = post_month_count.get(key, 0)
        h = round(v / max_post_views * 100) if v else 0
        view_bars.append(f"""
          <div class="viewbar{' viewbar--empty' if not c else ''}">
            <span class="viewbar__value">{num(v) if c else '·'}</span>
            <span class="viewbar__track"><i style="--h:{h}%"></i></span>
            <span class="viewbar__month">{MONTH_SHORT[i - 1]}</span>
            <span class="viewbar__count">{f"{c} post{'s' if c != 1 else ''}" if c else '—'}</span>
          </div>""")
    view_chart_html = "".join(view_bars)

    post_rows = []
    for p in reversed(posts):
        dt = datetime.strptime(p["date"], "%Y-%m-%d")
        tags = " ".join(p["tags"])
        tag_html = "".join(f'<span class="tag">{esc(t)}</span>' for t in p["tags"])
        post_rows.append(f"""
          <li class="post reveal" data-tags="{esc(tags)}">
            <time class="post__date" datetime="{p['date']}"><span class="post__day">{dt.day:02d}</span><span class="post__mon">{MONTH_SHORT[dt.month - 1]} {dt.year}</span></time>
            <div class="post__main">
              <a class="post__title" href="{esc(p['url'])}" target="_blank" rel="noopener">{esc(p['title'])}</a>
              <div class="post__tags">{tag_html}</div>
            </div>
            <dl class="post__nums">
              <div><dt>views</dt><dd>{p['views']}</dd></div>
              <div><dt>reactions</dt><dd>{p['reactions']}</dd></div>
              <div><dt>comments</dt><dd>{p['comments']}</dd></div>
            </dl>
          </li>""")
    posts_html = "".join(post_rows)

    filter_tags = ["all"] + [t for t, _ in tag_counts.most_common(8)]
    filters_html = "".join(
        f'<button class="filter{" is-active" if t == "all" else ""}" type="button" data-filter="{esc(t)}" aria-pressed="{"true" if t == "all" else "false"}">{esc(t) if t == "all" else "#" + esc(t)}</button>'
        for t in filter_tags
    )

    skills_html = "".join(
        f'<li class="skill reveal"><span class="skill__num">{i:02d}</span><h4 class="skill__name">/{esc(s["slug"])}</h4><p>{esc(s["line"])}</p></li>'
        for i, s in enumerate(content["skills"], start=1)
    )

    lessons_html = "".join(
        f'<li class="lesson reveal"><h3>{esc(l["head"])}</h3><p>{esc(l["body"])}</p></li>'
        for l in content["next"]["lessons"]
    )
    goals_html = "".join(f'<li class="reveal"><span>{i:02d}</span><p>{esc(g)}</p></li>' for i, g in enumerate(content["next"]["goals"], start=1))

    sources_html = "".join(f"<li>{esc(s)}</li>" for s in content["colophon"]["sources"])
    who = content["who"]

    pulled_at = load("meta.json").get("fetched_at", "")
    pulled = (datetime.fromisoformat(pulled_at).astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
              if pulled_at else "unknown")

    page_title = f"{who['title']} — {who['name']} (@{who['handle']})"
    description = who["tagline"] + f" {num(contrib['totalContributions'])} contributions, {num(contrib['totalCommitContributions'])} commits, {len(posts)} DEV posts and {dev_skills['stars']} stars in 2026."

    model = {
        "meta": {"generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "fetched_at": pulled_at, "snapshot": SNAPSHOT, "year": YEAR},
        "stats": {
            "contributions": contrib["totalContributions"], "commits": contrib["totalCommitContributions"],
            "pull_requests": contrib["totalPullRequestContributions"], "issues": contrib["totalIssueContributions"],
            "repositories": contrib["totalRepositoriesWithContributedCommits"], "active_days": active_days,
            "best_day": {"date": best_day, "count": best_count}, "followers": devto["followers"],
            "stars_total": stars_total, "stars_2026": stars_2026,
            "posts": len(posts), "views": total_views, "reactions": total_reactions, "post_comments": total_post_comments,
            "comments_written": len(comments), "comment_words": comment_words,
            "comment_avg_words": round(comment_words / len(comments), 1) if comments else 0,
            "comment_avg_score": round(sum(comment_scores) / len(comment_scores), 1) if comment_scores else None,
            "comment_threads": comment_threads, "skills": len(content["skills"]),
        },
        "heatmap": days,
        "monthly": [{"month": m["key"], "contributions": m["contributions"], "posts": m["posts"]} for m in months],
        "months": months,
        "projects": projects,
        "smaller_repos": smaller,
        "posts": posts,
        "comments": comments,
        "top_tags": tag_counts.most_common(),
        "skills": content["skills"],
        "next": content["next"],
    }

    html_out = HTML_TEMPLATE.format(
        title=esc(page_title),
        description=esc(description),
        who_name=esc(who["name"]),
        handle=esc(who["handle"]),
        year=YEAR,
        title_main=esc(who["title"]),
        tagline=esc(who["tagline"]),
        intro=esc(who["intro"]),
        hero_stats=hero_stats_html,
        heat_padding=heat_padding,
        heat_cells="".join(heat_cells),
        heat_padding_end=heat_padding_end,
        heat_month_labels=heat_month_labels,
        heatmap_aria=f"Contribution heatmap: {num(contrib['totalContributions'])} contributions across {active_days} active days; busiest day {best_day} with {best_count}.",
        number_cells=number_cells_html,
        months=months_section_html,
        projects=projects_html,
        smaller=smaller_html,
        view_chart=view_chart_html,
        views_total=num(total_views),
        reactions_total=num(total_reactions),
        posts_total=num(len(posts)),
        post_comments_total=num(total_post_comments),
        comments_written=num(len(comments)),
        comment_words=num(comment_words),
        comment_threads=num(comment_threads),
        comment_avg=f"{round(comment_words / len(comments)) if comments else 0}",
        followers=num(devto["followers"] or 0),
        filters=filters_html,
        posts=posts_html,
        top_post_title=esc(top_post["title"]),
        top_post_url=esc(top_post["url"]),
        top_post_views=top_post["views"],
        first_post_title=esc(first_post["title"]),
        first_post_url=esc(first_post["url"]),
        first_post_date=datetime.strptime(first_post["date"], "%Y-%m-%d").strftime("%d %B %Y"),
        skills=skills_html,
        skill_count=len(content["skills"]),
        dev_skills_stars=dev_skills["stars"],
        dev_skills_forks=dev_skills["forks"],
        dev_skills_commits=repo_year_commits("dev-skills"),
        dev_skills_days=dev_skills_days,
        dev_skills_url=esc(dev_skills["html_url"]),
        dev_skills_site=esc(dev_skills["homepage"]),
        lessons=lessons_html,
        goals=goals_html,
        sources=sources_html,
        built_with=esc(content["colophon"]["built_with"]),
        credit=esc(content["colophon"]["credit"]),
        github=esc(who["links"]["github"]),
        devto=esc(who["links"]["devto"]),
        site=esc(who["links"]["site"]),
        snapshot=SNAPSHOT,
        pulled=esc(pulled),
        generated=datetime.now(timezone.utc).strftime("%d %b %Y"),
        next_title=esc(content["next"]["title"]),
    )

    SITE.mkdir(exist_ok=True)
    (SITE / "index.html").write_text(html_out, encoding="utf-8")
    (SITE / "data.json").write_text(json.dumps(model, ensure_ascii=False, indent=1), encoding="utf-8")

    # ------------------------------------------------------------ self-check
    assert len(days) == 365, f"expected 365 days, got {len(days)}"
    assert sum(day_counts.values()) == contrib["totalContributions"]
    assert sum(month_contrib.values()) == contrib["totalContributions"]
    assert len(months) == 12 and all(m["note"] for m in months)
    assert [m["key"][-2:] for m in months] == content["months_order"]
    assert sum(m["posts"] for m in months) == len(posts) == 13
    assert all(p["url"].startswith("https://dev.to/") for p in posts)
    assert all(p["url"].startswith("https://github.com/") for p in projects + smaller)
    assert all(s["commits"] > 0 for s in projects), [s["name"] for s in projects if not s["commits"]]
    assert "None" not in html_out and not re.search(r"\{(title|description|who_name|months|posts|projects|skills|goals)\}", html_out)
    print(f"built site/index.html ({len(html_out):,} bytes): {num(contrib['totalContributions'])} contributions, "
          f"{len(posts)} posts, {len(projects)} featured projects, {len(comments)} comments")


HTML_TEMPLATE = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{title}</title>
  <meta name="description" content="{description}">
  <meta name="author" content="{who_name}">
  <meta name="theme-color" content="#f2eee4">
  <meta property="og:type" content="website">
  <meta property="og:title" content="{title}">
  <meta property="og:description" content="{description}">
  <meta property="og:image" content="https://archive.naheel.me/og.png">
  <meta name="twitter:card" content="summary_large_image">
  <link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Crect width='64' height='64' rx='12' fill='%2317150f'/%3E%3Ctext x='32' y='44' font-family='Georgia,serif' font-size='34' text-anchor='middle' fill='%23f2eee4'%3E26%3C/text%3E%3C/svg%3E">
  <link rel="preload" href="fonts/instrument-serif-latin.woff2" as="font" type="font/woff2" crossorigin>
  <link rel="preload" href="fonts/google-sans-flex-latin.woff2" as="font" type="font/woff2" crossorigin>
  <link rel="stylesheet" href="styles.css">
  <script>document.documentElement.classList.add('js');</script>
</head>
<body>
  <a class="skip" href="#main">Skip to content</a>
  <div class="grain" aria-hidden="true"></div>

  <header class="topbar">
    <a class="brand" href="#top" aria-label="Back to top">NM<span>/</span>26</a>
    <nav class="topnav" aria-label="Sections">
      <a href="#numbers">Numbers</a>
      <a href="#months">Months</a>
      <a href="#projects">Projects</a>
      <a href="#writing">Writing</a>
      <a href="#skills">Skills</a>
      <a href="#next">Next</a>
    </nav>
    <span class="topbar__snap">Snapshot · {snapshot}</span>
  </header>

  <main id="main">
    <section class="hero" id="top">
      <div class="hero__top">
        <span>{who_name}</span>
        <span>@{handle}</span>
        <span>DEV.to · GitHub · {year}</span>
      </div>
      <div class="hero__stage">
        <h1 class="hero__title">
          <span class="hero__line">The {year}</span>
          <span class="hero__line hero__line--em"><em>Archive</em></span>
        </h1>
        <span class="stamp" aria-hidden="true"><span>KEPT</span><span>{year}</span></span>
      </div>
      <p class="hero__lede">{tagline}</p>
      <p class="hero__intro">{intro}</p>
      <div class="hero__stats">{hero_stats}</div>
      <div class="hero__foot">
        <a class="scrollcue" href="#numbers"><span class="scrollcue__line" aria-hidden="true"></span>Read the year</a>
        <span class="hero__compiled">Compiled {generated} · no numbers typed from memory</span>
      </div>
    </section>

    <section class="section" id="numbers">
      <header class="sechead reveal">
        <span class="sechead__num">01</span>
        <h2 class="sechead__title">The year, <em>in numbers</em></h2>
        <p class="sechead__lede">Every square is one day. The dark ones are the days I committed something; the empty ones are the two days I did not.</p>
      </header>
      <figure class="heatmap reveal" role="img" aria-label="{heatmap_aria}">
        <div class="hm">
          <div class="hm__weekdays" aria-hidden="true"><span>Mon</span><span>Wed</span><span>Fri</span></div>
          <div class="hm__main">
            <div class="hm__months" aria-hidden="true">{heat_month_labels}</div>
            <div class="hm__grid" aria-hidden="true">{heat_padding}{heat_cells}{heat_padding_end}</div>
          </div>
        </div>
        <figcaption class="hm__legend" aria-hidden="true">
          <span>Less</span><i class="hm__cell hm__cell--0"></i><i class="hm__cell hm__cell--1"></i><i class="hm__cell hm__cell--2"></i><i class="hm__cell hm__cell--3"></i><i class="hm__cell hm__cell--4"></i><span>More</span>
        </figcaption>
        <p class="hm__hint">Swipe sideways for all twelve months <span aria-hidden="true">→</span></p>
      </figure>
      <div class="numgrid">{number_cells}</div>
    </section>

    <section class="section section--months" id="months">
      <header class="sechead reveal">
        <span class="sechead__num">02</span>
        <h2 class="sechead__title">Twelve months, <em>in order</em></h2>
        <p class="sechead__lede">Not every month was loud. The bar next to each month is its share of the 3,663 contributions, and the notes below it are what the commits were actually for.</p>
      </header>
      <ol class="months">{months}</ol>
    </section>

    <section class="section" id="projects">
      <header class="sechead reveal">
        <span class="sechead__num">03</span>
        <h2 class="sechead__title">Things I <em>shipped</em></h2>
        <p class="sechead__lede">Five projects carried 2026. The sparklines are real commit counts from each repository, one bar per month, January to December.</p>
      </header>
      <div class="projects">{projects}</div>
      <div class="smaller">
        <h3 class="smaller__head reveal">The rest of the year, in repositories</h3>
        <ul class="smaller__grid">{smaller}</ul>
      </div>
    </section>

    <section class="section section--writing" id="writing">
      <header class="sechead reveal">
        <span class="sechead__num">04</span>
        <h2 class="sechead__title">The <em>writing</em> desk</h2>
        <p class="sechead__lede">Thirteen posts and forty-two comments, all measured by dev-skills. I wrote my first DEV post in October; almost everything here happened in the last ten weeks of the year.</p>
      </header>

      <div class="writestats reveal">
        <div><strong>{posts_total}</strong><span>posts published</span></div>
        <div><strong>{views_total}</strong><span>views</span></div>
        <div><strong>{reactions_total}</strong><span>reactions</span></div>
        <div><strong>{post_comments_total}</strong><span>comments received</span></div>
        <div><strong>{followers}</strong><span>followers by 31 Dec</span></div>
      </div>

      <figure class="viewschart reveal">
        <figcaption><span>Views by month published</span><small>Posts from the same month share the month's bar. Fetched 31 Dec 2026.</small></figcaption>
        <div class="viewschart__bars">{view_chart}</div>
      </figure>

      <div class="postsfilter reveal" role="group" aria-label="Filter posts by tag">
        <span class="postsfilter__label">Filter</span>{filters}
      </div>
      <ol class="posts" id="postlist">{posts}</ol>
      <p class="postsempty" id="postsempty" hidden>No posts with that tag.</p>

      <div class="writingnotes">
        <article class="wnote wnoreveal reveal">
          <span class="wnote__label">Most read</span>
          <a href="{top_post_url}" target="_blank" rel="noopener"><h3>{top_post_title}</h3></a>
          <p>{top_post_views} views. Written three days after the project's first commit; the comment thread turned into a design review that kept shipping for a week.</p>
        </article>
        <article class="wnote reveal">
          <span class="wnote__label">Where it started</span>
          <a href="{first_post_url}" target="_blank" rel="noopener"><h3>{first_post_title}</h3></a>
          <p>{first_post_date}. My first DEV post, published the same day the job-mail-tracker got its last commits. Everything after it was a reaction to how little I knew about posting.</p>
        </article>
        <article class="wnote wnote--comments reveal">
          <span class="wnote__label">On other people's posts</span>
          <h3>{comments_written} comments, {comment_words} words</h3>
          <p>Across {comment_threads} different posts, averaging {comment_avg} words each. Every comment in the log passed the human check before it went out.</p>
        </article>
      </div>
    </section>

    <section class="section section--dark" id="skills">
      <div class="dark__inner">
        <header class="sechead sechead--dark reveal">
          <span class="sechead__num">05</span>
          <h2 class="sechead__title">Nine skills, <em>one loop</em></h2>
          <p class="sechead__lede">dev-skills is the project that made this archive possible. Its data store supplied every DEV number on this page: posts, views, comments, follower count.</p>
        </header>
        <div class="skillstats reveal">
          <div><strong>{dev_skills_stars}</strong><span>stars</span></div>
          <div><strong>{dev_skills_commits}</strong><span>commits since 18 Nov</span></div>
          <div><strong>{dev_skills_days}</strong><span>days from first commit to this snapshot</span></div>
          <div><strong>{skill_count}</strong><span>agent skills</span></div>
        </div>
        <ol class="skills">{skills}</ol>
        <div class="dark__foot reveal">
          <p class="loop" aria-label="The dev-skills loop">log.md <span>→</span> fetch <span>→</span> audit <span>→</span> learn <span>→</span> next draft</p>
          <div class="btnrow">
            <a class="btn btn--solid" href="{dev_skills_url}" target="_blank" rel="noopener">Read the source <span aria-hidden="true">↗</span></a>
            <a class="btn" href="{dev_skills_site}" target="_blank" rel="noopener">dev-skills.naheel.me <span aria-hidden="true">↗</span></a>
          </div>
        </div>
      </div>
    </section>

    <section class="section" id="next">
      <header class="sechead reveal">
        <span class="sechead__num">06</span>
        <h2 class="sechead__title">{next_title}</h2>
      </header>
      <div class="nextgrid">
        <ol class="lessons">{lessons}</ol>
        <div class="goals reveal">
          <h3 class="goals__head">Four things for 2027</h3>
          <ol class="goals__list">{goals}</ol>
          <p class="goals__foot">The 2026 archive is closed. The next one starts with whatever I commit tomorrow.</p>
        </div>
      </div>
    </section>
  </main>

  <footer class="footer">
    <div class="footer__inner">
      <div class="footer__col">
        <span class="footer__label">Colophon</span>
        <p>{built_with}</p>
        <p>{credit}</p>
      </div>
      <div class="footer__col">
        <span class="footer__label">Sources</span>
        <ul>{sources}</ul>
        <p class="footer__pulled">Data pulled {pulled}</p>
      </div>
      <div class="footer__col footer__col--links">
        <span class="footer__label">Elsewhere</span>
        <a href="{github}" target="_blank" rel="noopener">GitHub <span aria-hidden="true">↗</span></a>
        <a href="{devto}" target="_blank" rel="noopener">DEV.to <span aria-hidden="true">↗</span></a>
        <a href="{site}" target="_blank" rel="noopener">naheel.me <span aria-hidden="true">↗</span></a>
        <a href="data.json" target="_blank" rel="noopener">Raw data (JSON) <span aria-hidden="true">↗</span></a>
      </div>
    </div>
    <div class="footer__base">
      <span>© {year} {who_name} · @{handle}</span>
      <span>Built for the DEV New Year Challenge: Build Your 2026 Archive</span>
      <a href="#top">Back to top <span aria-hidden="true">↑</span></a>
    </div>
  </footer>

  <div class="hm-tip" id="hmtip" role="status" aria-live="polite" hidden></div>
  <script src="app.js" defer></script>
</body>
</html>
"""


if __name__ == "__main__":
    main()
