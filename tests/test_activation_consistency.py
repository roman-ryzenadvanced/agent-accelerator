"""Cross-file consistency tests for skill activation flags.

Verifies that `version`, `always_on`, `auto_load`, `priority`, `load_order`
agree across:
- SKILL.md frontmatter (metadata block)
- skill.json (top-level + triggers sub-object)
- _meta.json (top-level)

Pattern source: `mvanhorn/last30days-skill` `tests/test_plugin_contract.py:23-41`.

Run with:
    pytest tests/test_activation_consistency.py -v
"""

import json
import sys
from pathlib import Path

import pytest

SKILL_ROOT = Path(__file__).parent.parent
SCRIPTS_DIR = SKILL_ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

from skill_meta import (  # noqa: E402
    read_frontmatter_field,
    read_skill_json,
    read_meta_json,
    consistency_check,
    CONSENT_FIELDS,
)


# ---------------------------------------------------------------------------
# File loaders
# ---------------------------------------------------------------------------

class TestFileLoaders:
    """Verify the loader functions work."""

    def test_read_skill_json_loads(self):
        data = read_skill_json(SKILL_ROOT / "skill.json")
        assert data is not None
        assert data["name"] == "agent-accelerator"

    def test_read_meta_json_loads(self):
        data = read_meta_json(SKILL_ROOT / "_meta.json")
        assert data is not None
        assert data["slug"] == "agent-accelerator"

    def test_read_frontmatter_field_version(self):
        v = read_frontmatter_field(SKILL_ROOT / "SKILL.md", "version")
        assert v is not None
        # Should be a valid semver-like string
        assert len(v.split(".")) == 3

    def test_read_frontmatter_field_always_on(self):
        v = read_frontmatter_field(SKILL_ROOT / "SKILL.md", "always_on")
        assert v is not None
        assert v.lower() == "true"

    def test_read_frontmatter_field_missing_returns_none(self):
        v = read_frontmatter_field(SKILL_ROOT / "SKILL.md", "nonexistent_field_xyz")
        assert v is None

    def test_read_skill_json_missing_returns_none(self, tmp_path):
        assert read_skill_json(tmp_path / "missing.json") is None

    def test_read_meta_json_missing_returns_none(self, tmp_path):
        assert read_meta_json(tmp_path / "missing.json") is None


# ---------------------------------------------------------------------------
# Cross-file consistency
# ---------------------------------------------------------------------------

class TestCrossFileConsistency:
    """Verify activation flags agree across SKILL.md, skill.json, _meta.json."""

    def test_version_agrees_everywhere(self):
        """Version must be identical in SKILL.md, skill.json, _meta.json."""
        skill_md_version = read_frontmatter_field(SKILL_ROOT / "SKILL.md", "version")
        skill_json = read_skill_json(SKILL_ROOT / "skill.json")
        meta_json = read_meta_json(SKILL_ROOT / "_meta.json")

        assert skill_md_version is not None
        assert skill_json is not None
        assert meta_json is not None

        # Normalize: strip quotes, lowercase
        def norm(v):
            if v is None:
                return None
            return str(v).strip().strip('"').strip("'")

        assert norm(skill_md_version) == norm(skill_json.get("version"))
        assert norm(skill_md_version) == norm(meta_json.get("version"))

    def test_always_on_agrees_everywhere(self):
        """always_on must agree across all 3 files."""
        skill_md = read_frontmatter_field(SKILL_ROOT / "SKILL.md", "always_on")
        skill_json = read_skill_json(SKILL_ROOT / "skill.json")
        meta_json = read_meta_json(SKILL_ROOT / "_meta.json")

        def norm(v):
            if v is None:
                return None
            return str(v).strip().strip('"').strip("'").lower()

        assert norm(skill_md) == "true"
        assert norm(skill_json.get("triggers", {}).get("always_on")) == "true"
        assert norm(meta_json.get("always_on")) == "true"

    def test_auto_load_agrees_everywhere(self):
        """auto_load must agree across all 3 files."""
        skill_md = read_frontmatter_field(SKILL_ROOT / "SKILL.md", "auto_load")
        skill_json = read_skill_json(SKILL_ROOT / "skill.json")
        meta_json = read_meta_json(SKILL_ROOT / "_meta.json")

        def norm(v):
            if v is None:
                return None
            return str(v).strip().strip('"').strip("'").lower()

        assert norm(skill_md) == "true"
        assert norm(skill_json.get("triggers", {}).get("auto_load")) == "true"
        assert norm(meta_json.get("auto_load")) == "true"

    def test_priority_agrees_everywhere(self):
        """priority must agree across all 3 files."""
        skill_md = read_frontmatter_field(SKILL_ROOT / "SKILL.md", "priority")
        skill_json = read_skill_json(SKILL_ROOT / "skill.json")
        meta_json = read_meta_json(SKILL_ROOT / "_meta.json")

        def norm(v):
            if v is None:
                return None
            return str(v).strip().strip('"').strip("'").lower()

        assert norm(skill_md) == "critical"
        assert norm(skill_json.get("triggers", {}).get("priority")) == "critical"
        assert norm(meta_json.get("priority")) == "critical"

    def test_consistency_check_returns_no_inconsistencies(self):
        """consistency_check() must return an empty list for the current repo."""
        incs = consistency_check(SKILL_ROOT)
        assert incs == [], f"Found inconsistencies: {incs}"


# ---------------------------------------------------------------------------
# CLI smoke tests
# ---------------------------------------------------------------------------

class TestSkillMetaCLI:
    """Smoke tests for the skill_meta.py CLI."""

    def test_cli_consistency_check_passes(self):
        import subprocess
        result = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / "skill_meta.py"),
             "--skill-root", str(SKILL_ROOT),
             "--consistency-check"],
            capture_output=True, text=True
        )
        assert result.returncode == 0, \
            f"Consistency check failed: {result.stdout}\n{result.stderr}"
        assert "consistent" in result.stdout.lower()

    def test_cli_read_field_version(self):
        import subprocess
        result = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / "skill_meta.py"),
             "--skill-root", str(SKILL_ROOT),
             "--field", "version"],
            capture_output=True, text=True
        )
        assert result.returncode == 0
        assert "version:" in result.stdout.lower()

    def test_cli_read_field_always_on(self):
        import subprocess
        result = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / "skill_meta.py"),
             "--skill-root", str(SKILL_ROOT),
             "--field", "always_on"],
            capture_output=True, text=True
        )
        assert result.returncode == 0
        assert "true" in result.stdout.lower()


# ---------------------------------------------------------------------------
# CONSENT_FIELDS coverage
# ---------------------------------------------------------------------------

class TestConsentFields:
    """Verify the CONSENT_FIELDS mapping is complete."""

    def test_consent_fields_contains_version(self):
        assert "version" in CONSENT_FIELDS

    def test_consent_fields_contains_always_on(self):
        assert "always_on" in CONSENT_FIELDS

    def test_consent_fields_contains_auto_load(self):
        assert "auto_load" in CONSENT_FIELDS

    def test_consent_fields_contains_priority(self):
        assert "priority" in CONSENT_FIELDS

    def test_consent_fields_has_skill_json_keys(self):
        for field, paths in CONSENT_FIELDS.items():
            assert "skill_json_key" in paths
            assert "meta_json_key" in paths
