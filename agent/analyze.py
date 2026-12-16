"""Lesson 4: a full analysis, with or without your Skills.

Run both and compare:
  uv run agent/analyze.py            (uses your Skills)
  uv run agent/analyze.py --no-skills
The brief is saved in outputs/.
"""
import asyncio
import sys
from pathlib import Path

from dotenv import load_dotenv
from claude_agent_sdk import (AssistantMessage, ClaudeAgentOptions, ResultMessage,
                              SystemMessage, TextBlock, ToolUseBlock, query)

load_dotenv()
ROOT = Path(__file__).resolve().parent.parent
USE_SKILLS = "--no-skills" not in sys.argv

TASK = ("Analyse all Kaapi Kart customer feedback and write an opportunity brief "
        "for the design team. Reply with the brief only.")

options = ClaudeAgentOptions(
    cwd=str(ROOT),
    system_prompt="You are a UX researcher for Kaapi Kart, a filter-coffee subscription startup.",
    mcp_servers={"research": {"command": "uv", "args": ["run", "mcp_server/research_repo.py"]}},
    allowed_tools=["mcp__research__feedback_stats", "mcp__research__search_feedback",
                   "mcp__research__get_feedback"],
    # Skills live in .claude/skills/ and load from the "project" setting source
    setting_sources=["project"],
    skills=["affinity-mapping", "jtbd-framing", "brief-format"] if USE_SKILLS else [],
    model="sonnet",  # synthesis needs more reasoning than a lookup, so a stronger model
    max_turns=20,
)


async def main():
    mode = "with_skills" if USE_SKILLS else "no_skills"
    print(f"MODE: {mode}\n")
    async for message in query(prompt=TASK, options=options):
        if isinstance(message, SystemMessage) and message.subtype == "init":
            mine = [s for s in message.data.get("skills", []) if s in
                    ("affinity-mapping", "jtbd-framing", "brief-format")]
            print(f"📚 Skills found: {mine or 'none'}\n")
        elif isinstance(message, AssistantMessage):
            for block in message.content:
                if isinstance(block, ToolUseBlock):
                    name = block.name.replace("mcp__research__", "")
                    print(f"🔧 {name}  {block.input}")
        elif isinstance(message, ResultMessage):
            out = ROOT / "outputs" / f"brief_{mode}.md"
            out.write_text(message.result or "(no result)")
            cost = f"${message.total_cost_usd:.4f}" if message.total_cost_usd is not None else "n/a"
            print(f"\n✅ DONE · {message.num_turns} turns · {message.duration_ms / 1000:.0f}s · {cost}")
            print(f"📄 Brief saved to {out.relative_to(ROOT)}")


asyncio.run(main())
