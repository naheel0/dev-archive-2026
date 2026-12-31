#!/usr/bin/env python3
"""Export the DEV.to side of the archive from the local dev-skills data store.

Reads ~/.claude/devto/devto.db and log.md (the files dev-skills keeps) and
writes data/devto.json. No API key, no voice profile, no private notes.

    python scripts/export_devto.py
"""

from __future__ import annotations

import json
import os
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
DEVTO_HOME = Path(os.environ.get("DEVTO_HOME", Path.home() / ".claude" / "devto"))


def parse_markdown_table(section: str):
    rows = []
    for line in section.splitlines():
        if not re.match(r"^\|\s*\d{4}-\d{2}-\d{2}\s*\|", line):
            continue
        rows.append([c.strip() for c in line.strip().strip("|").split("|")])
    return rows


def main() -> None:
    DATA.mkdir(exist_ok=True)
    db_path = DEVTO_HOME / "devto.db"
    log_path = DEVTO_HOME / "log.md"
    if not db_path.exists() or not log_path.exists():
        raise SystemExit(f"dev-skills data not found in {DEVTO_HOME}; run `npx naheel0/dev-skills init` or set DEVTO_HOME")

    con = sqlite3.connect(db_path)
    con.row_factory = sqlite3.Row
    posts = [dict(r) for r in con.execute(
        "select date, title, formula_id, tags, published, views, reactions, comments, "
        "followers_at_publish, engagement_rate, comment_ratio, reach_multiple, human_score, "
        "series, canonical, \"first line\" from posts order by date"
    )]
    last_audit = con.execute("select value from meta where key='last_audit'").fetchone()
    followers_row = con.execute("select followers from followers order by date desc limit 1").fetchone()

    log = log_path.read_text(encoding="utf-8")
    post_section, _, comment_section = log.partition("## comments")
    comments = []
    for cols in parse_markdown_table(comment_section):
        # date | on post | angle | words | human score | result
        if len(cols) < 6:
            continue
        score = None
        m = re.match(r"^(\d+)", cols[4])
        if m:
            score = int(m.group(1))
        comments.append({
            "date": cols[0],
            "post": cols[1],
            "angle": cols[2],
            "words": int(cols[3]) if cols[3].isdigit() else 0,
            "human_score": score,
            "result": cols[5],
        })

    out = {
        "exported_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "followers": followers_row["followers"] if followers_row else None,
        "last_audit": last_audit["value"] if last_audit else None,
        "posts": posts,
        "comments": comments,
    }
    (DATA / "devto.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"exported {len(posts)} posts and {len(comments)} comments -> data/devto.json")


if __name__ == "__main__":
    main()
