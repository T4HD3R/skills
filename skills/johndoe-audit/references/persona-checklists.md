# John Doe Persona Checklists & Trust-Killer Reference

Use these walkthroughs during Phase 1 (`johndoe-audit`) to test as an impatient, zero-context stranger. Never look at source code while running them.

---

## 1. Web App / SaaS Walkthrough

1. **Cold Arrival (`0:00 – 0:15`)**
   - Open the landing URL with no cookies or prior instructions.
   - Check above-the-fold clarity: Can you explain the product in 8 words without scrolling?
   - Spot template giveaways: generic eyebrow slogans, self-evident micro-copy (*"Click tabs below to explore"*), decorative fake metrics, or popups blocking the headline.
2. **Core Free Flow (`0:15 – 1:00`)**
   - Click the main CTA or try one non-sample, real-world input.
   - Try one invalid input (`!!!`, blank submit, malformed URL). Does it fail cleanly in place or hang?
   - Watch waiting states: Does a spinner stall > 5s with no feedback, or flash fabricated numbers?
3. **Trust & Consistency Sweep (`1:00 – 1:30`)**
   - Click from homepage cards -> detail view -> pricing/calculator. Do numbers or estimates for the *same* item contradict each other across views?
   - Check auth/paywall gates: Are limits stated upfront, or do you hit an unexpected broken redirect?
   - Resize to mobile (`390x844`): Does any card, table, modal, or sticky bar clip, overlap, or scroll sideways?

---

## 2. OSS Repo / CLI Walkthrough

1. **README Cold Read (`0:00 – 0:20`)**
   - Read ONLY `README.md` top-to-bottom as a busy engineer who wants to try the tool in under 2 minutes.
   - Flag missing prerequisites, unclear env vars, broken links, or bloated pitches hiding what the tool outputs.
2. **Clean-Room Install (`0:20 – 0:45`)**
   - Move to an empty temp directory completely outside the repo.
   - Run the exact Quickstart command from the README verbatim.
   - **Package Squat Check**: Verify what was actually installed (`--version` / `--help` banner, package metadata). If `npx <tool>` pulls an unrelated package, mark **Instant Drop-Off / Security Blocker**.
3. **Real External Repo Trial (`0:45 – 1:30`)**
   - Run the CLI against 2–3 real, unedited external projects or realistic messy files (never the author's curated `fixtures/`).
   - Check:
     - Did it crash on standard layouts (monorepos, nested subdirectories, non-ASCII text)?
     - Are most strict errors false positives?
     - Do error messages tell a newcomer how to fix the issue?

---

## 3. Common Drop-Off Triggers

| Category | What the User Sees | Why They Leave |
| :--- | :--- | :--- |
| **Fake Data Disguised as Real** | Enters a real query and gets plausible-looking wrong numbers with no warning | Immediate credibility loss |
| **Cross-Page Math Contradiction** | Same example shows `89%` on card A and `82.1%` on detail page B | Feels buggy and unverified |
| **Install Command Hits Wrong Package** | Runs README `npx foo` and executes an unrelated package | Immediate distrust |
| **False-Positive Flood** | Runs a linter/checker on a clean project and gets buried in noise | Uninstalls within a minute |
| **Dead Button / Infinite Spinner** | Submits form and nothing visible happens | Assumes site is broken |
| **Wall Before Value** | Forced signup or cookie maze before seeing any proof of value | Closes tab immediately |
| **Mobile Layout Overflow** | Opens link on phone and cards spill off-screen or trap scroll | Feels unfinished |
| **Mock-Only "Passing" App** | Preset demo button works, but real input returns canned fixtures or hangs | Breaks on first real use |

---

## 4. Target Tone for Phase 1 Report

> **10-Second First Impression**: Looks like a site-speed checker, though the hero subtitle repeats the three feature cards underneath. Clean visual first read.
>
> **Chronological Friction Log**:
> - `0:00` Opened landing page at `390x844`. Top badge wraps and pushes the primary CTA slightly past the right viewport edge. (*Annoyed*)
> - `0:22` Skipped the preset button and entered `https://example.org`. Page printed a detailed Lighthouse breakdown (`94/100`, `0.8s LCP`) in 50ms with no network fetch and no "demo data" label. (*Lost Trust*)
> - `0:48` Opened the sample comparison tab — the same benchmark URL shows `94` on the card and `81` on the detail chart. (*Quit*)
>
> **Exact Drop-Off Point**: `0:22`, when a live URL returned fabricated metrics disguised as a real scan.
>
> **Verdict Card**: **No** — I would not star or share this while real inputs silently return fake numbers and cross-page scores contradict each other.
