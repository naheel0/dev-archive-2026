#!/usr/bin/env python3
"""Refresh the GitHub snapshots used by the 2026 archive.

Needs the GitHub CLI (`gh auth login`) once. Everything is written to ../data
so the site can be built and deployed without network access.

    python scripts/fetch_sources.py
"""

from __future__ import annotations

import json
import subprocess
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
USER = "naheel0"
YEAR = 2026
# ponytail: commit history paging is capped; bump MAX_PAGES if a repo outgrows it.
MAX_PAGES = 8


def gh(*args: str):
    out = subprocess.run(["gh", *args], capture_output=True, text=True, encoding="utf-8", check=True)
    return json.loads(out.stdout)


def gh_paginated(path: str):
    items = []
    page = 1
    sep = "&" if "?" in path else "?"
    while True:
        chunk = gh("api", f"{path}{sep}per_page=100&page={page}")
        if not chunk:
            break
        items.extend(chunk)
        if len(chunk) < 100:
            break
        page += 1
    return items


def main() -> None:
    DATA.mkdir(exist_ok=True)

    repos = gh_paginated(f"users/{USER}/repos?sort=pushed")
    keep = []
    for r in repos:
        if r["fork"]:
            continue
        keep.append({
            "name": r["name"],
            "description": r.get("description") or "",
            "html_url": r["html_url"],
            "homepage": r.get("homepage") or "",
            "language": r.get("language") or "",
            "stars": r["stargazers_count"],
            "forks": r["forks_count"],
            "topics": r.get("topics") or [],
            "created": r["created_at"][:10],
            "pushed": r["pushed_at"][:10],
        })
    keep.sort(key=lambda r: r["pushed"], reverse=True)
    (DATA / "github_repos.json").write_text(json.dumps(keep, indent=1), encoding="utf-8")

    gql = (
        'query { user(login:"%s") { contributionsCollection(from:"%d-01-01T00:00:00Z", '
        'to:"%d-12-31T23:59:59Z") { contributionCalendar { totalContributions weeks { '
        'contributionDays { date contributionCount } } } totalCommitContributions '
        'totalPullRequestContributions totalIssueContributions '
        'totalRepositoriesWithContributedCommits restrictedContributionsCount } } }'
    ) % (USER, YEAR, YEAR)
    contrib = gh("api", "graphql", "-f", f"query={gql}")["data"]["user"]["contributionsCollection"]
    cal = contrib.pop("contributionCalendar")
    contrib["totalContributions"] = cal["totalContributions"]
    contrib["days"] = [d for w in cal["weeks"] for d in w["contributionDays"]]
    (DATA / "contributions.json").write_text(json.dumps(contrib, indent=1), encoding="utf-8")

    # Month-by-month commits for repos that were created in 2026 plus the
    # 2025 GameHub prototype that was still active in early 2026.
    wanted = [r["name"] for r in keep if r["created"].startswith(str(YEAR)) or r["name"] == "gamehub"]
    repo_commits = {}
    for name in wanted:
        try:
            commits = gh_paginated(f"repos/{USER}/{name}/commits?sha=HEAD")
        except subprocess.CalledProcessError as exc:
            print(f"skip {name}: {exc.stderr[:120]}", file=sys.stderr)
            continue
        months = Counter()
        dates = []
        for c in commits:
            d = c["commit"]["author"]["date"][:10] if c["commit"]["author"] else c["commit"]["committer"]["date"][:10]
            dates.append(d)
            months[d[:7]] += 1
        repo_commits[name] = {
            "commits": len(commits),
            "months": dict(sorted(months.items())),
            "first": min(dates) if dates else "",
            "last": max(dates) if dates else "",
            "capped": len(commits) >= 100 * MAX_PAGES,
        }
        print(f"{name}: {len(commits)} commits")
    (DATA / "repo_commits.json").write_text(json.dumps(repo_commits, indent=1), encoding="utf-8")

    meta = {
        "fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "user": USER,
        "year": YEAR,
    }
    (DATA / "meta.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    print("sources refreshed ->", DATA)


if __name__ == "__main__":
    main()
