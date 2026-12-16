"""Lesson 10: Insight Engine web app — a researcher's cockpit.

  uv run streamlit run app/app.py

The agents do the heavy lifting; this is where a human reviews, edits,
approves and publishes. Four tabs:
  Overview      latest scorecard, and a button to run the agent team
  Review        every theme as a card with its evidence; approve, edit or reject
  Publish       approved themes become GitHub issues, one click each, with a preview
  Audit trail   every agent tool call and every human decision
"""
import csv
import json
import os
import sqlite3
import subprocess
import time
import urllib.request
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

from insight_engine.privacy import find_pii, redact

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "data" / "kaapi.db"
TRACE = ROOT / "outputs" / "trace.jsonl"
HISTORY = ROOT / "evals" / "history.csv"
REPO = "JayaraniK/Insight-Engine"
load_dotenv(ROOT / ".env")

SEVERITY = {"high": "🔴 High", "medium": "🟠 Medium", "low": "🟢 Low"}
STATUS = {"pending": "⏳ To review", "approved": "✅ Approved",
          "needs_work": "✏️ Needs work", "rejected": "🚫 Rejected"}

st.set_page_config(page_title="Insight Engine", page_icon="☕", layout="wide")
st.markdown("""
<style>
  .block-container {padding-top: 2rem; max-width: 1200px;}
  .quote {border-left: 3px solid #6B3E26; padding: 4px 12px; margin: 6px 0; color: #333;}
  .muted {color: #6f6f6f; font-size: 0.85rem;}
</style>""", unsafe_allow_html=True)


# ---------- data helpers ----------
def db():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    con.execute("""CREATE TABLE IF NOT EXISTS insights (id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT, summary TEXT, evidence_ids TEXT, severity TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP)""")
    cols = {r["name"] for r in con.execute("PRAGMA table_info(insights)")}
    for col in ["review_status TEXT DEFAULT 'pending'", "review_note TEXT", "reviewed_at TEXT", "github_url TEXT"]:
        if col.split()[0] not in cols:
            con.execute(f"ALTER TABLE insights ADD COLUMN {col}")
    return con


def insights():
    with db() as con:
        rows = [dict(r) for r in con.execute("SELECT * FROM insights ORDER BY id")]
    for r in rows:
        r["evidence"] = json.loads(r["evidence_ids"] or "[]")
        r["review_status"] = r["review_status"] or "pending"
    # Flag older near-duplicates: another theme with mostly the same evidence, saved later
    for r in rows:
        later = [o for o in rows if o["id"] > r["id"] and overlap(r["evidence"], o["evidence"]) >= 0.7]
        r["superseded_by"] = later[-1]["id"] if later else None
    return rows


def overlap(a, b):
    a, b = set(a), set(b)
    return len(a & b) / len(a | b) if a | b else 0


def feedback(ids):
    if not ids:
        return []
    with db() as con:
        marks = ",".join("?" * len(ids))
        rows = con.execute(f"SELECT * FROM feedback WHERE id IN ({marks}) ORDER BY id", ids)
        return [{**dict(r), "text": redact(r["text"])} for r in rows]


def total_feedback():
    with db() as con:
        return con.execute("SELECT COUNT(*) FROM feedback").fetchone()[0]


def save_review(iid, status, title, summary, note):
    with db() as con:
        con.execute("UPDATE insights SET review_status=?, title=?, summary=?, review_note=?, reviewed_at=? "
                    "WHERE id=?", (status, title, summary, note, time.strftime("%Y-%m-%d %H:%M"), iid))
    log({"event": f"ui_review_{status}", "insight_id": iid, "title": title, "note": note})


def log(entry):
    TRACE.parent.mkdir(exist_ok=True)
    with TRACE.open("a") as f:
        f.write(json.dumps({"time": time.strftime("%Y-%m-%d %H:%M:%S"), **entry}) + "\n")


def issue_body(t):
    quotes = "\n".join(f'> "{f["text"]}" (#{f["id"]}, {f["source"]}, {f["rating"]}★)'
                       for f in feedback(t["evidence"][:4]))
    note = f"\n\n**Reviewer note:** {t['review_note']}" if t.get("review_note") else ""
    return (f"## Customer problem\n{t['summary']}\n\n"
            f"**Severity:** {t['severity']} · **Evidence:** {len(t['evidence'])} of {total_feedback()} items "
            f"(ids: {', '.join('#' + str(i) for i in t['evidence'])})\n\n"
            f"## What customers said\n{quotes}{note}\n\n---\n"
            f"*Found by the Insight Engine agent team · reviewed and approved by a human in the Insight Engine app.*")


def create_issue(title, body):
    token = os.environ.get("GITHUB_TOKEN", "")
    req = urllib.request.Request(
        f"https://api.github.com/repos/{REPO}/issues", method="POST",
        data=json.dumps({"title": title, "body": body}).encode(),
        headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read())["html_url"]


# ---------- header ----------
st.title("☕ Insight Engine")
st.caption("Kaapi Kart customer feedback → evidence-backed design opportunities. "
           "Agents find the themes; you decide what ships.")

all_insights = insights()
counts = {s: sum(1 for i in all_insights if i["review_status"] == s) for s in STATUS}
tab_overview, tab_review, tab_publish, tab_audit = st.tabs([
    "📊 Overview", f"🔍 Review ({counts['pending']} to review)",
    f"🚀 Publish ({sum(1 for i in all_insights if i['review_status'] == 'approved' and not i['github_url'])})",
    "🧾 Audit trail"])

# ---------- overview ----------
with tab_overview:
    last = None
    if HISTORY.exists():
        rows = list(csv.DictReader(HISTORY.open()))
        last = rows[-1] if rows else None
    if last:
        st.subheader("Latest scorecard")
        st.caption(f"{last['date']} · {last['change']}")
        c = st.columns(6)
        c[0].metric("Themes found", f"{float(last['theme_recall']):.0%}")
        c[1].metric("Bonus theme", "Yes" if last["bonus"] == "True" else "No")
        c[2].metric("Real quotes", f"{float(last['quote_grounding']):.0%}")
        c[3].metric("Privacy leaks", last["pii_leaks"])
        c[4].metric("Cost per run", f"${float(last['cost_usd']):.2f}" if last["cost_usd"] else "n/a")
        c[5].metric("Time per run", f"{float(last['seconds']):.0f}s" if last["seconds"] else "n/a")
    else:
        st.info("No scorecard yet. Run the agents, then `uv run evals/report.py`.")

    st.subheader("Review progress")
    c = st.columns(4)
    for col, (s, label) in zip(c, STATUS.items()):
        col.metric(label, counts[s])

    st.divider()
    st.subheader("Run a new analysis")
    st.write("Runs the full agent team (Collector → Synthesizer → Critic → Writer). "
             "About 1–2 minutes and roughly US$0.40.")
    st.warning("A new run **replaces the current themes and your reviews**. Publish anything approved first.")
    if st.checkbox("I understand, replace the current themes") and st.button("▶ Run the agent team", type="primary"):
        with st.status("Agents at work…", expanded=True) as status:
            box, lines = st.empty(), []
            proc = subprocess.Popen(["uv", "run", "agent/run.py"], cwd=ROOT, text=True,
                                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                    env={**os.environ, "PYTHONUNBUFFERED": "1"})
            for line in proc.stdout:
                lines.append(line.rstrip())
                box.code("\n".join(lines[-25:]))
            proc.wait()
            status.update(label="Done ✅" if proc.returncode == 0 else "Something went wrong ❌",
                          state="complete" if proc.returncode == 0 else "error")
        st.button("Show the new themes")

# ---------- review ----------
with tab_review:
    if not all_insights:
        st.info("No themes yet. Run the agent team from the Overview tab.")
    show = st.segmented_control("Show", list(STATUS.values()), default=STATUS["pending"],
                                selection_mode="multi")
    keys = [k for k, v in STATUS.items() if v in (show or [])]
    n_total = total_feedback()
    for t in [i for i in all_insights if i["review_status"] in keys]:
        with st.container(border=True):
            top = st.columns([6, 2, 2])
            top[0].markdown(f"#### {t['title']}")
            top[1].markdown(f"**{SEVERITY.get(t['severity'], t['severity'])}**")
            top[2].markdown(f"{STATUS[t['review_status']]}")
            share = len(t["evidence"]) / n_total if n_total else 0
            st.markdown(f"<span class='muted'>Theme #{t['id']} · {len(t['evidence'])} of {n_total} "
                        f"items ({share:.0%})</span>", unsafe_allow_html=True)
            if t["superseded_by"]:
                st.warning(f"Possible older version of theme #{t['superseded_by']} (mostly the same evidence). "
                           "Consider rejecting this one.")
            st.write(t["summary"])
            with st.expander(f"Evidence: {len(t['evidence'])} customer quotes"):
                for f in feedback(t["evidence"]):
                    st.markdown(f"<div class='quote'>“{f['text']}”<br><span class='muted'>#{f['id']} · "
                                f"{f['source']} · {f['city']} · {f['rating']}★ · {f['date']}</span></div>",
                                unsafe_allow_html=True)
            with st.expander("✏️ Review and edit"):
                with st.form(f"review_{t['id']}"):
                    title = st.text_input("Title (as a customer problem)", t["title"])
                    summary = st.text_area("Summary", t["summary"], height=100)
                    note = st.text_input("Reviewer note (goes into the GitHub issue, and to the audit trail)",
                                         t["review_note"] or "")
                    b = st.columns(3)
                    if b[0].form_submit_button("✅ Approve", type="primary"):
                        save_review(t["id"], "approved", title, summary, note); st.rerun()
                    if b[1].form_submit_button("✏️ Needs work"):
                        save_review(t["id"], "needs_work", title, summary, note); st.rerun()
                    if b[2].form_submit_button("🚫 Reject"):
                        save_review(t["id"], "rejected", title, summary, note); st.rerun()

# ---------- publish ----------
with tab_publish:
    ready = [i for i in all_insights if i["review_status"] == "approved"]
    if not ready:
        st.info("Nothing approved yet. Approve themes in the Review tab first.")
    for t in ready:
        with st.container(border=True):
            st.markdown(f"#### {t['title']}")
            if t["github_url"]:
                st.success(f"Published: {t['github_url']}")
                continue
            body = issue_body(t)
            pii = find_pii(f"{t['title']}\n{body}")
            with st.expander("Preview the GitHub issue", expanded=False):
                st.markdown(body)
            c = st.columns([3, 2])
            c[0].markdown(f"**Where:** `{REPO}` (public)  \n"
                          f"**Privacy:** {'🚫 personal data found: fix before publishing' if pii else '✅ no phone numbers or emails'}")
            if not os.environ.get("GITHUB_TOKEN"):
                c[1].error("No GITHUB_TOKEN in .env")
            elif c[1].button("🚀 Create GitHub issue", key=f"pub_{t['id']}", type="primary", disabled=bool(pii)):
                try:
                    url = create_issue(t["title"], body)
                    with db() as con:
                        con.execute("UPDATE insights SET github_url=? WHERE id=?", (url, t["id"]))
                    log({"event": "ui_published", "insight_id": t["id"], "title": t["title"], "url": url})
                    st.rerun()
                except Exception as e:
                    st.error(f"GitHub said no: {e}. Check that your token has Issues: Read and write, and hasn't expired.")

# ---------- audit ----------
with tab_audit:
    if not TRACE.exists():
        st.info("No activity yet.")
    else:
        events = [json.loads(l) for l in TRACE.read_text().splitlines() if l.strip()]
        humans = [e for e in events if e["event"] != "tool_call"]
        c = st.columns(3)
        c[0].metric("Agent tool calls", len(events) - len(humans))
        c[1].metric("Human decisions", len(humans))
        c[2].metric("Blocked for privacy", sum(1 for e in events if e["event"] == "blocked_pii"))
        only_humans = st.toggle("Show human decisions only", value=True)
        rows = humans if only_humans else events
        st.dataframe(
            [{"time": e["time"], "event": e["event"],
              "what": e.get("title") or e.get("tool", ""),
              "detail": e.get("note") or e.get("reason") or e.get("url") or e.get("input", "")}
             for e in reversed(rows)],
            hide_index=True)
