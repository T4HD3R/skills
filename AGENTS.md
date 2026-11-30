# AGENTS.md — Repository Engineering Contract

This repository distributes public, harness-agnostic Agent Skills (`skills/<skill-name>/`). Every change must keep the repository portable across Claude Code, Codex CLI, Antigravity, Cursor, OpenCode, and `npx skills`.

## Non-Negotiable Standards

1. **Agent Skills Spec Compliance (`skills/<name>/SKILL.md`)**:
   - `name` must be lowercase alphanumeric + hyphens (`<= 64` chars) and **exactly match** the directory name.
   - `description` must be clear, trigger-rich, and `<= 1024` chars.
   - Include `license`, `compatibility`, and `metadata.author` / `metadata.version`.
   - Keep `SKILL.md` concise; move bulky manuals to `references/` and deterministic tooling to `scripts/`.
2. **Ecosystem Manifest Consistency**:
   - Keep `skills.sh.json`, `.claude-plugin/marketplace.json`, `.claude-plugin/plugin.json`, `.codex-plugin/plugin.json`, `.agents/plugins/marketplace.json`, and root `plugin.json` in sync whenever skills are added, renamed, or removed.
3. **Zero Personal or Internal Coupling (Privacy Hygiene Gate)**:
   - Never hardcode personal hostnames, internal URLs, user home directories (`/Users/<name>`, `C:\Users\<name>`), tokens, or proprietary tool-only assumptions. `scripts/validate_repo.py` enforces this mechanically.
   - Helper scripts must use Python 3.9+ stdlib only (no external pip dependencies), handle Windows/POSIX temp paths cleanly (`tempfile.gettempdir()`), and use UTF-8 explicitly.
4. **Line Endings & Hygiene**:
   - Enforce LF (`\n`) on all `.sh`, `.py`, `.js`, `.md`, `.json`, and `.yml` files.
   - Never commit `__pycache__/` or `*.pyc` artifacts; invoke Python with `-B` (`PYTHONDONTWRITEBYTECODE=1`) during local runs.
5. **Commit & PR Discipline**:
   - Use **English Conventional Commits** (`feat(scope): ...`, `fix(scope): ...`, `docs: ...`, `test(ci): ...`, `chore(repo): ...`).

## Mandatory Pre-Commit Verification

Run all checks locally from the repository root before committing or pushing:

```bash
python -B scripts/validate_repo.py
python -B -m unittest discover -s tests -v
node --check skills/polish-my-product/scripts/dom-ruler-audit.js
```
