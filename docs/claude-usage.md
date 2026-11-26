# Working with Claude Code: usage and starting fresh

*Written 27 Nov 2026. Notes for myself, not for the thesis.*

There are two different kinds of "usage".

## 1. Plan limits (Pro plan) — reset automatically

| Limit | Resets |
|---|---|
| 5-hour limit | every 5 hours |
| Weekly limit (all models) | once a week |

They can't be reset by hand. **Extra usage is turned off**, so nothing is ever charged beyond the Pro
subscription: when a limit is reached, Claude pauses until it resets. The "cost" number shown in Claude Code is only
an estimate of pay-per-use API prices — informational, not billed.

## 2. Conversation size (context) — this one I can reset

A long chat makes every new message re-read the whole history, so it uses the plan limits faster. Starting fresh
makes each message much cheaper.

**How:**

- **New session (recommended):** ⌘N (or **New session**) → choose the **`Diploma`** folder.
- **Clear the current session:** type `/clear` in the message box.

## Nothing important is lost — it lives in files

| What | Where | Loaded automatically? |
|---|---|---|
| Project rules, stack, code map | `CLAUDE.md` | ✅ every new session |
| Roadmap, progress, measurements | `docs/PLAN.md` | read when needed (CLAUDE.md points to it) |
| Thesis notes | `docs/file-reading.md`, `docs/languages.md`, `docs/m2-summary.md` | read when needed |
| "I commit myself", project status | Claude's memory folder (`~/.claude/…/memory/`) | ✅ every new session |
| All the code | git repo (commit + push after each milestone) | ✅ |

Only the chat history itself is lost.

## After starting fresh

Say what to do next, e.g. **"start M3b"**. The new session reads `CLAUDE.md` and knows the project, the rules and
the next milestone.

Before starting fresh: make sure everything is committed (`git status --short` shows nothing important) and the dev
servers can be started again:

```bash
cd backend && uv run fastapi dev app/main.py
cd web && npm run dev
```
