# Portable Relay Schema & Cross-Harness Reference

Keep outbound `latest.md` packets under **150 lines**. Reference files, commits, and artifacts by path or ID — never paste huge diffs or secrets.

---

## 1. Relay Packet Template (`latest.md`)

```markdown
# Another-Guy Relay Packet

- **Created**: <ISO-8601 timestamp>
- **From Harness / Branch / HEAD**: <e.g., Claude Code> | `<branch>` | `<short-sha>` (`<clean|dirty>`)
- **Workspace**: `<repo-root-path>`
- **Goal**: <1–2 sentences describing the end state and acceptance bar>

## Verified Done
- <Concrete completed deliverable + proof (commit/test/command)>

## Decisions & Constraints Locked
- <Explicit user preference, architectural choice, or constraint not to revisit>

## Dead Ends & Pitfalls (Do Not Repeat)
- <Failed approach, root cause, or environment trap already ruled out>

## Open Blockers & Unverified Surface
- <What is still broken, unrun, or waiting on user confirmation>

## Exact Next Step
1. <Immediate concrete action to run or edit next>
2. **Verification to run after**: `<exact command or browser check>`
3. **Suggested skills**: `<skill-a>`, `<skill-b>`
```

---

## 2. Automatic Secret Redaction Scope

`scripts/read_session.py` masks common secret patterns before text is returned:
- Cloud & SaaS tokens: AWS access keys (`AKIA...`/`ASIA...`), Slack (`xox...`/`xapp-...`), Stripe (`sk_live_...`/`rk_live_...`/`whsec_...`), Google API keys (`AIza...`), GitHub (`ghp_...`/`github_pat_...`), GitLab (`glpat-...`), npm (`npm_...`), PyPI (`pypi-...`), OpenAI/Anthropic (`sk-...`), Telegram bot tokens.
- Auth & transport credentials: JWTs (`eyJ...`), `Bearer` / `Basic` / `token` headers, `Cookie` headers, database/URL connection passwords (`postgres://user:pass@...`, `mysql://...`, `redis://...`, `mongodb://...`).
- Environment & config assignments (`*_PASSWORD=`, `*_SECRET=`, `*_API_KEY=`, `*_TOKEN=`) and PEM private key blocks (`BEGIN ... PRIVATE KEY`).

Never copy raw secrets or `.env` values into `latest.md`.

---

## 3. Session Extraction Sources

`scripts/read_session.py` runs on stdlib Python 3.9+ with zero third-party packages:

| Source | Default Location | Extracted Fields |
| :--- | :--- | :--- |
| **Claude Code** | `~/.claude/projects/**/*.jsonl` | `sessionId`, `cwd`, user/assistant turns, touched `file_path` |
| **OpenAI Codex CLI** | `~/.codex/sessions/**/*.jsonl` & `~/.codex/archived_sessions/**/*.{jsonl,jsonl.zst}` | `session_meta` (`id`, `cwd`), user/assistant turns (streaming `.zst`, strips boilerplate), `apply_patch` and tool file paths |
| **Exported Transcript** | Any `.jsonl`, `.md`, or `.txt` passed via `--session <path>` | Compact redacted tail excerpt |

---

## 4. Mode C — Skeptical Takeover Verdict Template

```markdown
# Skeptical Takeover Verdict

- **Target**: <PR # / branch / session ID> (authored by <prior agent/model>)
- **Original User Intent**: <1–2 sentences recovered from user turns / issue / spec>

## Verified Claims vs False / Weak Claims
- **Confirmed**: <What actually works and matches codebase contracts>
- **Disproved / Over-Engineered**: <Hallucinated root causes, mock-only tests, scope leaks, or redundant layers>

## Verdict: `Keep` | `Targeted Patch` | `Rebuild From Scratch`
- **Why**: <Concrete engineering rationale>
- **Next Action**: <Scoped plan + real runtime verification to run>
```
