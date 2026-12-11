"""Lesson 2: load the feedback CSV into a SQLite database (data/kaapi.db).

SQLite is a whole database stored in one file. Your MCP server (Lesson 3)
will read from it.
"""
import csv
import sqlite3

con = sqlite3.connect("data/kaapi.db")
con.execute("DROP TABLE IF EXISTS feedback")
con.execute("""CREATE TABLE feedback (
    id INTEGER PRIMARY KEY, source TEXT, date TEXT, city TEXT, rating INTEGER, text TEXT)""")
with open("data/raw/feedback.csv") as f:
    rows = [(int(r["id"]), r["source"], r["date"], r["city"], int(r["rating"]), r["text"])
            for r in csv.DictReader(f)]
con.executemany("INSERT INTO feedback VALUES (?, ?, ?, ?, ?, ?)", rows)
con.commit()
print(f"Loaded {len(rows)} rows into data/kaapi.db")
