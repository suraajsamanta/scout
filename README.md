# Workbrief

One question at a time, with a short summary and a plan that stay in view. Use the same session in Codex, Claude Code, a focused terminal or a browser. Python 3.10+ on macOS or Linux. No runtime packages or API keys required by Workbrief. Your coding agent provides the intelligence.

## Start

In a new conversation inside the project you want to work on, try one of these prompts.

- Codex — `$workbrief focus`
- Claude Code — `/workbrief focus`
- Either — “Use Workbrief to trace how an invoice is saved. One question per stage.”

Without **focus**, the skill prefers one native selector at a time. Host applications retain their transcript. On macOS, **focus** opens a separate Terminal screen that replaces the previous question. On Linux run `~/workbrief/brief screen` from the same project once the agent starts a session. Keep the agent running. The helper cannot generate questions on its own.

Use arrows or a number and Enter to answer, Tab to type, m to mute, q to close. At the depth prompt, type a positive count or “infinite”. Use “move on” to end that stage. Try “why?”, “let’s talk about it more”, “summarize”, “back” or “visualize”. Say “resume” to your agent to continue later.

**Visualize** opens a local dashboard. Enable Sound once to hear milestone chimes. The browser and terminal share a single question and reject stale answers. Stop the server with Ctrl+C if you started it yourself. For a read-only HTML copy, run `~/workbrief/brief export`.

## How sessions work

Choose **0 → 1**, **System comprehension**, **Feature development**, **Debugging**, **Optimization** or **Exploration**, or describe the goal. The agent guides you through the relevant parts of Define, Understand, Design, Plan and Build. You review each stage and approve the plan before implementation. The helper records approval and gates the Build stage. Your host controls actual tool permissions.

Sessions live under `.workbrief/sessions/` in your project. Markdown files include a machine-readable state block. Use the agent to make changes. Keep private browser links, session files and exported snapshots confidential. Avoid entering secrets. A local ignore file excludes new sessions from Git by default.

## Install from another checkout

From the repository root, run the following once for the clients you use. Skip links that already exist.

```sh
mkdir -p ~/.codex/skills ~/.claude/skills
ln -s "$PWD/workbrief" ~/.codex/skills/workbrief
ln -s "$PWD/workbrief" ~/.claude/skills/workbrief
```

Start a fresh conversation. The links point to this checkout, so keep it in place.

## Verify

Run `python3 -m unittest discover -s tests -v` for session and real pseudo-terminal checks. For the optional browser test, make playwright-core available to Node, set CHROME_BIN to a Chromium executable and run `node tests/browser.cjs`. The browser test uses a disposable directory and a loopback server.
