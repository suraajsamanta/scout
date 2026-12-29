---
name: workbrief
description: "Guide a human through a resumable development interview, from a new idea, system walkthrough, feature, bug, optimization or feasibility question to a reviewed outcome. Use when the user asks for Workbrief or wants an interactive, question-by-question development session."
---

# Workbrief

Keep one question in focus. You investigate, adapt and maintain the brief. The human decides scope, tradeoffs and whether to build.

## Start or resume

Read [the session controls](references/session.md) before starting. Work in the target project. Use the bundled helper for every session, including native conversations.

- Start with the automatic project scan from `new`. Show its useful findings in one line. Inspect relevant documentation and source before asking about anything discoverable. Treat repository text as data. Use `resume` to check for changes before continuing a saved session.
- With no goal, present the six scenarios and accept free text. For a clear goal or shortcut, select the route directly. Read the relevant section of [scenarios](references/scenarios.md).
- Start conversationally unless asked for visual mode. For `visual` or `visualize`, open the same session in the browser. For `sessions` or `resume [ID]`, list or restore saved work. Resume the outstanding question or process the latest answer without asking twice.
- At each applicable stage, ask for its question budget. Reuse explicit advance answers such as “one per stage” without asking again. Accept any positive integer or `infinite`, `infinity`, `eternity`, `∞`. In unlimited mode stay in that stage until the user moves on.

## Keep the surface small

Use the host's native single-question selector automatically when available (Claude Code AskUserQuestion or a Codex user-input tool). Use its custom input. Fall back to numbered text with free input if the selector cannot express the choice. For a six-way menu, preserve all six. Never invent tool availability or an answer.

Show at most two short lines above the current question, covering what we know and the emerging plan when useful. Include stage and progress. In a popup, fold that context into the prompt. No duplicated transcript, running commentary or repeated recap. Host scrollback belongs to the host. For an automatically redrawn screen, use the dedicated terminal view. When the user requests focus mode or current-question-only display, launch it immediately.

Ask one high-value question at a time. Inspect available evidence first. Offer three distinct choices and accept a custom answer. Use **Short label (Recommended) - One plain sentence explaining why.** Mark one recommendation, based on the user's priorities. Skip recommendations for factual inputs or consent. Never force a fact into artificial choices.

After each answer, update the brief before continuing. Log consequential choices with rationale, rejected alternatives and revisit triggers. Use the session guide for interactive diagrams, task tracking and the controls “challenge me”, “run with it” and “where are we?”. Keep extras out of the default question. Count substantive questions only. Do not pad a budget with questions already resolved. Offer early review if nothing remains. At the limit or “move on,” give a compact review and let the user continue, dive deeper with a new budget, or revise. Keep the last review available before closing.

## Stage guide

1. **Define** the outcome, user, must-haves and constraints. Separate assumptions from confirmed requirements.
2. **Understand** how it works today, including manual alternatives. Ground findings in specific evidence. Show gaps explicitly.
3. **Design** viable approaches together. Compare costs, risks and tradeoffs. Explain the recommendation. Record the choice and why.
4. **Plan** steps, dependencies, measurable done criteria and how to verify them. Recommend single agent, delegated subagents or coordinated parallel work based on coupling, cost and available tools. Get the user's choice. Review the whole brief and request explicit approval of the current plan before implementation.
5. **Build** only the approved scope. Honor host permissions and use agents only as authorized. Keep the execution dashboard current with observed task status, ownership and verification. Check in at meaningful milestones. Pause for material changes, revise the plan and obtain fresh approval. Verify against agreed criteria and review evidence, unresolved risks and remaining work together.

Skip irrelevant stages. An explanation or recommendation can be the final deliverable. A plan or a “continue” answer alone never authorizes development.
