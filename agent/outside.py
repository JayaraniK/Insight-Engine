"""Lesson 5: an agent that uses OUTSIDE tools: the web and GitHub.

It reads your repo's Issues (read-only), researches how other subscription
brands handle pausing, then DRAFTS a GitHub Issue for the top opportunity.
It cannot create anything yet: that comes in Lesson 7, behind your approval.

Run:  uv run agent/outside.py
"""
import asyncio
import os
from pathlib import Path

from dotenv import load_dotenv
from claude_agent_sdk import (AssistantMessage, ClaudeAgentOptions, ResultMessage,
                              ToolUseBlock, query)

load_dotenv()
ROOT = Path(__file__).resolve().parent.parent
REPO = "JayaraniK/Insight-Engine"

TASK = f"""
1. Using the GitHub tools, list the open issues in the repo {REPO} and tell me how many there are.
2. Read outputs/brief_with_skills.md and pick the opportunity about pausing or skipping a subscription.
3. Use web search to find how 2-3 coffee or food subscription brands let customers pause or skip.
   Cite each source with its URL.
4. Write a draft GitHub Issue for that opportunity with: a title, the customer problem,
   2 customer quotes with ids, the job to be done, what competitors do (with links),
   and acceptance criteria as a checklist. Reply with the draft only, in Markdown.
"""

options = ClaudeAgentOptions(
    cwd=str(ROOT),
    system_prompt="You are a UX researcher for Kaapi Kart, a filter-coffee subscription startup.",
    mcp_servers={
        # GitHub's own MCP server, hosted by GitHub. "/x/issues/readonly" = Issues tools only,
        # and only the ones that READ. Least privilege, enforced by the server itself.
        "github": {
            "type": "http",
            "url": "https://api.githubcopilot.com/mcp/x/issues/readonly",
            "headers": {"Authorization": f"Bearer {os.environ.get('GITHUB_TOKEN', '')}"},
        },
    },
    # "mcp__github" allows every tool on that server (which is already read-only).
    allowed_tools=["mcp__github", "WebSearch", "Read"],
    model="sonnet",
    max_turns=20,
)


async def main():
    if not os.environ.get("GITHUB_TOKEN"):
        print("⚠️  No GITHUB_TOKEN in your .env file yet. See Lesson 5, step 1.")
        return
    async for message in query(prompt=TASK, options=options):
        if isinstance(message, AssistantMessage):
            for block in message.content:
                if isinstance(block, ToolUseBlock):
                    print(f"🔧 {block.name}  {str(block.input)[:100]}")
        elif isinstance(message, ResultMessage):
            out = ROOT / "outputs" / "issue_draft.md"
            out.write_text(message.result or "(no result)")
            cost = f"${message.total_cost_usd:.4f}" if message.total_cost_usd is not None else "n/a"
            print(f"\n✅ DONE · {message.num_turns} turns · {message.duration_ms / 1000:.0f}s · {cost}")
            print(f"📄 Draft saved to {out.relative_to(ROOT)}")


asyncio.run(main())
