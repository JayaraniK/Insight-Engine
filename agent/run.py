"""Lesson 6: the orchestrator. Runs the whole team.

  uv run agent/run.py

The orchestrator doesn't do the research itself. Like a design lead, it
plans, delegates to specialists, reviews and decides what happens next.
"""
import asyncio
import json
import sqlite3
from pathlib import Path

from dotenv import load_dotenv
from claude_agent_sdk import (AssistantMessage, ClaudeAgentOptions, ResultMessage,
                              TextBlock, ToolUseBlock, query)

from agents import AGENTS
from claude_agent_sdk.types import HookMatcher
from guardrails import trace_hook

load_dotenv()
ROOT = Path(__file__).resolve().parent.parent

PLAN = """
Produce a design opportunity brief from Kaapi Kart's customer feedback, using your team:
1. collector: gather all feedback.
2. synthesizer: find the themes.
3. critic: review the themes.
4. If the critic says FIX, send its exact list back to the synthesizer ONCE, then ask the critic again.
5. writer: write the brief and the draft issues.
Do not do the research yourself. Finish with a 5-line summary: themes found, critic verdicts,
and the files written.
"""

options = ClaudeAgentOptions(
    cwd=str(ROOT),
    system_prompt="You are the research lead orchestrating a team of specialist agents.",
    agents=AGENTS,
    mcp_servers={"research": {"command": "uv", "args": ["run", "mcp_server/research_repo.py"]}},
    setting_sources=["project"],  # so the team can use your Skills
    # Pre-approve every tool any team member uses. The orchestrator itself only needs "Agent".
    allowed_tools=["Agent", "Skill", "Read", "Write",
                   "mcp__research__feedback_stats", "mcp__research__search_feedback",
                   "mcp__research__get_feedback", "mcp__research__save_insight", "mcp__research__update_insight",
                   "mcp__research__list_insights"],
    disallowed_tools=["Bash"],  # no shell: an agent tried to rename files to get around a rule
    hooks={"PreToolUse": [HookMatcher(matcher=None, hooks=[trace_hook])]},  # Lesson 7: log every step
    model="sonnet",
    max_turns=30,
)


def fresh_start():
    """Clear outputs and insights from earlier runs so this run starts clean."""
    for name in ["collected.md", "themes.md", "brief.md", "issue_drafts.md", "issues.md", "run_meta.json"]:
        (ROOT / "outputs" / name).unlink(missing_ok=True)
    with sqlite3.connect(ROOT / "data" / "kaapi.db") as con:
        con.execute("CREATE TABLE IF NOT EXISTS insights (id INTEGER PRIMARY KEY AUTOINCREMENT, "
                    "title TEXT, summary TEXT, evidence_ids TEXT, severity TEXT, "
                    "created TEXT DEFAULT CURRENT_TIMESTAMP)")
        con.execute("DELETE FROM insights")


async def main():
    fresh_start()
    async for message in query(prompt=PLAN, options=options):
        if isinstance(message, AssistantMessage):
            inside = getattr(message, "parent_tool_use_id", None)  # set when a subagent is talking
            for block in message.content:
                if isinstance(block, ToolUseBlock) and block.name in ("Agent", "Task"):
                    who = block.input.get("subagent_type", "?")
                    print(f"\n👩‍💼 LEAD → {who.upper()}")
                elif isinstance(block, ToolUseBlock):
                    name = block.name.replace("mcp__research__", "")
                    print(f"{'      ' if inside else ''}🔧 {name}")
                elif isinstance(block, TextBlock) and inside and "VERDICT" in block.text:
                    print(f"      🧐 {block.text.splitlines()[0]}")
        elif isinstance(message, ResultMessage):
            cost = f"${message.total_cost_usd:.4f}" if message.total_cost_usd is not None else "n/a"
            print(f"\n📋 LEAD'S SUMMARY\n{message.result}")
            print(f"\n✅ DONE · {message.duration_ms / 1000:.0f}s · {cost}")
            # Lesson 8: save cost and time so the evals can track them
            (ROOT / "outputs" / "run_meta.json").write_text(json.dumps({
                "cost_usd": message.total_cost_usd, "seconds": message.duration_ms / 1000,
                "turns": message.num_turns}))


asyncio.run(main())
