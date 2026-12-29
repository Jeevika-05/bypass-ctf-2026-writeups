#!/usr/bin/env python3
"""Schema, counts and samples of any SQLite file (read-only): python -E -P dump.py work/x.sqlite"""
import sqlite3, sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
db = Path(sys.argv[1]).resolve()
con = sqlite3.connect(db.as_uri() + "?mode=ro&immutable=1", uri=True)
width = int(sys.argv[2]) if len(sys.argv) > 2 else 400
for typ, name, sql in con.execute("select type, name, sql from sqlite_master order by type, name").fetchall():
    print(f"\n== {typ} {name}\n{sql}")
    if typ in ("table", "view"):
        try:
            print("rows:", con.execute(f'select count(*) from "{name}"').fetchone()[0])
            cur = con.execute(f'select * from "{name}" limit 4')
            for r in cur:
                print("  ", str(r)[:width])
        except sqlite3.Error as e:
            print("  error", e)
for p in ("page_count", "freelist_count"):
    print(p, con.execute(f"pragma {p}").fetchone()[0])
