#!/usr/bin/env python3
"""Post-build sanity check. Run after scripts/build.py; exits non-zero on failure.

    python scripts/build.py && python scripts/check.py
"""

from __future__ import annotations

import json
import re
import sys
from html.parser import HTMLParser
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "site"


class Collector(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids: set[str] = set()
        self.fragments: list[str] = []
        self.links: list[str] = []
        self.srcs: list[str] = []
        self.tags = 0

    def handle_starttag(self, tag, attrs):
        self.tags += 1
        a = dict(attrs)
        if "id" in a:
            self.ids.add(a["id"])
        if tag == "a" and "href" in a:
            self.links.append(a["href"])
            if a["href"].startswith("#"):
                self.fragments.append(a["href"][1:])
        for key in ("href", "src"):
            v = a.get(key, "")
            if v and not v.startswith(("http", "#", "data:", "mailto:")):
                self.srcs.append(v)


def main() -> None:
    html = (SITE / "index.html").read_text(encoding="utf-8")
    model = json.loads((SITE / "data.json").read_text(encoding="utf-8"))
    c = Collector()
    c.feed(html)

    assert c.tags > 300, "index.html looks truncated"
    assert len(model["months"]) == 12
    assert len(model["heatmap"]) == 365
    assert model["stats"]["posts"] == 13
    assert sum(m["contributions"] for m in model["months"]) == model["stats"]["contributions"] == 3663
    assert model["stats"]["comments_written"] == 42
    assert len(model["skills"]) == 9
    assert len(model["projects"]) == 5

    # every in-page anchor resolves
    missing = sorted({f for f in c.fragments if f and f not in c.ids})
    assert not missing, f"broken in-page anchors: {missing}"

    # every local asset exists
    missing_files = sorted({s for s in c.srcs if not (SITE / s).exists()})
    assert not missing_files, f"missing local assets: {missing_files}"

    # external links are https and no placeholders leaked
    ext = [l for l in c.links if l.startswith("http")]
    assert all(l.startswith("https://") for l in ext), "non-https external link"
    assert not re.search(r"\{(title|description|who_name|months|posts|projects)\}", html), "unformatted template placeholder"
    assert "None" not in html, "literal None leaked into the page"

    # expected key sections and entries
    for frag in ("numbers", "months", "projects", "writing", "skills", "next"):
        assert frag in c.ids, f"missing section #{frag}"
    assert html.count('class="month reveal"') == 12
    assert html.count('class="post reveal"') == 13
    assert html.count('class="skill reveal"') == 9
    assert html.count('class="project reveal"') == 5
    assert html.count('class="hm__cell hm__cell--') >= 365
    assert "dev-skills" in html and "Build Your 2026 Archive" in html

    # every post/project link is a real URL from the data
    for p in model["posts"]:
        assert p["url"] in html, f"post link missing: {p['title']}"
    for p in model["projects"] + model["smaller_repos"]:
        assert p["url"] in html, f"repo link missing: {p['name']}"

    for asset in ("og.png", "styles.css", "app.js", "data.json",
                  "fonts/instrument-serif-latin.woff2", "fonts/instrument-serif-italic-latin.woff2",
                  "fonts/google-sans-flex-latin.woff2", "fonts/google-sans-code-latin.woff2"):
        assert (SITE / asset).exists() and (SITE / asset).stat().st_size > 0, f"missing asset {asset}"

    # nav snapshot label and colophon pull time must tell the same story
    snap_text = re.search(r'SNAPSHOT = "([^"]+)"',
                          (ROOT / "scripts" / "build.py").read_text(encoding="utf-8")).group(1)
    pulled_at = json.loads((ROOT / "data" / "meta.json").read_text(encoding="utf-8")).get("fetched_at")
    assert pulled_at, "data/meta.json has no fetched_at"
    snap_date = datetime.strptime(snap_text, "%d %B %Y").date()
    pulled_date = datetime.fromisoformat(pulled_at).date()
    assert abs((snap_date - pulled_date).days) <= 1, \
        f"snapshot label {snap_text} disagrees with pulled {pulled_at} by more than a day"
    assert pulled_date.strftime("%Y-%m-%d") in html, "pull date missing from the page"

    print(f"check ok: {len(ext)} external links, {len(c.ids)} anchors, {len(model['posts'])} posts, {len(model['heatmap'])} days")


if __name__ == "__main__":
    try:
        main()
    except AssertionError as exc:
        print(f"check failed: {exc}", file=sys.stderr)
        sys.exit(1)
