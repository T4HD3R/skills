# John Doe Persona Checklists & Trust-Killer Reference

Use these scripts during Phase 1 (`johndoe-audit`) to simulate an impatient, zero-context stranger. Never look at source code while running them.

---

## 1. Web App / SaaS Walkthrough Script

1. **Cold Arrival (`0:00 – 0:15`)**
   - Open the landing URL with no pre-filled cookies or prior instructions.
   - Check above-the-fold clarity: Can you explain the product in 8 words without scrolling?
   - Spot "vibe-coded" giveaways: generic eyebrow slogans, self-explanatory micro-copy (*"Click tabs below to explore"*), decorative fake metrics, or jarring popups before you even read a headline.
2. **Core Free Flow (`0:15 – 1:00`)**
   - Click the main CTA or try one non-sample, real-world input.
   - Try one clearly invalid input (`!!!`, blank submit, malformed URL). Does it fail gracefully in place or silently freeze/hang?
   - Watch waiting states: Does a spinner hang > 5s with no feedback, or flash fake numbers?
3. **Trust & Consistency Sweep (`1:00 – 1:30`)**
   - Click from homepage cards -> sample/detail view -> pricing/calculator. Do numbers, percentages, or currency estimates for the *same* example contradict each other across pages?
   - Check pricing/auth gates: Are paywalls clear, or do you hit a broken login wall / mystery redirect?
   - Resize to mobile (`390x844`): Does any card, table, modal, or sticky bar clip, overlap, or scroll sideways?

---

## 2. OSS Repo / CLI Walkthrough Script

1. **README Cold Read (`0:00 – 0:20`)**
   - Read ONLY `README.md` top-to-bottom as a busy engineer who wants to try the tool in under 2 minutes.
   - Look for missing prerequisites, ambiguous env vars, broken links, or bloated buzzword pitches that hide what the tool actually outputs.
2. **Clean-Room Install (`0:20 – 0:45`)**
   - Move to an empty temp directory completely outside the repo.
   - Run the exact Quickstart install/exec snippet from the README.
   - **Package Hijack / Squat Check**: Inspect what was actually installed (`package.json`, binary `--version` / `--help` banner, package owner). If `npx <tool>` pulls someone else's unrelated package, mark **Instant Rage-Quit / Security Blocker**.
3. **Real External Repo Trial (`0:45 – 1:30`)**
   - Run the CLI against 2–3 real, unedited external projects or realistic messy files (never the author's curated `examples/` or `fixtures/`).
   - Judge like a stranger:
     - Did it crash on normal project conventions (monorepos, CSS modules, custom configs)?
     - Are 80% of its strict errors actually false positives?
     - If it says *"error"*, does it tell you clearly what to fix?

---

## 3. Instant Rage-Quit Triggers (Hall of Shame)

| Category | What John Doe Experiences | Why He Closes the Tab |
| :--- | :--- | :--- |
| **Fake Data Disguised as Real** | Searches a famous real entity and gets plausible-looking wrong stats with no warning | Instant credibility death — assumes the whole product is a scam |
| **Cross-Page Math Contradiction** | Same example says `89%` on card A and `82.1%` on detail page B | Feels careless and buggy |
| **Install Command Hits Wrong Package** | Follows README `npx foo` and runs a stranger's unrelated tool | Immediate distrust and security panic |
| **90% False Positives Out of the Box** | Runs linter/analyzer on a clean standard project and gets flooded with errors | Uninstalls within 60 seconds |
| **Silent Dead Button / Infinite Spinner** | Submits form or clicks CTA and nothing visible happens (or spinner hangs) | Assumes site is dead/broken |
| **Hostile Wall Before Value** | Forced signup/cookie maze/pricing wall before seeing one ounce of proof | Leaves immediately for a competitor |
| **Mobile Layout Explosion** | Opens link from X on mobile and cards spill off-screen or trap scroll | Looks unfinished |
| **Mock-Only "Passing" App** | Demo button works, but real URL/account query returns canned fixture or silently hangs | Fails immediately on first real-world use |

---

## 4. Voice Example (Target Tone for Phase 1 Report)

> **10-Second Gut Check**: Looks like a creator audit tool, though the hero subtext repeats what the cards already show. Design looks credible at first glance.
>
> **Friction Log**:
> - `0:00` Opened landing page on mobile (`390x844`). Sample score pill wraps awkwardly and pushes the rating off the right edge. (*Annoyed*)
> - `0:22` Typed `@natgeo` into the free check box instead of clicking a preset sample. Output claims `128,400 followers` and `2.75% engagement` — obviously bogus for National Geographic, with zero "demo/estimated" warning. (*Lost Trust*)
> - `0:48` Clicked the `@mattdavella` sample card (`89% score`), then checked the comparison calculator (`82.1% score` for the same handle). Which one is real? (*Rage-Quit*)
>
> **Exact Abandonment Point**: `0:22` when fake stats showed up looking like live verified numbers.
>
> **Brutal Verdict Card**: **Hard No** — I would never pay or share this on X while it fabricates confident numbers and contradicts its own sample data.
