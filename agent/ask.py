"""Lesson 3: an agent that answers questions using YOUR MCP server.

Run:  uv run agent/ask.py "What are customers saying about delivery?"
"""
import asyncio
import sys

from dotenv import load_dotenv
from claude_agent_sdk import (AssistantMessage, ClaudeAgentOptions, ResultMessage,
                              TextBlock, ToolUseBlock, query)

load_dotenv()

QUESTION = sys.argv[1] if len(sys.argv) > 1 else "What are customers saying about delivery?"

options = ClaudeAgentOptions(
    system_prompt=("You are a UX researcher for Kaapi Kart, a filter-coffee subscription startup. "
                   "Answer ONLY from the research-repo tools. Quote customers word for word and "
                   "give the feedback id after each quote, like (#12)."),
    # Plug in your MCP server. The agent starts it as a small background program.
    mcp_servers={"research": {"command": "uv", "args": ["run", "mcp_server/research_repo.py"]}},
    # Tool names follow the pattern mcp__<server name>__<tool name>
    allowed_tools=["mcp__research__feedback_stats", "mcp__research__search_feedback",
                   "mcp__research__get_feedback"],
    model="haiku",
    max_turns=10,
)


async def main():
    print(f"QUESTION: {QUESTION}\n")
    async for message in query(prompt=QUESTION, options=options):
        if isinstance(message, AssistantMessage):
            for block in message.content:
                if isinstance(block, TextBlock):
                    print(f"💭 {block.text}\n")
                elif isinstance(block, ToolUseBlock):
                    print(f"🔧 {block.name.replace('mcp__research__', '')}  {block.input}\n")
        elif isinstance(message, ResultMessage):
            cost = f"${message.total_cost_usd:.4f}" if message.total_cost_usd is not None else "n/a"
            print(f"✅ DONE · {message.num_turns} turns · {message.duration_ms / 1000:.1f}s · {cost}")


asyncio.run(main())
