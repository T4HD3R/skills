# Contributing to T4HD3R/skills

Thanks for helping improve these Agent Skills!

## Repository Layout

```text
skills/
  <skill-name>/
    SKILL.md          # Required frontmatter + concise workflow
    references/       # Optional deep-dive checklists / schemas
    scripts/          # Optional stdlib-only Python, Node, or POSIX bash helpers
scripts/
  validate_repo.py    # Repository structure, frontmatter, manifest & LF validator
tests/
  test_scripts.py     # Hermetic unit tests for bundled helper scripts
```

## Guidelines

1. **Keep skills harness-agnostic**: Never assume a single IDE, browser tool, or OS. Always provide graceful fallbacks or tool-neutral wording.
2. **Keep `SKILL.md` lean**: Put heavy checklists in `references/` and deterministic checks in `scripts/`.
3. **Stdlib-only helper scripts**: Python scripts must run on stock Python 3.9+ without `pip install`. JS browser scripts must require zero npm packages and pass `node --check`.
4. **Pure LF endings**: Shell scripts (`*.sh`) and source files must use LF (`\n`).
5. **English Conventional Commits**: Format commit subjects as `type(scope): concise description` (e.g., `fix(another-guy): handle empty codex event_msg`).

## Local Verification

Run before opening a PR:

```bash
python -B scripts/validate_repo.py
python -B -m unittest discover -s tests -v
node --check skills/polish-my-product/scripts/dom-ruler-audit.js
```

On Linux/macOS or Git Bash, also verify shell syntax:

```bash
bash -n skills/create-pull-request/scripts/rebase_preflight.sh
```
