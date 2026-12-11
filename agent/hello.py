"""Lesson 1: your first agent.

The agent gets a goal, decides which tools to use, uses them,
reads the results and repeats until it is done. That cycle is
"the agent loop". This script prints each step so you can watch it.
"""
import asyncio

from dotenv import load_dotenv
from claude_agent_sdk import (
    AssistantMessage,
    ClaudeAgentOptions,
    ResultMessage,
    TextBlock,
    ToolUseBlock,
    query,
)

load_dotenv()  # reads ANTHROPIC_API_KEY from your .env file

options = ClaudeAgentOptions(
    # The agent's job description
    system_prompt="You are a research assistant for Kaapi Kart, a filter-coffee subscription startup.",
    # The ONLY tools it may use: read files and list files. Nothing else.
    allowed_tools=["Read", "Glob"],
    # Safety limit: stop after 5 rounds of the loop
    max_turns=5,
    # Which Claude model does the thinking. "haiku" is the fastest, cheapest one:
    # plenty for a simple job like this. Try "sonnet" or "opus" to compare.
    model="haiku",
)

GOAL = "Read README.md and summarise what this project is in 3 short bullets."


async def main():
    print(f"GOAL: {GOAL}\n")
    async for message in query(prompt=GOAL, options=options):
        if isinstance(message, AssistantMessage):
            for block in message.content:
                if isinstance(block, TextBlock):
                    print(f"💭 AGENT SAYS:\n{block.text}\n")
                elif isinstance(block, ToolUseBlock):
                    print(f"🔧 USES TOOL: {block.name}  {block.input}\n")
        elif isinstance(message, ResultMessage):
            print("✅ DONE")
            print(f"   turns: {message.num_turns}")
            print(f"   time:  {message.duration_ms / 1000:.1f} s")
            if message.total_cost_usd is not None:
                print(f"   cost:  ${message.total_cost_usd:.4f}")


asyncio.run(main())
