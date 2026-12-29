# Session controls

Run `python3 <skill-dir>/scripts/brief.py` from the project root, replacing `<skill-dir>` with the directory containing SKILL.md. The snippets below are arguments to that command. Pass user data as quoted arguments, never shell code. If project writes are forbidden, run the helper in a private temporary directory instead and tell the user where the brief lives. Keep secrets and sensitive data out of locally saved sessions and exports.

## Drive the session

- `new` opens the scenario menu. For known intent use e.g. `new 'Trace a refund' --scenario 'System comprehension'`. Both a scenario answer and a direct route lead to Define depth. For free text, infer the route and use `update --scenario 'Debugging'` with the actual route.
- `list` shows sessions. `show` reads the latest. Pin every subsequent command with `--session ID` **before** the command, including server and screen. On resume inspect history, pending question, budget, approval and current project changes.
- Present the returned question once. In native or text mode record the actual response with `answer 'Response' --rev N` using the displayed revision. If stale, read `show` and reconcile. A browser or terminal submission is already saved. Never submit a second copy.
- Inspect the returned state. If waiting, read the last history entry. You supply the next action. If a new question is already open, use it. Keep helper output out of the user-facing message.
- `update --summary '...' --plan '...' --notes '...' --flow 'Input|Validation|Storage'` replaces the supplied fields. Keep summary and plan short. Preserve accumulated evidence, paths, decisions, assumptions, open issues and verification details in notes. Only change plan when necessary, as it invalidates approval.
- When depth is set, track `count` against `limit` (null means unlimited). Use `ask 'Question?' 'Label - Reason.' 'Label - Reason.' 'Label - Reason.' --recommend 1` for the next adaptive question. The index is one-based. Use 0 for facts with no recommendation. Use `--recommend 0` for facts.
- `review` offers Continue, Dive deeper or Revise. Use `review --finish` for terminal stages. On continuation use `depth Understand` with the next applicable stage. For deeper work use `depth` for the same stage. For revisions revisit the affected decision and check downstream assumptions. Only call `done` after the user selects Finish in the final review.
- Save the plan before Plan review. After the user selects Continue in that review, run `approve`. Only the user's explicit approval and `approved` true allow `depth Build` and implementation. If paused, leave it resumable. Publish check-ins with `ask ... --kind milestone` so the dashboard can alert. Wait for feedback before proceeding. Report passed, failed and unrun checks accurately.

## Natural controls

Interpret these as controls before recording an answer. If the state has a control field, handle it now. The question stays open and uncounted. Use update to clear the control, including any explanation in notes. Keep follow-ups out of the substantive budget with `ask ... --kind discussion`.

- “Why?” or “let's talk about it more” expands the reasoning and returns to the decision. “You decide” accepts the recommendation for ordinary choices only.
- “Summarize” shows the brief. “Back” revisits a choice. “Move on” opens review. “Pause” leaves the saved session intact.
- “Visualize” runs `serve` in a managed background process. Share the private loopback URL only with the user. Keep it running through the session. The user can enable sound there. Stop your server on close. Use `export` for a standalone read-only HTML snapshot if live mode is unavailable.
- For a focused terminal on macOS, run `focus` to open the session in Terminal automatically. Elsewhere or if unavailable, provide the pinned `screen` command to run in a separate interactive terminal at the project root. Use arrows and Enter or Tab for free text, m to mute and q to exit.
- While the user answers in a connected view, run `wait 30` and recheck state on timeout. Don't open a competing blocking popup. Accept chat replies as well. On interruption resume with `show`. If background waiting is unavailable, explain that a chat nudge resumes the agent. Neither view runs a model by itself.
