# Changelog

## 1.3.1

- DOM ruler reports a plain-language `overflowReason` when the document is wider than the viewport but no element border box crosses the edge, and it drops child boxes dragged along by an overflowing parent.
- README quickstart uses `examples/quickstart/inbox-before.html` (4px icon-axis drift, non-concentric radii, 390px overflow) and `inbox-after.html` (passes).
- Safeguards diagram shows `.git/another-guy/branches/$BRANCH_SLUG-$HASH.md`. Image and demo sources live in `dev/media/` and are not part of the skill packages.
- Skill docs use `$SKILL_DIR` (and `$PLACEHOLDERS`) so skills.sh does not render those paths as empty.

## 1.3.0

- Branch-isolated another-guy relays, DOM ruler overflow causes, managed PR body markers, and the ship-it worktree guard.
