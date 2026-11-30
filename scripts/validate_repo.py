#!/usr/bin/env python3
"""Validate Agent Skills repository structure, frontmatter, manifests, and LF line endings.

Zero external dependencies (Python 3.9+ stdlib only).
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

NAME_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")
SKILL_DIR_REF_RE = re.compile(r"<skill-dir>/([A-Za-z0-9._-]+/[A-Za-z0-9._/-]+)")
MD_REL_LINK_RE = re.compile(r"\[[^\]]+\]\(\./([^)#\s]+)")


def _configure_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            reconfigure(encoding="utf-8", errors="replace")


def parse_frontmatter(text: str, rel_path: str, errors: list[str]) -> dict[str, Any]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        errors.append(f"{rel_path}: missing opening YAML frontmatter '---'.")
        return {}
    end_idx = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break
    if end_idx is None:
        errors.append(f"{rel_path}: missing closing YAML frontmatter '---'.")
        return {}

    fm_lines = lines[1:end_idx]
    data: dict[str, Any] = {}
    i = 0
    while i < len(fm_lines):
        raw = fm_lines[i]
        if not raw.strip() or raw.lstrip().startswith("#"):
            i += 1
            continue
        if "\t" in raw[: len(raw) - len(raw.lstrip(" \t"))]:
            errors.append(f"{rel_path}: tab indentation in frontmatter line {i + 2}.")
            i += 1
            continue
        if raw.startswith(" "):
            errors.append(f"{rel_path}: unexpected top-level indentation at line {i + 2}: {raw}")
            i += 1
            continue
        if ":" not in raw:
            errors.append(f"{rel_path}: invalid YAML line {i + 2}: {raw}")
            i += 1
            continue

        key, rest = raw.split(":", 1)
        key = key.strip()
        val = rest.strip()

        if val in (">-", ">", "|", "|-"):
            block_lines: list[str] = []
            i += 1
            while i < len(fm_lines):
                nxt = fm_lines[i]
                if not nxt.strip():
                    block_lines.append("")
                    i += 1
                    continue
                if nxt.startswith((" ", "\t")):
                    if "\t" in nxt[: len(nxt) - len(nxt.lstrip(" \t"))]:
                        errors.append(f"{rel_path}: tab indentation at line {i + 2}.")
                    block_lines.append(nxt.strip())
                    i += 1
                else:
                    break
            joiner = "\n" if val.startswith("|") else " "
            data[key] = joiner.join(part for part in block_lines if part).strip()
            continue

        if val == "":
            nested: dict[str, str] = {}
            i += 1
            while i < len(fm_lines):
                nxt = fm_lines[i]
                if not nxt.strip():
                    i += 1
                    continue
                if nxt.startswith((" ", "\t")):
                    if "\t" in nxt[: len(nxt) - len(nxt.lstrip(" \t"))]:
                        errors.append(f"{rel_path}: tab indentation at line {i + 2}.")
                    stripped = nxt.strip()
                    if ":" in stripped:
                        nk, nv = stripped.split(":", 1)
                        nested[nk.strip()] = nv.strip().strip("\"'")
                    else:
                        errors.append(f"{rel_path}: invalid nested YAML at line {i + 2}: {nxt}")
                    i += 1
                else:
                    break
            data[key] = nested
            continue

        data[key] = val.strip("\"'")
        i += 1

    return data


def validate_repo(repo_root: Path) -> list[str]:
    errors: list[str] = []
    skills_dir = repo_root / "skills"
    if not skills_dir.is_dir():
        return ["Missing required top-level 'skills/' directory."]

    skill_dirs = sorted([p for p in skills_dir.iterdir() if p.is_dir() and not p.name.startswith(".")])
    if not skill_dirs:
        return ["No skill subdirectories found under 'skills/'."]

    discovered_names: set[str] = set()

    for sdir in skill_dirs:
        name = sdir.name
        discovered_names.add(name)
        skill_md = sdir / "SKILL.md"
        if not skill_md.is_file():
            errors.append(f"skills/{name}: missing SKILL.md.")
            continue

        text = skill_md.read_text(encoding="utf-8")
        fm = parse_frontmatter(text, f"skills/{name}/SKILL.md", errors)

        fm_name = fm.get("name", "")
        if not fm_name:
            errors.append(f"skills/{name}/SKILL.md: missing frontmatter 'name'.")
        else:
            if fm_name != name:
                errors.append(f"skills/{name}/SKILL.md: frontmatter name '{fm_name}' != folder '{name}'.")
            if not NAME_RE.fullmatch(fm_name) or len(fm_name) > 64:
                errors.append(f"skills/{name}/SKILL.md: invalid slug or >64 chars: '{fm_name}'.")

        desc = str(fm.get("description", "")).strip()
        if not desc:
            errors.append(f"skills/{name}/SKILL.md: missing frontmatter 'description'.")
        elif len(desc) > 1024:
            errors.append(f"skills/{name}/SKILL.md: description exceeds 1024 chars ({len(desc)}).")

        if not str(fm.get("license", "")).strip():
            errors.append(f"skills/{name}/SKILL.md: missing frontmatter 'license'.")

        meta = fm.get("metadata")
        if not isinstance(meta, dict) or not meta.get("author") or not meta.get("version"):
            errors.append(f"skills/{name}/SKILL.md: metadata.author and metadata.version are required.")

        # Validate relative references inside SKILL.md
        for ref in SKILL_DIR_REF_RE.findall(text):
            if ref.endswith("/"):
                continue
            target = sdir / ref
            if not target.exists():
                errors.append(f"skills/{name}/SKILL.md: broken <skill-dir> reference '{ref}'.")
        for ref in MD_REL_LINK_RE.findall(text):
            if ref.endswith("/"):
                continue
            target = sdir / ref
            if not target.exists():
                errors.append(f"skills/{name}/SKILL.md: broken relative link './{ref}'.")

    # Ensure no Python bytecode is tracked in git (falling back to disk check outside git)
    if (repo_root / ".git").exists():
        tracked = subprocess.run(
            ["git", "-C", str(repo_root), "ls-files", "-z"],
            capture_output=True,
        )
        if tracked.returncode == 0:
            for raw_path in tracked.stdout.split(b"\x00"):
                if not raw_path:
                    continue
                rel = raw_path.decode("utf-8", errors="replace")
                if "__pycache__" in rel.split("/") or rel.endswith((".pyc", ".pyo")):
                    errors.append(f"{rel}: compiled bytecode must not be tracked in git.")
    else:
        for pyc in skills_dir.rglob("*.py[co]"):
            errors.append(f"{pyc.relative_to(repo_root)}: compiled bytecode must not exist in skills/.")

    # Validate *.sh pure LF line endings
    for sh_file in repo_root.rglob("*.sh"):
        if ".git" in sh_file.parts:
            continue
        if b"\r\n" in sh_file.read_bytes():
            errors.append(f"{sh_file.relative_to(repo_root)}: contains CRLF; expected LF.")

    # Validate skills.sh.json
    skills_sh = repo_root / "skills.sh.json"
    if not skills_sh.is_file():
        errors.append("Missing skills.sh.json at repo root.")
    else:
        try:
            data = json.loads(skills_sh.read_text(encoding="utf-8"))
            if not data.get("$schema"):
                errors.append("skills.sh.json: missing '$schema'.")
            groupings = data.get("groupings")
            if not isinstance(groupings, list) or not groupings:
                errors.append("skills.sh.json: 'groupings' must be a non-empty list.")
            else:
                listed: set[str] = set()
                for grp in groupings:
                    for s in grp.get("skills") or []:
                        listed.add(s)
                        if s not in discovered_names:
                            errors.append(f"skills.sh.json: unknown skill '{s}' not found under skills/.")
                for missing in sorted(discovered_names - listed):
                    errors.append(f"skills.sh.json: skill '{missing}' is not assigned to any grouping.")
        except Exception as exc:
            errors.append(f"skills.sh.json: invalid JSON ({exc}).")

    # Validate Claude Code & Antigravity manifests
    for rel, required in [
        (".claude-plugin/marketplace.json", ("name", "plugins")),
        (".claude-plugin/plugin.json", ("name", "skills")),
        ("plugin.json", ("name",)),
    ]:
        fp = repo_root / rel
        if not fp.is_file():
            errors.append(f"Missing required manifest: {rel}")
            continue
        try:
            obj = json.loads(fp.read_text(encoding="utf-8"))
            for key in required:
                if not obj.get(key):
                    errors.append(f"{rel}: missing required key '{key}'.")
            if rel == ".claude-plugin/plugin.json" and obj.get("skills"):
                target = (repo_root / obj["skills"]).resolve()
                if not target.is_dir():
                    errors.append(f"{rel}: 'skills' target '{obj['skills']}' does not exist.")
        except Exception as exc:
            errors.append(f"{rel}: invalid JSON ({exc}).")

    return errors


def main() -> int:
    _configure_stdio()
    repo_root = Path(__file__).resolve().parent.parent
    errors = validate_repo(repo_root)
    if errors:
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        print(f"FAIL: {len(errors)} validation error(s).", file=sys.stderr)
        return 1

    skill_count = len([p for p in (repo_root / "skills").iterdir() if p.is_dir()])
    print(f"OK: validated {skill_count} skills, 4 ecosystem manifests, and LF line endings.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
