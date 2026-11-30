**TL;DR**: <1–2 sentences describing what changed and why.>

## Context & Rationale
- <Why is this change needed? Include linked issue such as `Fixes #...` if applicable.>

## Changes
- <Key design choices, updated skill workflows, or script behavior changes.>

## Verification
- [ ] `python3 -B scripts/validate_repo.py`
- [ ] `python3 -B -m unittest discover -s tests -v`
- [ ] `node --check skills/polish-my-product/scripts/dom-ruler-audit.js`
- [ ] `bash -n skills/create-pull-request/scripts/rebase_preflight.sh`
- [ ] Real-agent or live harness trial (describe exact harness & prompt tested, if applicable)
