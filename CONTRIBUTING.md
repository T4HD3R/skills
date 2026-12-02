# Contributing to T4HD3R/skills

Thanks for helping improve these Agent Skills!

## Repository Layout

```text
assets/               # README illustrations and assets/demo/ recordings
examples/quickstart/  # Sample inbox page used by the README quickstart
dev/media/            # HTML/SVG sources and render scripts (not a skill package)
CHANGELOG.md          # Lockstep version history
skills/
  <skill-name>/
    SKILL.md          # Required frontmatter + concise workflow
    references/       # Optional checklists / templates
    scripts/          # Optional stdlib-only Python, Node, or POSIX bash helpers
scripts/
  validate_repo.py    # Structure, frontmatter, manifest, privacy & LF validator
tests/
  test_scripts.py     # Hermetic unit tests for bundled helper scripts
```

## Guidelines

1. **Keep skills harness-agnostic**: Never assume a single IDE, browser tool, review bot, or OS.
2. **Keep `SKILL.md` lean**: Move heavy checklists to `references/` and deterministic checks to `scripts/`.
3. **Stdlib-only helper scripts**: Python scripts must run on stock Python 3.9+ without `pip install`. JS browser scripts must require zero npm packages and pass `node --check`.
4. **Pure LF endings**: Shell scripts (`*.sh`) and source files must use LF (`\n`).
5. **English Conventional Commits**: Format commit subjects as `type(scope): concise description` (e.g., `fix(another-guy): resolve relative --cwd paths`).

## Local Verification

Run before opening a PR:

```bash
python3 -B scripts/validate_repo.py
python3 -B -m unittest discover -s tests -v
node --check skills/polish-my-product/scripts/dom-ruler-audit.js
bash -n skills/create-pull-request/scripts/rebase_preflight.sh
```
