---
name: another-guy
description: >-
  Harness-agnostic cross-agent and cross-session relay protocol for seamless
  handoff (outbound) and pickup (inbound) across Claude Code, OpenAI Codex CLI,
  Antigravity, Cursor, OpenCode, Gemini CLI, and any other agent harness.
  Writes a zero-pollution portable relay packet under .git/another-guy/ and
  includes a stdlib transcript extractor for direct cross-harness pickup. Use
  when handing off work, picking up from another agent/session, or syncing repo
  progress ("交棒", "接棒", "接力", "同步一下进度", "another guy",
  "hand off to Codex/Claude", "pick up last session").
license: MIT
compatibility: >-
  Works in any Agent Skills harness; optional helper script requires Python 3.9+ and git.
metadata:
  author: T4HD3R
  version: "1.0.0"
---

# Another Guy (Cross-Harness Relay Protocol)

Hand off an in-progress engineering task cleanly to *another guy* (any other model, session, or agent harness) — or pick up where another agent left off without losing decisions, traps, or verification state.

Works identically across **Claude Code, OpenAI Codex CLI, Antigravity, Cursor, OpenCode, Gemini CLI**, or plain terminal sessions.

---

## Mode A — Outbound Relay ("交棒 / Hand Off")

Use when wrapping up a session, hitting context limits, or switching to another harness (e.g., Claude -> Codex).

1. **Snapshot Workspace Anchor**: Check `git status -sb`, `git branch -vv`, and `git rev-parse --short HEAD` (if in a Git repo).
2. **Resolve Canonical Zero-Pollution Relay Path**:
   ```bash
   python <skill-dir>/scripts/read_session.py relay-path --repo .
   ```
   - Inside Git (including worktrees): stores under `<git-common-dir>/another-guy/latest.md` + a timestamped archive `<ts>-<slug>.md`. This stays **100% invisible to `git status`**, never pollutes the repo, needs no `.gitignore` edit, and is immediately discoverable by any harness opened in the same repo.
   - Outside Git: stores in `<os-temp-dir>/another-guy/<dir-slug>/latest.md`.
3. **Write a High-Density Relay Packet (<= 150 lines)**: Follow `<skill-dir>/references/relay-schema.md`.
   - Include: Git anchor, true objective & exit criteria, verified artifacts (paths/URLs — never raw diff dumps), locked decisions & user overrides, **dead ends & pitfalls already tried** (so the next agent never repeats them), open blockers/unverified claims, exact next action, and suggested skills.
4. **Mandatory Secret Redaction**: Scrub all API keys, tokens, cookies, passwords, and private credentials before writing to disk.
5. **Output a 3-Line Pasteable Pointer**: Print the exact relay file path, current branch/HEAD, and one-sentence next task so the user can either just type `"another-guy"` in the next harness (same repo) or paste those 3 lines anywhere.

---

## Mode B — Inbound Pickup ("接棒 / 接力 / 同步进度 / Pick Up Last Session")

Use when starting a fresh session, resuming after a prior conversation ID, syncing progress, or picking up work from another harness (e.g., `"pick up my last Claude session"`).

### 1. Reality Check First (Never Blindly Trust Prior Claims)
Run read-only Git checks before reading claims:
```bash
git fetch --prune
git status -sb
git branch -vv
git log -n 10 --oneline --decorate
```
- Only run `git pull --ff-only` if the working tree is clean **and** the user asked to pull remote changes.
- Read project `AGENTS.md`, `CLAUDE.md`, and active `ROADMAP` / `workstreams` docs if present.

### 2. Context Cascade (Pick Up From Any Harness)
Check available handoff sources in order:
1. **Portable Relay Packet**: Check the path from `python <skill-dir>/scripts/read_session.py relay-path --repo .` (`latest.md`), or any path/summary pasted by the user.
2. **Direct Cross-Harness Session Extraction** *(even if the previous agent never ran outbound handoff!)*:
   - Discover recent sessions across Claude Code, Codex CLI, and Antigravity:
     ```bash
     python <skill-dir>/scripts/read_session.py list --cwd . --limit 10
     ```
   - Extract a compact, secret-redacted digest (never dump raw multi-hundred-KB transcripts into context):
     ```bash
     python <skill-dir>/scripts/read_session.py extract --harness <auto|claude|codex|antigravity> --latest --cwd .
     ```
     Or target a specific session ID/prefix/path with `--session <id-or-path>`.

### 3. Drift & Contradiction Check
Cross-check what the prior session or doc claimed against actual Git commits, branches, and files on disk. Explicitly call out any drift (e.g., *"Relay claimed PR merged, but local branch is still unmerged ahead by 2 commits"*).

### 4. Deliver a Crisp 3-Block Pickup Brief
Before editing anything, present:
- **Verified Completed**: Work confirmed in Git history, files, or prior session evidence.
- **Current Reality & Drift**: Branch, dirty files, remote delta, and any doc/session discrepancies.
- **Exact Next Step & Open Decisions**: The scoped task ready to execute next (plus any blocking ambiguity).

### 5. Stop or Proceed
- If the user only asked for a progress sync/report, **stop** after the 3-block brief.
- If the user asked to resume/start the next phase and no blocking ambiguity exists, begin execution immediately.

## Resources

- `<skill-dir>/references/relay-schema.md` — Fixed `latest.md` schema, secret redaction rules, and harness log locations.
- `<skill-dir>/scripts/read_session.py` — Zero-dependency Python CLI for resolving zero-pollution relay paths and extracting compact redacted digests from Claude Code, Codex CLI, and Antigravity sessions.
