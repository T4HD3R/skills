# PR Writing Guide & Examples

Goal: **let a reviewer who was not in the room understand in 30 seconds what changed, why this approach was chosen, and how it was verified.**

Omit empty sections and never paste placeholder results as real checks. Match the repository's primary language.

---

## High-Signal PR vs Diff-Recap Noise

| Dimension | Avoid | Target |
| :--- | :--- | :--- |
| Opening | File-by-file list of helpers | **TL;DR (1–2 sentences)** on user/system outcome + linked issue |
| Context | "Refactored query logic" | Trigger scenario, user impact, and proven root cause |
| Approach | Line-by-line diff narration | Grouped by design decision: *why this path, what was rejected* |
| UI Changes | Text-only "layout looks better" | Compact **Before / After** screenshots across viewports/themes |
| Verification | Unit test count alone | Separates **live E2E/runtime checks** from **unit/static checks** and notes gaps |
| Reviewer Focus | "Please check edge cases" | 1–2 concrete tradeoffs or entry points; omit for simple PRs |

---

## Example 1: English — Performance / Bug Fix

Title: `perf(export): stream CSV rows to prevent OOM on large reports`

```markdown
**TL;DR**: Replaces in-memory CSV buffering with chunked streaming so 200k-row exports finish in ~2.4s under 60 MB RSS instead of crashing the worker with OOM. Fixes #318.

## Context & Root Cause
- Exporting reports larger than ~45k rows buffered every serialized row in a single array before writing the HTTP response, spiking worker memory past the 512 MB container limit.

## Approach & Tradeoffs
- **Async generator + backpressure**: Stream rows in 1,000-row keyset pages directly into `res.write`, pausing on `drain` instead of holding the full payload in memory.
- **Rejected background job queue**: Keeping exports synchronous over streaming HTTP avoids adding object-storage cleanup and polling UI for files that finish in under 3 seconds.

## Verification
- **Live E2E**: Started API + Postgres with a seeded 200k-row dataset; downloaded the CSV via `curl` and browser UI — response began streaming in 180ms, completed in 2.4s with peak RSS 58 MB and matching row count.
- **Automated**: `npm test -- export.stream.test.ts` (12/12 passed, covering client disconnect cleanup, UTF-8 BOM, and quoted commas), `typecheck`, and `lint` passed.

## Reviewer Focus
- `src/export/stream-csv.ts` (`streamReportRows`): confirm `AbortController` teardown cancels the active DB cursor when a client closes the tab mid-download.
```

---

## Example 2: English — Feature with UI & Migration

Title: `feat(webhooks): add pluggable signature verifier and delivery log view`

```markdown
**TL;DR**: Adds a provider-agnostic webhook signature verifier interface and an admin delivery log view so failed webhook events can be inspected and replayed without DB access. Closes #409.

## Approach
- Route handlers delegate HMAC verification to a `WebhookVerifier` interface rather than calling a single vendor SDK inline.
- Delivery attempts are recorded idempotently on `(endpoint_id, event_id)` inside one transaction so retries never double-process events.

## Visual Changes
| Surface | Before | After |
| :--- | :--- | :--- |
| Webhook Delivery Table | Raw JSON toast on failure | Tabular status log with filterable status codes and replay drawer |

## Migration & Rollback
- Adds additive table `webhook_deliveries` (`migrations/0021_webhook_deliveries.sql`). No destructive schema changes; rollback reverts the route flag without dropping rows.

## Verification
- **Live E2E**: Sent signed, invalid-signature, and duplicate webhook payloads to the running server and verified table rendering + replay flow in Playwright at `1440px` and `390px`.
- **Automated**: Unit and integration tests for HMAC rejection, idempotent replay, and pagination passed; `typecheck` and production build green.
```

---

## Example 3: Chinese — Small Bugfix (Keep It Short)

标题：`fix(cli): 修正相对路径配置在子目录下读取失败的问题`

```markdown
**一句话意图**：修复在仓库子目录运行 CLI 时相对 `--config` 路径被错误拼到仓库根目录、导致提示配置文件不存在的问题。Fixes #64。

改用当前工作目录解析用户传入的相对路径，仅在未传 `--config` 时向上查找仓库根目录默认配置。

**验证**：在临时仓库的子目录实测 `--config ./custom.json` 与默认向上查找均按预期生效；新增单测与 `lint` 全部通过。
```

---

## Conflict Report Format (When `rebase_preflight.sh` Exits `2`)

Never dump raw `<<<<<<<` markers or bare SHAs. Report readable commits and choices:

```text
Rebase preflight: 2 files conflict against origin/main (current branch untouched).

1. src/routes/webhooks.ts (both modified)
   - Ours: feat(webhooks): enforce idempotent event key (alice, 2026-11-28)
   - Base: refactor(api): extract signature middleware (bob, 2026-11-27)
   Options:
   - Adapt our idempotency check inside the shared signature middleware (recommended).
   - Keep our inline route check and bypass the shared middleware (duplicates validation).

2. web/src/components/FilterTabs.tsx (both modified)
   - Ours: fix(ui): lock tab stage height to prevent layout jump (alice, 2026-11-28)
   - Base: chore(ui): migrate tab primitives (carol, 2026-11-27)
   Options:
   - Reapply our fixed-height stage styles onto the migrated tab primitive.
   - Defer the height fix to a follow-up PR.

Reply with your choice for each file before I run the rebase.
```

---

## Tiered Review Triage Example (Stop-Loss Format)

Summarize review rounds (from human reviewers or automated review bots) in a compact table instead of blindly applying every nitpick:

| Finding | Bucket | Action & Rationale |
| :--- | :--- | :--- |
| Lockfile out of sync after removing unused dependency | `P0 — Must Fix` | Regenerated lockfile and verified frozen install (`pnpm install --frozen-lockfile`) |
| Missing null check inside already-validated internal helper | `P2 — Decline` | Boundary parser guarantees non-null input; repeating checks obscures the invariant |
| Second round flagging edge cases on fallback heuristic | `Stop-Loss` | Removed heuristic branch by normalizing input shape at the API boundary |
