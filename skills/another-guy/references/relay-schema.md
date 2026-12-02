# Portable Relay Schema & Cross-Harness Reference

Keep outbound branch relay packets (`.git/another-guy/branches/<branch-slug>-<hash>.md`, written via `read_session.py write-relay`) under **150 lines**. Reference files, commits, and artifacts by path or ID — never paste huge diffs or secrets.

---

## 1. Relay Packet Template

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

## 2. Lightweight Best-Effort Secret Redaction (Mode B Fallback)

Mode A (writing an explicit relay packet without reading raw logs) is the primary, safest path. When falling back to Mode B transcript extraction, `scripts/read_session.py` runs a compact two-layer best-effort pass and labels the active engine in the digest header (`built-in` or `built-in + gitleaks`):
- **Structural URI credentials**: Parses RFC 3986 `scheme://[user]:password@host` URIs with `urllib.parse.urlsplit` (including password-only URIs like `redis://:pass@host` and passwords containing `@`).
- **Common high-signal credentials**: PEM private key blocks, major provider token prefixes (AWS `AKIA`/`ASIA`, GitHub `ghp_`/`github_pat_`, OpenAI/Anthropic `sk-`, Stripe `sk_live_`/`rk_live_`, Slack `xox...`, Google `AIza`, JWT `eyJ...`), `Bearer`/`Basic`/Cookie/`X-API-Key` headers, and explicit quoted/unquoted `*_PASSWORD=` / `*_SECRET=` / `*_API_KEY=` / `*_TOKEN=` assignments.
- **Optional `gitleaks` second pass**: Automatically runs `gitleaks stdin` when `gitleaks` is installed on `PATH` for broader vendor-specific coverage.

**Boundary**: Built-in redaction intentionally avoids fragile per-CLI shell parsers or natural-language password heuristics (such as ad-hoc CLI flags or prose passwords). Install `gitleaks` for strict scanning and always review extracted digests before sharing externally. Never copy raw secrets or `.env` values into relay packets.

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
