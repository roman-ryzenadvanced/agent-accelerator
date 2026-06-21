#!/usr/bin/env python3
"""SKILL.md metadata helpers — single source of truth for parsing skill frontmatter.

Centralizes the frontmatter-parsing logic so that tests and downstream tools
can read fields from SKILL.md, skill.json, and _meta.json consistently.
Inspired by the `last30days-skill` `lib/skill_meta.py` pattern.

Usage (library):
    from skill_meta import read_frontmatter_field, read_skill_json, read_meta_json

    always_on = read_frontmatter_field(Path("SKILL.md"), "always_on")
    version_skill = read_frontmatter_field(Path("SKILL.md"), "version")
    version_json = read_skill_json(Path("skill.json"))["version"]
    assert version_skill == version_json

Usage (CLI):
    python3 skill_meta.py --field always_on
    python3 skill_meta.py --field version
    python3 skill_meta.py --consistency-check
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Optional


# ---------------------------------------------------------------------------
# Frontmatter parser
# ---------------------------------------------------------------------------

# Generic field matcher for YAML frontmatter lines like:
#   version: "1.1.0"
#   version: '1.1.0'
#   version: 1.1.0
#   always_on: true
#   priority: critical
_FIELD_RE_TEMPLATE = r'^{field}:\s*(?:"([^"]+)"|\'([^\']+)\'|(\S+))\s*$'


def read_frontmatter_field(skill_md_path: Path, field: str) -> Optional[str]:
    """Return the value of a YAML frontmatter field from SKILL.md.

    Returns None if the file can't be read or the field is not found.
    Handles double-quoted, single-quoted, and unquoted YAML scalars.

    The field can be either top-level (e.g. `name:`, `license:`) or nested
    one level deep under a parent key (e.g. `metadata:` block containing
    `version:`, `always_on:`, etc.).
    """
    try:
        text = skill_md_path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None

    # Extract frontmatter (between first two ---)
    parts = text.split("---", 2)
    if len(parts) < 3:
        return None
    frontmatter = parts[1]

    # Try top-level match first
    pattern = re.compile(
        _FIELD_RE_TEMPLATE.format(field=re.escape(field)),
        re.MULTILINE,
    )
    match = pattern.search(frontmatter)
    if match:
        return match.group(1) or match.group(2) or match.group(3)

    # Try nested match (field appears as `  field: value` with leading whitespace)
    nested_pattern = re.compile(
        r'^[ \t]+' + _FIELD_RE_TEMPLATE.format(field=re.escape(field)).lstrip('^'),
        re.MULTILINE,
    )
    match = nested_pattern.search(frontmatter)
    if match:
        return match.group(1) or match.group(2) or match.group(3)

    return None


def read_skill_json(skill_json_path: Path) -> Optional[dict[str, Any]]:
    """Load and parse skill.json. Returns None if missing or invalid."""
    try:
        return json.loads(skill_json_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def read_meta_json(meta_json_path: Path) -> Optional[dict[str, Any]]:
    """Load and parse _meta.json. Returns None if missing or invalid."""
    try:
        return json.loads(meta_json_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


# ---------------------------------------------------------------------------
# Cross-file consistency check
# ---------------------------------------------------------------------------

# Fields that MUST agree across SKILL.md frontmatter, skill.json, and _meta.json
CONSENT_FIELDS = {
    "version": {"skill_json_key": "version", "meta_json_key": "version"},
    "always_on": {"skill_json_key": ("triggers", "always_on"),
                  "meta_json_key": "always_on"},
    "auto_load": {"skill_json_key": ("triggers", "auto_load"),
                  "meta_json_key": "auto_load"},
    "priority": {"skill_json_key": ("triggers", "priority"),
                 "meta_json_key": "priority"},
}


def _get_nested(data: dict, path) -> Any:
    """Get a nested value from a dict using a tuple path or a string key."""
    if isinstance(path, str):
        return data.get(path)
    if isinstance(path, tuple):
        cur = data
        for k in path:
            if not isinstance(cur, dict):
                return None
            cur = cur.get(k)
        return cur
    return None


def _normalize(value: Any) -> str:
    """Normalize a value for comparison (string, lowercase, strip quotes)."""
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    s = str(value).strip().strip('"').strip("'").lower()
    return s


def consistency_check(skill_root: Path) -> list[dict[str, Any]]:
    """Check that consent fields agree across SKILL.md, skill.json, _meta.json.

    Returns a list of inconsistency dicts. Empty list = all consistent.
    """
    skill_md = skill_root / "SKILL.md"
    skill_json = skill_root / "skill.json"
    meta_json = skill_root / "_meta.json"

    inconsistencies: list[dict[str, Any]] = []

    for field, paths in CONSENT_FIELDS.items():
        frontmatter_value = read_frontmatter_field(skill_md, field)
        skill_json_data = read_skill_json(skill_json) or {}
        meta_json_data = read_meta_json(meta_json) or {}

        skill_json_value = _get_nested(skill_json_data, paths["skill_json_key"])
        meta_json_value = _get_nested(meta_json_data, paths["meta_json_key"])

        # Compare normalized values
        values = {
            "SKILL.md": _normalize(frontmatter_value),
            "skill.json": _normalize(skill_json_value),
            "_meta.json": _normalize(meta_json_value),
        }

        unique = {v for v in values.values() if v}
        if len(unique) > 1:
            inconsistencies.append({
                "field": field,
                "values": values,
            })

    return inconsistencies


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main() -> int:
    parser = argparse.ArgumentParser(
        description="SKILL.md metadata helpers and consistency checker."
    )
    parser.add_argument(
        "--skill-root", default=".",
        help="Path to skill root (default: current directory)"
    )
    parser.add_argument(
        "--field",
        help="Read a specific frontmatter field from SKILL.md"
    )
    parser.add_argument(
        "--consistency-check", action="store_true",
        help="Check that consent fields agree across SKILL.md, skill.json, _meta.json"
    )
    parser.add_argument(
        "--json", action="store_true",
        help="Output as JSON"
    )
    args = parser.parse_args()

    skill_root = Path(args.skill_root).resolve()

    if args.field:
        value = read_frontmatter_field(skill_root / "SKILL.md", args.field)
        if args.json:
            print(json.dumps({"field": args.field, "value": value}))
        else:
            print(f"{args.field}: {value}")
        return 0 if value else 1

    if args.consistency_check:
        incs = consistency_check(skill_root)
        if args.json:
            print(json.dumps({"inconsistencies": incs, "consistent": len(incs) == 0}, indent=2))
        else:
            if not incs:
                print("[skill_meta] All consent fields consistent across SKILL.md, skill.json, _meta.json")
            else:
                print("[skill_meta] INCONSISTENCIES FOUND:")
                for inc in incs:
                    print(f"  Field '{inc['field']}':")
                    for source, value in inc["values"].items():
                        print(f"    {source}: {value if value else '<missing>'}")
        return 0 if not incs else 1

    parser.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
