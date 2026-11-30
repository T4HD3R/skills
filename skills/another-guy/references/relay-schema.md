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

## 2. Mandatory Secret Redaction Checklist

Before writing `latest.md` or printing a relay summary, replace all sensitive values with `[REDACTED]`:
- API keys & platform tokens (`sk-...`, `ghp_...`, `gho_...`, `github_pat_...`, `cfut_...`, `creem_...`, `Bearer ...`)
- Bot / webhook / monitoring secrets (`\d{8,10}:AA...`, `uk1_...`, `crsr_...`)
- Passwords, session cookies, `.env` values, and private key blocks (`BEGIN ... PRIVATE KEY`)
- Never copy raw secret paths or auth tokens from prior transcripts into the relay file.

---

## 3. Cross-Harness Session Discovery Locations

`scripts/read_session.py` inspects standard local storage automatically (zero third-party dependencies):

| Harness | Default Session Location | Key Identifiers Extracted |
| :--- | :--- | :--- |
| **Claude Code** | `~/.claude/projects/**/*.jsonl` | `sessionId`, `cwd`, `type="user"` / `type="assistant"`, touched `file_path` |
| **OpenAI Codex CLI** | `~/.codex/sessions/**/*.jsonl` & `~/.codex/archived_sessions/**/*.{jsonl,jsonl.zst}` | `session_meta` (`id`, `cwd`), `response_item` user/assistant messages (streaming `.zst` supported; strips injected boilerplate), `event_msg` |
| **Antigravity** | `~/.gemini/antigravity/brain/<uuid>/.system_generated/logs/transcript.jsonl` | Dir UUID, `USER_EXPLICIT` (`<USER_REQUEST>`), final `PLANNER_RESPONSE`, touched paths |
| **Generic Fallback** | Any `.md`, `.txt`, or `.jsonl` path | Compact tail + user/assistant line extraction |

---

## 4. Mode C — Skeptical Takeover Verdict Template

Use this crisp format when taking over or second-opinion auditing another agent's PR, diagnosis, or branch:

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
