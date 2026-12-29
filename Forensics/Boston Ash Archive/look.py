#!/usr/bin/env python3
"""Dump schema, row counts and sample rows. Run: python -E -P look.py"""
import sqlite3, sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
db = Path(__file__).resolve().parent / "work" / "Boston_Ash_Archive.sqlite"
con = sqlite3.connect(db.as_uri() + "?mode=ro", uri=True)
for typ, name, sql in con.execute("select type, name, sql from sqlite_master order by type, name").fetchall():
    print(f"\n== {typ} {name}\n{sql}")
    if typ in ("table", "view"):
        try:
            print("rows:", con.execute(f'select count(*) from "{name}"').fetchone()[0])
            for r in con.execute(f'select * from "{name}" limit 4'):
                print("  ", str(r)[:600])
        except sqlite3.Error as e:
            print("  error", e)
for p in ("page_size", "page_count", "freelist_count", "user_version", "application_id", "journal_mode"):
    print(p, con.execute(f"pragma {p}").fetchone()[0])
