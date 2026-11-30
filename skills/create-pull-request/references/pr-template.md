# PR Writing Best Practices & Examples

Goal: **let a teammate who was not in the room understand in 30 seconds what this PR changes, why this approach was chosen, and how it was proven to work.**

Do not pad empty sections, and never copy placeholder results as real verification. Match the repository's primary language (English for English/OSS repos, Chinese for Chinese team repos).

---

## High-Signal PR vs Diff-Recap Noise

| Dimension | Noise (Avoid) | High-Signal Engineering PR (Target) |
| :--- | :--- | :--- |
| Opening | Lists 5 modified files and internal helpers | **TL;DR (1–2 sentences)** stating user/system outcome and linked issue |
| Motivation | "Refactored logic and improved query" | Exact trigger scenario, user impact, and verified root cause |
| Approach | Walks line-by-line through the diff | Groups by design decision: *why this path, what was rejected, what stays protected* |
| UI Changes | Text-only claim that layout looks better | Compact **Before / After** screenshot table across affected viewports/themes |
| Verification | "All unit tests pass (140/140)" alone | Separates **live E2E/browser/runtime checks** from **unit/static checks** and states gaps |
| Reviewer Focus | "Please check edge cases and compatibility" | 1–2 concrete design tradeoffs or entry points; omit altogether for simple PRs |

---

## Example 1: English — Complex Bug / Performance Fix

Title: `perf(analytics): eliminate ledger load stall and fix 10k row truncation`

```markdown
**TL;DR**: Eliminates the 6-minute load freeze and 10,000-account truncation on the enterprise ledger view, bringing initial render under 1 second and table pagination to sub-50ms. Fixes #412.

## Context & Root Cause
1. **10,000-row cap**: Legacy single-volume snapshots held only 10,000 accounts while newer daily partitions contain all 56,600+ rows. When both directories existed, the reader stopped as soon as it saw the legacy file.
2. **Load freeze**: Curve aggregation filtered 1.36M rows per account inside a loop ($O(N^2)$) and re-read Parquet files on every sort/page change, saturating the API event loop.

## Approach & Key Tradeoffs
- **Merge daily partitions first, backfill gaps from legacy snapshots**: Producers guarantee complete daily partitions once written, so reading daily partitions first and falling back to legacy snapshots only for unmigrated dates avoids brittle cutoff-date heuristics.
- **Single-pass index + bounded 2-day LRU snapshot**: Build an account index in one pass and cache the most recent two versioned day snapshots in compact typed arrays, invalidating on source file mtime/version.

## Verification
- **Live E2E**: Booted API + web UI against anonymized staging snapshots and verified in headless browser: dashboard and ledger load in < 1s with all `56,635` accounts visible; switching historical dates, sorting, and opening account drawers stay responsive with zero console errors.
- **Automated**: `pnpm --filter @app/api test` (160/160 passed, covering overlapping partition deduplication, empty-partition fallback, and cold-cache concurrency), `typecheck`, and `lint` passed.

## Reviewer Focus
- `packages/storage/partition-reader.ts` (`resolveEffectivePartitions`): verify that prioritizing complete daily partitions over legacy snapshots matches current ingestion guarantees.
```

---

## Example 2: English — UI Feature with Migration & Visual Proof

Title: `feat(billing): support provider-agnostic checkout adapters and custom domain webhooks`

```markdown
**TL;DR**: Introduces a payment-provider adapter boundary so workspaces can route checkout and webhook verification through the new billing provider without touching core entitlement logic. Closes #518.

## User Flow & Architecture
- Checkout creation and webhook verification now run through a `BillingProvider` interface instead of calling provider-specific SDKs directly from route handlers.
- Entitlement grants remain idempotent on `(provider, event_id)` inside a single database transaction so webhook retries cannot double-credit quotas.

## Visual Changes
| Surface | Before | After |
| :--- | :--- | :--- |
| Pricing CTA & Checkout Sheet | Provider-branded modal with layout jump on billing toggle | Fixed-height billing toggle; unified checkout sheet aligned to design tokens |

## Migration & Configuration
- Requires `BILLING_PROVIDER=creem` and `CREEM_WEBHOOK_SECRET` in production env; existing `STRIPE_*` keys remain supported when `BILLING_PROVIDER=stripe`.
- **Rollback**: Flip `BILLING_PROVIDER` back to `stripe` with no destructive schema changes (`0014_billing_events.sql` is additive).

## Verification
- **Live E2E**: Verified full test-mode checkout, webhook replay, and entitlement grant via provider CLI + real browser flow across desktop (`1440px`) and mobile (`390px`) viewports.
- **Automated**: Unit/integration tests for webhook signature rejection, idempotent replay, and adapter selection passed; `typecheck`, `lint`, and production build green.
```

---

## Example 3: Chinese — Small Bugfix (Keep It Concise)

标题：`fix(desktop): 重启后保留配色和布局设置`

```markdown
**一句话意图**：修复桌面端每次重启随机换端口导致前端把用户设置当成不同来源、重启后配色与布局重置的问题。Fixes #89。

固定本地前端服务监听地址（后端 API 仍保持动态端口）。首次升级后需重新设置一次偏好，之后重启均可稳定保留；无需迁移旧端口残留配置。

**验证**：在完整打包的桌面端修改主题与侧栏布局并重启两次，通过桌面端自动化验证设置持久保留；协议层集成测试与 `typecheck` 通过。
```

---

## Conflict Report Format (When `rebase_preflight.sh` Exits `2`)

Never dump raw `<<<<<<<` conflict markers or bare commit SHAs. Report human-readable context and options:

```text
Rebase preflight: 2 files conflict against origin/main (current branch untouched).

1. apps/api/src/routes/webhooks.ts (both sides modified)
   - Ours: feat(billing): enforce idempotent event key (alice, 2026-11-28)
   - Base: refactor(api): extract webhook signature middleware (bob, 2026-11-27)
   Options:
   - Adapt our idempotency check inside the new signature middleware (recommended; preserves shared validation).
   - Keep our inline route check and bypass the shared middleware (reintroduces duplicate verification).

2. apps/web/src/components/BillingToggle.tsx (both sides modified)
   - Ours: fix(ui): lock tab container height to stop hero jump (alice, 2026-11-28)
   - Base: chore(ui): migrate toggle primitives (carol, 2026-11-27)
   Options:
   - Reapply our fixed-height container props onto the migrated toggle primitive.
   - Defer UI height fix to a follow-up PR.

Reply with your preferred resolution for each file before I start the rebase.
```

---

## Tiered PR Agent Triage Disposition Example (Stop-Loss Format)

Use a compact table when summarizing bot review rounds instead of blindly fixing every suggestion:

| Finding | Bucket | Action & Rationale |
| :--- | :--- | :--- |
| Missing lockfile update after removing root dependency | `P0 — Must Fix` | Regenerated `pnpm-lock.yaml` and verified `pnpm install --frozen-lockfile` |
| Missing null guard on already-validated internal helper | `P2 — Decline` | Upstream parser enforces non-null type; adding redundant guard obscures invariant |
| Second round nitpicking fallback branch heuristic | `Circuit-Breaker` | Removed heuristic branch by normalizing input shape at the boundary |
