#!/usr/bin/env python3
"""Validate Agent Skills repository structure, frontmatter, manifests, privacy hygiene, and LF line endings.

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
MD_REL_LINK_RE = re.compile(r"!?\[[^\]]*\]\(\./([^)#\s]+)")
HTML_REL_SRC_RE = re.compile(r"""(?:src|srcset)=["'](?:\./)?(assets/[^"'\s?#]+)["']""")

SCAN_EXTS = {".md", ".py", ".js", ".sh", ".json", ".yml", ".yaml", ".txt"}
LF_EXTS = {".sh", ".py", ".js", ".md", ".json", ".yml", ".yaml"}
ALLOWED_HOME_PLACEHOLDERS = {"you", "yourname", "your-name", "your_name", "user", "username", "example", "runner", "ci"}
HOME_PATH_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"(?<![A-Za-z0-9_])/(?:Users|home)/([A-Za-z0-9._-]+)/"), "hardcoded OS user home path"),
    (re.compile(r"\b[A-Za-z]:\\+Users\\+([A-Za-z0-9._-]+)\\+"), "hardcoded Windows user home path"),
]
TOKEN_LEAK_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\b(?:AKIA|ASIA|ABIA|ACCA)[0-9A-Z]{16}\b"), "unredacted AWS access key literal"),
    (re.compile(r"\b(?:xox[baprs]|xapp)-[0-9A-Za-z-]{10,}\b"), "unredacted Slack token literal"),
    (re.compile(r"\b(?:sk|rk|pk)_(?:live|test)_[0-9A-Za-z]{16,}\b"), "unredacted Stripe key literal"),
    (re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b"), "unredacted Google API key literal"),
    (re.compile(r"\bsk-(?:proj-|ant-|live-|test-)?[A-Za-z0-9_-]{20,}\b"), "unredacted API key literal"),
    (re.compile(r"\b(?:gh[pousr])_[A-Za-z0-9]{20,}\b"), "unredacted GitHub token literal"),
    (re.compile(r"\bgithub_pat_[A-Za-z0-9_]{22,}\b"), "unredacted GitHub PAT literal"),
    (re.compile(r"\b\d{8,11}:AA[A-Za-z0-9_-]{28,}\b"), "unredacted bot token literal"),
    (re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b"), "unredacted JWT literal"),
    (re.compile(r"\bBearer\s+[A-Za-z0-9._~+/=-]{24,}"), "unredacted Bearer credential literal"),
]
PRIVACY_EXEMPT_REL_PATHS = {"tests/test_scripts.py"}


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


def scan_privacy_hygiene(repo_root: Path, errors: list[str]) -> None:
    """Reject accidental leaks of local user paths or live token literals."""
    for path in sorted(repo_root.rglob("*")):
        if not path.is_file():
            continue
        if ".git" in path.parts or "__pycache__" in path.parts:
            continue
        if path.suffix.lower() not in SCAN_EXTS:
            continue
        rel = path.relative_to(repo_root).as_posix()
        if rel in PRIVACY_EXEMPT_REL_PATHS:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue

        for lineno, line in enumerate(text.splitlines(), start=1):
            for rx, label in HOME_PATH_PATTERNS:
                for match in rx.finditer(line):
                    user_seg = match.group(1).lower()
                    if user_seg in ALLOWED_HOME_PLACEHOLDERS:
                        continue
                    errors.append(f"{rel}:{lineno}: {label} detected ('{match.group(0)}').")
            for rx, label in TOKEN_LEAK_PATTERNS:
                if rx.search(line):
                    errors.append(f"{rel}:{lineno}: {label} detected.")


def _validate_rel_links(doc_path: Path, base_dir: Path, label: str, errors: list[str]) -> None:
    if not doc_path.is_file():
        return
    text = doc_path.read_text(encoding="utf-8")
    for ref in MD_REL_LINK_RE.findall(text):
        cleaned = ref.rstrip("/")
        if not cleaned:
            continue
        target = base_dir / cleaned
        if not target.exists():
            errors.append(f"{label}: broken relative link './{ref}'.")
    for ref in HTML_REL_SRC_RE.findall(text):
        target = base_dir / ref
        if not target.exists():
            errors.append(f"{label}: broken asset reference '{ref}'.")


def validate_repo(repo_root: Path) -> list[str]:
    errors: list[str] = []
    skills_dir = repo_root / "skills"
    if not skills_dir.is_dir():
        return ["Missing required top-level 'skills/' directory."]

    skill_dirs = sorted([p for p in skills_dir.iterdir() if p.is_dir() and not p.name.startswith(".")])
    if not skill_dirs:
        return ["No skill subdirectories found under 'skills/'."]

    discovered_names: set[str] = set()
    declared_versions: dict[str, str] = {}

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

        if not str(fm.get("compatibility", "")).strip():
            errors.append(f"skills/{name}/SKILL.md: missing frontmatter 'compatibility'.")

        meta = fm.get("metadata")
        if not isinstance(meta, dict) or not meta.get("author") or not meta.get("version"):
            errors.append(f"skills/{name}/SKILL.md: metadata.author and metadata.version are required.")
        else:
            declared_versions[f"skills/{name}/SKILL.md"] = str(meta["version"]).strip()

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

    # Validate pure LF line endings across all contracted text extensions
    for path in sorted(repo_root.rglob("*")):
        if not path.is_file():
            continue
        if ".git" in path.parts or "__pycache__" in path.parts:
            continue
        if path.suffix.lower() not in LF_EXTS:
            continue
        if b"\r\n" in path.read_bytes():
            errors.append(f"{path.relative_to(repo_root).as_posix()}: contains CRLF; expected LF.")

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

    # Validate plugin and marketplace manifests
    manifest_specs: list[tuple[str, tuple[str, ...]]] = [
        (".claude-plugin/marketplace.json", ("name", "plugins")),
        (".claude-plugin/plugin.json", ("name", "skills")),
        (".codex-plugin/plugin.json", ("name", "version", "description", "skills", "interface")),
        (".agents/plugins/marketplace.json", ("name", "plugins")),
        ("plugin.json", ("name",)),
    ]
    loaded_manifests: dict[str, dict[str, Any]] = {}
    for rel, required in manifest_specs:
        fp = repo_root / rel
        if not fp.is_file():
            errors.append(f"Missing required manifest: {rel}")
            continue
        try:
            obj = json.loads(fp.read_text(encoding="utf-8"))
            loaded_manifests[rel] = obj
            for key in required:
                if not obj.get(key):
                    errors.append(f"{rel}: missing required key '{key}'.")
            if rel in (".claude-plugin/plugin.json", ".codex-plugin/plugin.json") and obj.get("skills"):
                target = (repo_root / obj["skills"]).resolve()
                if not target.is_dir():
                    errors.append(f"{rel}: 'skills' target '{obj['skills']}' does not exist.")
            if rel == ".codex-plugin/plugin.json" and isinstance(obj.get("interface"), dict):
                iface = obj["interface"]
                for ikey in ("displayName", "shortDescription"):
                    if not iface.get(ikey):
                        errors.append(f"{rel}: interface missing required key '{ikey}'.")
            if rel == ".agents/plugins/marketplace.json":
                plugins = obj.get("plugins")
                if not isinstance(plugins, list) or not plugins:
                    errors.append(f"{rel}: 'plugins' must be a non-empty list.")
                else:
                    for p in plugins:
                        src = p.get("source") if isinstance(p, dict) else None
                        if isinstance(src, dict) and src.get("source") == "local":
                            p_rel = str(src.get("path", ""))
                            if not p_rel or not (repo_root / p_rel).resolve().is_dir():
                                errors.append(f"{rel}: local plugin path '{p_rel}' does not exist.")
        except Exception as exc:
            errors.append(f"{rel}: invalid JSON ({exc}).")

    # Cross-manifest identity and version parity
    root_plug = loaded_manifests.get("plugin.json", {})
    claude_plug = loaded_manifests.get(".claude-plugin/plugin.json", {})
    codex_plug = loaded_manifests.get(".codex-plugin/plugin.json", {})
    claude_mkt = loaded_manifests.get(".claude-plugin/marketplace.json", {})
    codex_mkt = loaded_manifests.get(".agents/plugins/marketplace.json", {})
    if claude_plug.get("name") and codex_plug.get("name") and claude_plug["name"] != codex_plug["name"]:
        errors.append(
            f"Plugin name mismatch: .claude-plugin/plugin.json ({claude_plug['name']}) "
            f"!= .codex-plugin/plugin.json ({codex_plug['name']})."
        )
    if root_plug.get("name") and claude_plug.get("name") and root_plug["name"] != claude_plug["name"]:
        errors.append(
            f"Plugin name mismatch: plugin.json ({root_plug['name']}) "
            f"!= .claude-plugin/plugin.json ({claude_plug['name']})."
        )
    if root_plug.get("name") and codex_plug.get("name") and root_plug["name"] != codex_plug["name"]:
        errors.append(
            f"Plugin name mismatch: plugin.json ({root_plug['name']}) "
            f"!= .codex-plugin/plugin.json ({codex_plug['name']})."
        )
    if claude_mkt.get("name") and codex_mkt.get("name") and claude_mkt["name"] != codex_mkt["name"]:
        errors.append(
            f"Marketplace name mismatch: .claude-plugin/marketplace.json ({claude_mkt['name']}) "
            f"!= .agents/plugins/marketplace.json ({codex_mkt['name']})."
        )
    if isinstance(codex_mkt.get("plugins"), list) and codex_mkt["plugins"] and codex_plug.get("name"):
        mkt_plug_name = codex_mkt["plugins"][0].get("name")
        if mkt_plug_name != codex_plug["name"]:
            errors.append(
                f".agents/plugins/marketplace.json plugin name '{mkt_plug_name}' "
                f"!= .codex-plugin/plugin.json '{codex_plug['name']}'."
            )
    if isinstance(claude_mkt.get("plugins"), list) and claude_mkt["plugins"] and claude_plug.get("name"):
        claude_mkt_plug = claude_mkt["plugins"][0].get("name")
        if claude_mkt_plug != claude_plug["name"]:
            errors.append(
                f".claude-plugin/marketplace.json plugin name '{claude_mkt_plug}' "
                f"!= .claude-plugin/plugin.json '{claude_plug['name']}'."
            )

    for rel, obj in (
        ("plugin.json", root_plug),
        (".claude-plugin/plugin.json", claude_plug),
        (".codex-plugin/plugin.json", codex_plug),
    ):
        ver = str(obj.get("version", "")).strip()
        if ver:
            declared_versions[rel] = ver
    if isinstance(claude_mkt.get("metadata"), dict) and claude_mkt["metadata"].get("version"):
        declared_versions[".claude-plugin/marketplace.json#metadata"] = str(claude_mkt["metadata"]["version"]).strip()
    if isinstance(claude_mkt.get("plugins"), list):
        for idx, plug in enumerate(claude_mkt["plugins"]):
            if isinstance(plug, dict) and plug.get("version"):
                declared_versions[f".claude-plugin/marketplace.json#plugins[{idx}]"] = str(plug["version"]).strip()

    unique_versions = sorted(set(declared_versions.values()))
    if len(unique_versions) > 1:
        summary = ", ".join(f"{k}={v}" for k, v in sorted(declared_versions.items()))
        errors.append(f"Version mismatch across manifests and skills: {summary}.")

    # Validate README relative links and assets
    for readme_name in ("README.md", "README.zh-CN.md"):
        _validate_rel_links(repo_root / readme_name, repo_root, readme_name, errors)

    # Privacy & local coupling hygiene gate
    scan_privacy_hygiene(repo_root, errors)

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
    print(f"OK: validated {skill_count} skills, 6 ecosystem manifests, privacy hygiene, and LF line endings.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
