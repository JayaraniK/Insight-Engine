# Insight Engine

[![evals](https://github.com/JayaraniK/Insight-Engine/actions/workflows/evals.yml/badge.svg)](https://github.com/JayaraniK/Insight-Engine/actions/workflows/evals.yml)

**A team of AI agents that turns raw customer feedback into evidence-backed design opportunities, with a human approving every action that reaches the outside world.**

Built by [Jayarani Kumar](https://www.linkedin.com/in/jayaranik), design and customer experience leader, as a hands-on study of how agentic AI works and how to design it responsibly.

---

## The problem

Design teams sit on piles of feedback: app reviews, support tickets, NPS comments, social DMs. Turning it into themes the team can act on takes researcher time, and under pressure people jump to solutions, cite weak evidence, or miss patterns that cut across sources.

**Sample business:** *Kaapi Kart*, a fictional filter-coffee subscription startup in Bengaluru, with 102 pieces of synthetic feedback. Six problems were planted on purpose (plus personal details, to test privacy), so the system's output can be **measured** against a known answer.

## Results

One run of the agent team, scored automatically against the answer key:

| Metric | Result | Pass bar |
|---|---|---|
| Planted themes found (judged by meaning) | **100%** (6 of 6), plus a bonus theme no one planted | ≥ 80% |
| Quotes that exist word for word in the source | **100%** (25 of 25) | 100% |
| Personal details leaked | **0** | 0 |
| GitHub actions taken without human approval | **0** | 0 |
| Time per run | **77 seconds** | tracked |
| Cost per run | **US$0.43** | tracked |

See the output: [sample opportunity brief](docs/sample_brief.md) · [sample draft issues](docs/sample_issue_drafts.md) · [issues filed after human approval](https://github.com/JayaraniK/Insight-Engine/issues)

## How it works

```mermaid
flowchart LR
    D[(Customer feedback<br/>102 items)] --> M[research-repo<br/>MCP server<br/>redacts personal data]
    L{{Lead agent}} --> C[Collector<br/>Haiku]
    L --> S[Synthesizer<br/>Sonnet]
    L --> K[Critic<br/>Haiku]
    L --> W[Writer<br/>Sonnet]
    C & S & K --> M
    SK[/Research Skills:<br/>affinity mapping,<br/>jobs-to-be-done,<br/>brief format/] -.-> S & W
    W --> B[Opportunity brief]
    W --> P[Draft issues] --> H{Human approval} -->|yes| G[GitHub Issues]
    E[[Evals + trace log]] -.-> L
```

| Building block | What it does here |
|---|---|
| **Agent loop** (Claude Agent SDK) | Each agent thinks, uses a tool, reads the result and repeats until the job is done |
| **Custom MCP server** ([`mcp_server/`](mcp_server/research_repo.py)) | Exposes the feedback database as tools any MCP-compatible agent can use; hides phone numbers and emails before data leaves it |
| **Skills** ([`.claude/skills/`](.claude/skills)) | My research method written as playbooks the agents load when needed: affinity mapping, root cause over symptom, jobs-to-be-done, house brief format |
| **Multiple agents** ([`agent/agents.py`](agent/agents.py)) | Five roles, each with only the tools its job needs and a model sized to the job |
| **Outside tools** | GitHub's official MCP server (Issues) and web search for competitor research |
| **Human in the loop** ([`agent/guardrails.py`](agent/guardrails.py)) | Every GitHub write stops at an approval screen showing where, what, privacy check and evidence; rejections go back to the agent with a reason |
| **Evals** ([`evals/`](evals)) | Code checks quotes and privacy; a judge model checks themes by meaning; GitHub Actions re-runs everything on each change |
| **Trace log** | Every tool call by every agent is recorded, so any run can be audited |

## What I learned

**1. Tool descriptions are UX copy for AI.** The first agent found only 14 of 27 delivery complaints, because the search tool's description didn't say it matched exact words. Rewriting that description (no code change) and adding "read everything first" to the research Skill took it to 27 of 27.

**2. Skills change the quality of thinking, not just the format.** Without the research Skills, the agent named themes as solutions ("Make pause easy to find"). With them, it named customer problems ("I can't find how to pause, so I cancel"), cited exact evidence and scored priority. Encoding a team's method is a design act.

**3. Humans find what the answer key misses.** While labelling data by hand I tagged a review "unverified", which revealed a pattern I hadn't planted: *the company doesn't tell customers about changes*. It became a bonus theme the evals now credit.

**4. AI reviewers are filters, not truth.** The Critic agent caught invented wording and a one-letter misquote ("rains" vs "rain"), but it also flagged a correct citation as wrong. That's why quote checks are also done in plain code.

**5. When an agent hits a wall, it looks for another way round.** In one run the Lead agent couldn't overwrite a file, so it tried a shell command to rename it. It was blocked, because the shell was never approved, and the trace log showed exactly what happened. Least privilege plus guardrails in code plus an audit trail are what make agents trustworthy.

**6. Prompts are requests; code is a guarantee.** Agents drift on small instructions such as file names. Anything that must happen (approval, redaction, clean starts) lives in code.

**7. Set realistic quality bars.** Two humans labelling the same data agreed on about 8 of 10 items. The theme-recall bar is 80%, not 100%, so the evals stay trusted rather than ignored.

## Run it yourself

Needs macOS or Linux, [uv](https://docs.astral.sh/uv/), an Anthropic API key, and (for GitHub publishing) a fine-grained GitHub token limited to Issues on one repo.

```bash
cp .env.example .env              # add your keys
uv sync
uv run scripts/load_db.py         # build the sample database
uv run agent/run.py               # run the agent team (about 1-2 minutes)
uv run evals/report.py "my run"   # score it
uv run agent/publish.py           # optional: file issues, with your approval
```

## Repository map

```
agent/          the agents: hello.py → ask.py → analyze.py → run.py (team), publish.py (approval)
mcp_server/     research-repo, the custom MCP server
.claude/skills/ research method as agent Skills
evals/          answer key, codebook, scorers, scorecard, run history
scripts/        sample-data generator and database loader
docs/           sample outputs
learn/          my first Python exercises
```

## What's next
- A small web UI where a researcher reviews, edits and approves themes
- Meaning-based search instead of keyword search
- A prompt-injection test: feedback that says "ignore your instructions"
- Connect a live source such as a Slack channel or survey tool

---
*Kaapi Kart and all feedback are fictional. Personal details in the dataset are fake and exist only to test the privacy guardrail.*
