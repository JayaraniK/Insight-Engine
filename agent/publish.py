"""Lesson 7: publish the draft issues to GitHub, with a human in the loop.

  uv run agent/publish.py

The agent can now WRITE to GitHub, but every write stops at your approval
screen first. Reads are pre-approved; writes are not, so they go to you.
"""
import asyncio
import os
from pathlib import Path

from dotenv import load_dotenv
from claude_agent_sdk import (AssistantMessage, ClaudeAgentOptions, ResultMessage,
                              ToolUseBlock, query)
from claude_agent_sdk.types import HookMatcher

from guardrails import approve_github_writes, trace_hook

load_dotenv()
ROOT = Path(__file__).resolve().parent.parent
REPO = "JayaraniK/Insight-Engine"

# Code, not a prompt, decides which file to publish (agents drift on file names)
drafts = next((p for p in [ROOT / "outputs" / "issue_drafts.md", ROOT / "outputs" / "issues.md"]
               if p.exists()), None)

TASK = f"""
Read {drafts.relative_to(ROOT) if drafts else 'outputs/issue_drafts.md'}. It contains draft GitHub issues.
For each draft, create one GitHub issue in the repo {REPO} with its title and full body.
If a creation is rejected or blocked, do NOT retry it. Move on to the next one.
Finish with two lists: issues created (with their URLs) and issues skipped (with the reason).
"""


async def one_message():
    # Approval prompts need a "streaming" conversation, so the prompt is sent like this
    yield {"type": "user", "message": {"role": "user", "content": TASK}}


options = ClaudeAgentOptions(
    cwd=str(ROOT),
    system_prompt="You publish approved research findings as GitHub issues.",
    mcp_servers={
        # Issues toolset WITHOUT /readonly: write tools exist now...
        "github": {"type": "http", "url": "https://api.githubcopilot.com/mcp/x/issues",
                   "headers": {"Authorization": f"Bearer {os.environ.get('GITHUB_TOKEN', '')}"}},
    },
    # ...but only reading is pre-approved. Every write goes to approve_github_writes.
    allowed_tools=["Read", "mcp__github__list_*", "mcp__github__get_*",
                   "mcp__github__search_*", "mcp__github__issue_read"],
    can_use_tool=approve_github_writes,
    hooks={"PreToolUse": [HookMatcher(matcher=None, hooks=[trace_hook])]},
    model="sonnet",
    max_turns=25,
)


async def main():
    if not drafts:
        print("⚠️  No draft issues found in outputs/. Run agent/run.py first.")
        return
    print(f"📄 Publishing drafts from {drafts.relative_to(ROOT)}")
    async for message in query(prompt=one_message(), options=options):
        if isinstance(message, AssistantMessage):
            for block in message.content:
                if isinstance(block, ToolUseBlock):
                    print(f"🔧 {block.name.replace('mcp__github__', 'github: ')}")
        elif isinstance(message, ResultMessage):
            cost = f"${message.total_cost_usd:.4f}" if message.total_cost_usd is not None else "n/a"
            print(f"\n📋 RESULT\n{message.result}\n\n✅ DONE · {cost}")
            print("🧾 Every step is logged in outputs/trace.jsonl")


asyncio.run(main())
