"""Lesson 3: YOUR MCP server, "research-repo".

MCP (Model Context Protocol) is a standard plug between AI agents and
tools or data. This server exposes Kaapi Kart's feedback database as
tools. Any MCP-compatible agent (Claude, an IDE, another company's agent)
can plug in and use them.

Design note: the tool name, its description (the text in triple quotes)
and its parameter names are the ONLY things the agent sees. Treat them
like UX copy: clear, specific, with no jargon.
"""
import json
import sqlite3
from pathlib import Path

from fastmcp import FastMCP

from insight_engine.privacy import redact

DB = Path(__file__).resolve().parent.parent / "data" / "kaapi.db"
mcp = FastMCP("research-repo")


def _db():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    con.execute("""CREATE TABLE IF NOT EXISTS insights (
        id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT, summary TEXT,
        evidence_ids TEXT, severity TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP)""")
    return con


@mcp.tool
def search_feedback(keyword: str = "", source: str = "", max_rating: int = 5, limit: int = 25) -> list[dict]:
    """Search Kaapi Kart customer feedback by an exact word or phrase.

    IMPORTANT: this is a literal text match, not a meaning-based search. Customers describe
    the same problem in many different words ("late", "delay", "where is my order",
    "damp", "monsoon"), so run several searches with synonyms and related words.
    If you need everything, leave keyword empty (there are only about 100 items).

    keyword: word or phrase to look for in the text (leave empty to get everything).
    source: optional filter, one of app_review, support_ticket, nps, instagram.
    max_rating: only return feedback rated at or below this (1-5). Use 3 to focus on complaints.
    limit: maximum number of results (up to 200).
    Returns id, source, date, city, rating and text for each match.
    """
    sql = "SELECT id, source, date, city, rating, text FROM feedback WHERE text LIKE ? AND rating <= ?"
    args = [f"%{keyword}%", max_rating]
    if source:
        sql += " AND source = ?"
        args.append(source)
    sql += " ORDER BY id LIMIT ?"
    args.append(min(limit, 200))
    with _db() as con:
        rows = [dict(r) for r in con.execute(sql, args).fetchall()]
    # Lesson 7 guardrail: personal details never leave the database
    return [{**r, "text": redact(r["text"])} for r in rows]


@mcp.tool
def get_feedback(ids: list[int]) -> list[dict]:
    """Fetch specific feedback items by their ids, e.g. to check a quote word for word."""
    marks = ",".join("?" * len(ids))
    with _db() as con:
        rows = con.execute(f"SELECT id, source, date, city, rating, text FROM feedback WHERE id IN ({marks})", ids)
        return [{**dict(r), "text": redact(r["text"])} for r in rows.fetchall()]


@mcp.tool
def feedback_stats() -> dict:
    """Overview of the dataset: total items, and counts by source, city and star rating.
    Call this first to understand the data before searching."""
    with _db() as con:
        def count(col):
            return {r[0]: r[1] for r in con.execute(f"SELECT {col}, COUNT(*) FROM feedback GROUP BY {col}")}
        total = con.execute("SELECT COUNT(*) FROM feedback").fetchone()[0]
        return {"total": total, "by_source": count("source"), "by_city": count("city"), "by_rating": count("rating")}


@mcp.tool
def save_insight(title: str, summary: str, evidence_ids: list[int], severity: str) -> dict:
    """Save a research insight (a theme) to the shared research repository.

    title: the customer problem in plain words, e.g. "I can't find how to pause".
    summary: 1-3 sentences on what is happening and why it matters.
    evidence_ids: ids of the feedback items that support it (at least 3).
    severity: high, medium or low.
    """
    if len(evidence_ids) < 3:
        return {"saved": False, "reason": "An insight needs at least 3 pieces of evidence."}
    with _db() as con:
        cur = con.execute("INSERT INTO insights (title, summary, evidence_ids, severity) VALUES (?, ?, ?, ?)",
                          (title, summary, json.dumps(evidence_ids), severity))
        return {"saved": True, "insight_id": cur.lastrowid}


@mcp.tool
def update_insight(insight_id: int, title: str, summary: str, evidence_ids: list[int], severity: str) -> dict:
    """Revise an insight you saved earlier (for example after critic feedback).
    Use this instead of save_insight when fixing a theme, so there are no duplicates."""
    if len(evidence_ids) < 3:
        return {"updated": False, "reason": "An insight needs at least 3 pieces of evidence."}
    with _db() as con:
        cur = con.execute("UPDATE insights SET title=?, summary=?, evidence_ids=?, severity=? WHERE id=?",
                          (title, summary, json.dumps(evidence_ids), severity, insight_id))
        return {"updated": cur.rowcount == 1, "insight_id": insight_id}


@mcp.tool
def list_insights() -> list[dict]:
    """List all insights saved so far, newest first."""
    with _db() as con:
        rows = con.execute("SELECT * FROM insights ORDER BY id DESC").fetchall()
        return [{**dict(r), "evidence_ids": json.loads(r["evidence_ids"])} for r in rows]


if __name__ == "__main__":
    mcp.run()  # talks to the agent over stdin/stdout ("stdio")
