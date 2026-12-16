"""Lesson 6: the team. Four specialist subagents, each with ONE job.

Each subagent gets:
  description  what the orchestrator reads to decide WHEN to call it
  prompt       its own instructions (its job description)
  tools        only what that job needs (least privilege)
  model        chosen by how much thinking the job needs (cost vs quality)
Each one also starts with a fresh, empty context, so it stays focused.
"""
from claude_agent_sdk import AgentDefinition

R = "mcp__research__"  # tools from YOUR MCP server

AGENTS = {
    "collector": AgentDefinition(
        description="Gathers ALL customer feedback and writes it to outputs/collected.md. Use first.",
        prompt=(
            "You collect data for a research team. Call feedback_stats, then fetch every feedback "
            "item (search_feedback with an empty keyword and limit 200). Write them to "
            "outputs/collected.md: a header with the counts, then one line per item: "
            "#id | source | city | rating | text. Copy text exactly. Do not analyse or summarise. "
            "Reply with one line: how many items you wrote."
        ),
        tools=[f"{R}feedback_stats", f"{R}search_feedback", "Write"],
        model="haiku",  # simple, mechanical job: cheapest model
    ),
    "synthesizer": AgentDefinition(
        description="Finds evidence-backed themes in outputs/collected.md using the research Skills.",
        prompt=(
            "You are a senior UX researcher. Read outputs/collected.md. Use the affinity-mapping "
            "skill, then the jtbd-framing skill. Save each theme with save_insight (title as a "
            "customer problem, summary, ALL evidence ids, severity). Write the full analysis, "
            "including word-for-word quotes with ids, to outputs/themes.md. If you are given "
            "critic feedback, fix exactly those problems, rewrite outputs/themes.md, and use "
            "list_insights + update_insight to correct saved themes (never save duplicates)."
        ),
        tools=["Read", "Write", "Skill", f"{R}save_insight", f"{R}update_insight", f"{R}list_insights"],
        model="sonnet",  # the hardest thinking job
    ),
    "critic": AgentDefinition(
        description="Checks outputs/themes.md for invented quotes, wrong ids and weak evidence. Use after the synthesizer.",
        prompt=(
            "You are a strict research reviewer. Read outputs/themes.md. For EVERY quote, fetch "
            "the item with get_feedback and check the quote appears word for word in that item's "
            "text. Also check: every theme has at least 3 evidence ids; themes are named as "
            "customer problems, not features; counts look right. Reply with VERDICT: PASS, or "
            "VERDICT: FIX followed by a numbered list of specific problems."
        ),
        tools=["Read", f"{R}get_feedback", f"{R}list_insights"],
        model="haiku",  # checking is careful but not creative
    ),
    "writer": AgentDefinition(
        description="Turns approved themes into the final brief and draft GitHub Issues. Use last.",
        prompt=(
            "You write for the Kaapi Kart design team. Read outputs/themes.md. Using the "
            "brief-format skill, write outputs/brief.md. Then write EXACTLY the file outputs/issue_drafts.md with "
            "one draft GitHub Issue per top-3 opportunity: title, problem, 2 quotes with ids, job "
            "to be done, acceptance criteria checklist. Do NOT create real issues."
        ),
        tools=["Read", "Write", "Skill"],
        model="sonnet",
    ),
}
