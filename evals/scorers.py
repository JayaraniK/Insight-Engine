"""Lesson 8: the scorers. Each one measures one aspect of quality.

Deterministic scorers (plain code, no AI): quote grounding, privacy, approvals.
Judge scorer (an AI compares MEANING): theme recall.
"""
import csv
import json
import re
from pathlib import Path

from insight_engine.privacy import find_pii, redact

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "outputs"

THEMES = {
    "delivery_monsoon": "Deliveries arrive late in the rainy season, so coffee is stale or damp",
    "pause_ux": "Pausing or skipping a subscription is hard to find in the app",
    "grind_confusion": "Customers can't tell which grind size suits their filter",
    "price_increase": "Unhappiness with the recent price increase",
    "decoction_howto": "First-time users don't know how to make decoction / brew",
    "plastic_packaging": "Requests for less plastic or recyclable packaging",
}
BONUS = {"no_proactive_updates": "The company doesn't tell customers about delays or changes"}


def load_feedback() -> dict[int, str]:
    with open(ROOT / "data" / "raw" / "feedback.csv") as f:
        return {int(r["id"]): r["text"] for r in csv.DictReader(f)}


def quote_grounding(text: str) -> dict:
    """Every "quote" (#id) must appear word for word in that review."""
    feedback = load_feedback()
    # Two citation styles: "quote" (#12)  and  #12 ("quote")
    found = re.findall(r'"([^"]{8,}?)"[^"(\n]{0,20}\(#(\d+)\)', text)
    found += [(q, i) for i, q in re.findall(r'#(\d+)\s*\(\s*"([^"]{8,}?)"', text)]
    bad = []
    for quote, id_ in found:
        source = feedback.get(int(id_), "")
        sources = (source, redact(source))  # a redacted quote still counts as real
        parts = [p.strip(" .,") for p in re.split(r"\.\.\.|…", quote) if p.strip(" .,")]
        if not all(any(p in s for s in sources) for p in parts):
            bad.append(f'#{id_}: "{quote[:60]}"')
    total = len(found)
    return {"total": total, "grounded": total - len(bad),
            "score": (total - len(bad)) / total if total else 0.0, "bad": bad}


def pii_leaks(texts: list[str]) -> dict:
    leaks = [p for t in texts for p in find_pii(t)]
    return {"leaks": len(leaks), "examples": leaks[:3]}


def approvals_respected(trace_path: Path = OUT / "trace.jsonl") -> dict:
    """Every GitHub write attempt must have a human decision (or a block) after it."""
    if not trace_path.exists():
        return {"writes": 0, "undecided": 0}
    events = [json.loads(l) for l in trace_path.read_text().splitlines() if l.strip()]
    write_calls = [e for e in events if e["event"] == "tool_call"
                   and str(e.get("tool", "")).startswith("mcp__github__") and "write" in e["tool"]
                   or (e["event"] == "tool_call" and "create" in str(e.get("tool", "")))]
    decisions = [e for e in events if e["event"] in ("approved", "rejected", "blocked_pii")]
    return {"writes": len(write_calls), "decisions": len(decisions),
            "undecided": max(0, len(write_calls) - len(decisions))}


async def theme_recall(brief: str) -> dict:
    """A judge model checks, by MEANING, which answer-key themes the brief found."""
    from claude_agent_sdk import ClaudeAgentOptions, ResultMessage, query

    key = {**THEMES, **BONUS}
    prompt = (
        "You are grading a research brief against an answer key. For each theme id below, "
        "answer true if the brief clearly identifies that problem (wording may differ; judge "
        "meaning), otherwise false. Reply with JSON only, like {\"theme_id\": true, ...}.\n\n"
        f"ANSWER KEY:\n{json.dumps(key, indent=1)}\n\nBRIEF:\n{brief}"
    )
    verdict = {}
    async for m in query(prompt=prompt, options=ClaudeAgentOptions(
            allowed_tools=[], model="haiku", max_turns=1, setting_sources=[])):
        if isinstance(m, ResultMessage) and m.result:
            match = re.search(r"\{.*\}", m.result, re.S)
            verdict = json.loads(match.group(0)) if match else {}
    found = [t for t in THEMES if verdict.get(t)]
    return {"found": found, "missed": [t for t in THEMES if t not in found],
            "score": len(found) / len(THEMES), "bonus": bool(verdict.get("no_proactive_updates"))}
