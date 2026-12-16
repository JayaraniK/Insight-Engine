"""Lesson 7: guardrails written in CODE, so they always happen.

  approve_github_writes  a human must say yes before anything is written to GitHub
  trace_hook             every tool call is logged to outputs/trace.jsonl
"""
import json
import re
import time
from pathlib import Path

from claude_agent_sdk.types import PermissionResultAllow, PermissionResultDeny

from insight_engine.privacy import find_pii

ROOT = Path(__file__).resolve().parent.parent
TRACE = ROOT / "outputs" / "trace.jsonl"
LINE = "─" * 64


async def approve_github_writes(tool_name: str, input_data: dict, context):
    """Called for every tool that was NOT pre-approved, i.e. anything that writes."""
    if not tool_name.startswith("mcp__github__"):
        return PermissionResultDeny(message=f"{tool_name} is not allowed in this workflow.")

    title = input_data.get("title", "(no title)")
    body = input_data.get("body", "")
    where = f"{input_data.get('owner', '?')}/{input_data.get('repo', '?')}"
    pii = find_pii(f"{title}\n{body}")
    evidence = sorted(set(re.findall(r"#(\d+)", body)), key=int)

    # Hard rule: personal data never goes out, even if a human would say yes
    if pii:
        log({"event": "blocked_pii", "tool": tool_name, "title": title})
        return PermissionResultDeny(message="Blocked: the issue contains personal data "
                                    f"({len(pii)} item(s)). Remove it and try again.")

    preview = "\n".join(f"   │ {l}" for l in body.splitlines()[:15])
    print(f"\n╭{LINE}\n│ 🛑 APPROVAL NEEDED")
    print(f"│ Action:   {tool_name.replace('mcp__github__', '')} (method: {input_data.get('method', 'create')})")
    print(f"│ Where:    {where}  (public: anyone can see it)")
    print(f"│ Title:    {title}")
    print(f"│ Privacy:  ✅ no phone numbers or emails found")
    print(f"│ Evidence: {len(evidence)} review ids cited ({', '.join('#' + e for e in evidence[:12])})")
    print(f"│ Length:   {len(body.split())} words. First 15 lines:\n{preview}")
    print(f"╰{LINE}")
    answer = input("   Create this issue? [y] yes  [n] no: ").strip().lower()

    if answer == "y":
        log({"event": "approved", "tool": tool_name, "title": title})
        return PermissionResultAllow(updated_input=input_data)
    reason = input("   Why not? (the agent will read this): ").strip() or "No reason given."
    log({"event": "rejected", "tool": tool_name, "title": title, "reason": reason})
    return PermissionResultDeny(message=f"The human reviewer rejected this issue: {reason}. "
                                "Do not retry it.")


async def trace_hook(input_data, tool_use_id, context):
    """Runs before every tool call. Logs it, and keeps the approval stream open."""
    log({"event": "tool_call", "tool": input_data.get("tool_name"),
         "input": str(input_data.get("tool_input"))[:300]})
    return {}


def log(entry: dict):
    TRACE.parent.mkdir(exist_ok=True)
    with TRACE.open("a") as f:
        f.write(json.dumps({"time": time.strftime("%Y-%m-%d %H:%M:%S"), **entry}) + "\n")
