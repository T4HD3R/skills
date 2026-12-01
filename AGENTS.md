# AGENTS.md — Repository Engineering Contract

This repository distributes public, harness-agnostic Agent Skills (`skills/<skill-name>/`). Every change must stay portable across Claude Code, Codex CLI, Cursor, OpenCode, Gemini CLI, and `npx skills`.

## Standards

1. **Agent Skills Spec Compliance (`skills/<name>/SKILL.md`)**:
   - `name` must be lowercase alphanumeric + hyphens (`<= 64` chars) and **exactly match** the directory name.
   - `description` must be clear, trigger-specific, non-overlapping, and `<= 1024` chars.
   - Include `license`, `compatibility`, and `metadata.author` / `metadata.version`.
   - Keep `SKILL.md` concise; move detailed references to `references/` and deterministic checks to `scripts/`.
2. **Ecosystem Manifest Consistency**:
   - Keep `skills.sh.json`, `.claude-plugin/marketplace.json`, `.claude-plugin/plugin.json`, `.codex-plugin/plugin.json`, `.agents/plugins/marketplace.json`, and root `plugin.json` in sync whenever skills or plugin names change.
3. **Zero Personal or Internal Coupling (Privacy Hygiene Gate)**:
   - Never hardcode personal hostnames, internal URLs, user home directories (`/Users/<name>`, `C:\Users\<name>`), live tokens, or real private session/project examples. `scripts/validate_repo.py` checks path and token hygiene mechanically.
   - Helper scripts must use Python 3.9+ stdlib only (no external pip dependencies), handle Windows/POSIX paths cleanly, and use UTF-8 explicitly.
4. **Line Endings & Hygiene**:
   - Enforce LF (`\n`) on all `.sh`, `.py`, `.js`, `.md`, `.json`, and `.yml` files.
   - Never commit `__pycache__/` or `*.pyc` artifacts; invoke Python with `python3 -B` (`PYTHONDONTWRITEBYTECODE=1`) locally.
5. **Commit & PR Discipline**:
   - Use **English Conventional Commits** (`feat(scope): ...`, `fix(scope): ...`, `docs: ...`, `test(ci): ...`, `chore(repo): ...`).

## Pre-Commit Verification

Run all checks locally from the repository root before committing or pushing:

```bash
python3 -B scripts/validate_repo.py
python3 -B -m unittest discover -s tests -v
node --check skills/polish-my-product/scripts/dom-ruler-audit.js
bash -n skills/create-pull-request/scripts/rebase_preflight.sh
```
