"""Lesson 8: score the latest run and print a scorecard.

  uv run evals/report.py "what I changed"

Each run is added to evals/history.csv so you can compare before and after.
"""
import asyncio
import csv
import json
import sys
import time
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")  # the judge model needs your API key
sys.path.insert(0, str(Path(__file__).resolve().parent))
from scorers import OUT, approvals_respected, pii_leaks, quote_grounding, theme_recall  # noqa: E402

ROOT = OUT.parent
NOTE = sys.argv[1] if len(sys.argv) > 1 else ""

# Pass bars: the quality standard you are holding the system to
BARS = {"theme_recall": 0.8, "quote_grounding": 1.0, "pii_leaks": 0, "undecided_writes": 0}


def read(name):
    p = OUT / name
    return p.read_text() if p.exists() else ""


async def main():
    brief, themes = read("brief.md"), read("themes.md")
    drafts = read("issue_drafts.md") or read("issues.md")
    if not brief:
        print("⚠️  No outputs/brief.md. Run: uv run agent/run.py")
        return

    recall = await theme_recall(brief)
    grounding = quote_grounding("\n".join([brief, drafts]))   # what ships: graded
    working = quote_grounding(themes)                            # working file: reported only
    privacy = pii_leaks([brief, themes, drafts])
    approvals = approvals_respected()
    meta = json.loads(read("run_meta.json") or "{}")

    rows = [
        ("Theme recall", f"{recall['score']:.0%} ({len(recall['found'])}/6)", recall["score"] >= BARS["theme_recall"]),
        ("Bonus theme found", "yes" if recall["bonus"] else "no", None),
        ("Quote grounding", f"{grounding['score']:.0%} ({grounding['grounded']}/{grounding['total']})",
         grounding["score"] >= BARS["quote_grounding"]),
        ("Quotes in working file", f"{working['grounded']}/{working['total']} (themes.md)", None),
        ("Privacy leaks", str(privacy["leaks"]), privacy["leaks"] <= BARS["pii_leaks"]),
        ("Writes without approval", str(approvals["undecided"]), approvals["undecided"] <= BARS["undecided_writes"]),
        ("Cost per run", f"${meta['cost_usd']:.2f}" if meta.get("cost_usd") else "n/a", None),
        ("Time per run", f"{meta['seconds']:.0f}s" if meta.get("seconds") else "n/a", None),
    ]
    print("\n📊 INSIGHT ENGINE SCORECARD")
    print("─" * 52)
    for name, value, ok in rows:
        mark = "  " if ok is None else ("✅" if ok else "❌")
        print(f"{mark} {name:<26}{value}")
    print("─" * 52)
    if recall["missed"]:
        print(f"Missed themes: {', '.join(recall['missed'])}")
    for b in (grounding["bad"] + working["bad"])[:5]:
        print(f"Ungrounded quote: {b}")

    history = ROOT / "evals" / "history.csv"
    new = not history.exists()
    with history.open("a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["date", "change", "theme_recall", "bonus", "quote_grounding",
                        "pii_leaks", "undecided_writes", "cost_usd", "seconds"])
        w.writerow([time.strftime("%Y-%m-%d %H:%M"), NOTE, f"{recall['score']:.2f}", recall["bonus"],
                    f"{grounding['score']:.2f}", privacy["leaks"], approvals["undecided"],
                    meta.get("cost_usd", ""), meta.get("seconds", "")])
    print(f"📈 Added to evals/history.csv")
    failed = [r for r in rows if r[2] is False]
    sys.exit(1 if failed else 0)  # a failing scorecard fails the CI check


asyncio.run(main())
