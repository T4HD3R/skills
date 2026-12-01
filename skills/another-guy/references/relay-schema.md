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

## 2. Layered Best-Effort Secret Redaction

`scripts/read_session.py` applies two layers before text enters context and labels the active engine in the digest header (`built-in` or `built-in + gitleaks`, best-effort — always review before sharing externally):
- **Structural URI credentials**: Parses any RFC 3986 `scheme://[user]:password@host` URI with `urllib.parse.urlsplit` so passwords are masked across all protocols, including password-only Redis URIs (`redis://:pass@host`, `rediss://:pass@host`) and passwords containing `@`.
- **Provider tokens (Gitleaks-aligned)**: AWS (`AKIA...`/`ASIA...`), Alibaba Cloud (`LTAI...`), Slack (`xox...`/`xapp-...`), Stripe (`sk_live_...`/`rk_live_...`/`whsec_...`), Google (`AIza...`), GitHub (`ghp_...`/`github_pat_...`), GitLab (`glpat-...`), Hugging Face (`hf_...`), npm, PyPI, SendGrid, Databricks, DigitalOcean, Supabase, Linear, PlanetScale, Postman, Shopify, Fly.io, OpenAI/Anthropic (`sk-...`), Telegram bot tokens, JWTs (`eyJ...`), and PEM/age private keys.
- **Headers, assignments & entropy guard**: `Bearer` / `Basic` / `token`, `Cookie`, `X-API-Key` / `Private-Token`, quoted/unquoted `*_PASSWORD=` / `*_SECRET=` / `*_API_KEY=` / `*_TOKEN=` assignments, plus a Shannon-entropy guard on long sensitive-key values.
- **Optional `gitleaks` second pass**: Automatically runs `gitleaks stdin` when `gitleaks` is available on `PATH`.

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
