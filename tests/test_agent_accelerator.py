"""Test suite for the agent-accelerator skill.

Covers:
- reuse_scan.py: scoring, filtering, CLI, library API
- Router files: existence, required sections
- Template files: existence, placeholder coverage
- Pattern files: existence, content depth
- SKILL.md: frontmatter validity, always-on flags

Run with:
    pytest tests/ -v
"""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

# Make the scripts/ directory importable
SKILL_ROOT = Path(__file__).parent.parent
SCRIPTS_DIR = SKILL_ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

from reuse_scan import scan_for_reuse, Match, TYPE_MAP, TYPE_HINTS  # noqa: E402


# ---------------------------------------------------------------------------
# reuse_scan.py — library API tests
# ---------------------------------------------------------------------------

class TestScanForReuse:
    """Tests for the scan_for_reuse() library function."""

    @pytest.fixture
    def temp_asset_dir(self, tmp_path):
        """Create a temp directory with sample assets for scanning."""
        # Create files with varied names, types, and modification times
        (tmp_path / "logo.png").write_bytes(b"\x89PNG fake png data")
        (tmp_path / "branding").mkdir()
        (tmp_path / "branding" / "logo_v2.svg").write_text("<svg>fake</svg>")
        (tmp_path / "chart_sales.png").write_bytes(b"\x89PNG fake png")
        (tmp_path / "report_q4.pdf").write_bytes(b"%PDF-1.4 fake")
        (tmp_path / "data.csv").write_text("a,b,c\n1,2,3\n")
        (tmp_path / "notes.txt").write_text("unrelated content")
        (tmp_path / "old_logo.png").write_bytes(b"\x89PNG old")
        # Set old modification time on old_logo.png
        old_time = 0  # epoch start
        os.utime(tmp_path / "old_logo.png", (old_time, old_time))
        return tmp_path

    def test_returns_matches_for_logo_query(self, temp_asset_dir):
        """Querying 'logo' should find files with 'logo' in name."""
        results = scan_for_reuse(query="logo", search_dir=str(temp_asset_dir), limit=10)
        paths = [r.path for r in results]
        assert any("logo" in p.lower() for p in paths), \
            f"Expected logo matches, got: {paths}"

    def test_filename_match_scores_high(self, temp_asset_dir):
        """Filename matches should score >= 0.40 (filename weight)."""
        results = scan_for_reuse(query="logo", search_dir=str(temp_asset_dir), limit=10)
        top = results[0]
        assert top.score >= 0.40, f"Top match score too low: {top.score}"

    def test_results_sorted_by_score_descending(self, temp_asset_dir):
        """Results must be sorted by score descending."""
        results = scan_for_reuse(query="logo", search_dir=str(temp_asset_dir), limit=10)
        scores = [r.score for r in results]
        assert scores == sorted(scores, reverse=True), \
            f"Scores not sorted descending: {scores}"

    def test_limit_respected(self, temp_asset_dir):
        """Limit parameter must be respected."""
        results = scan_for_reuse(query="logo", search_dir=str(temp_asset_dir), limit=1)
        assert len(results) <= 1

    def test_min_score_filter(self, temp_asset_dir):
        """min_score must filter out low-scoring matches."""
        results = scan_for_reuse(
            query="logo", search_dir=str(temp_asset_dir),
            limit=10, min_score=0.50
        )
        assert all(r.score >= 0.50 for r in results), \
            f"min_score filter failed: {[r.score for r in results]}"

    def test_empty_query_returns_empty(self, temp_asset_dir):
        """Empty query must return empty list, not crash."""
        results = scan_for_reuse(query="", search_dir=str(temp_asset_dir))
        assert results == []

    def test_nonexistent_dir_returns_empty(self):
        """Scanning a nonexistent directory must return empty list."""
        results = scan_for_reuse(query="logo", search_dir="/nonexistent/path/xyz")
        assert results == []

    def test_results_are_deterministic(self, temp_asset_dir):
        """Same input bytes → same output scores, every time (Invariant I3).

        Reuse-scan is observation-only — never let accumulating stats bias
        the current routing decision. See REALIGNMENT/01-invariants.md#I3.
        """
        r1 = scan_for_reuse(query="logo", search_dir=str(temp_asset_dir), limit=10)
        r2 = scan_for_reuse(query="logo", search_dir=str(temp_asset_dir), limit=10)
        r3 = scan_for_reuse(query="logo", search_dir=str(temp_asset_dir), limit=10)
        # All three runs must produce identical results
        assert [r.path for r in r1] == [r.path for r in r2] == [r.path for r in r3]
        assert [r.score for r in r1] == [r.score for r in r2] == [r.score for r in r3]

    def test_skip_dirs_excluded(self, tmp_path):
        """Files inside .git, node_modules, __pycache__ must be skipped."""
        (tmp_path / "logo.png").write_bytes(b"png")
        (tmp_path / ".git").mkdir()
        (tmp_path / ".git" / "logo.png").write_bytes(b"hidden png")
        (tmp_path / "node_modules").mkdir()
        (tmp_path / "node_modules" / "logo.png").write_bytes(b"dep png")

        results = scan_for_reuse(query="logo", search_dir=str(tmp_path), limit=20)
        paths = [r.path for r in results]
        assert len(paths) == 1, f"Expected 1 match (skip dirs), got: {paths}"
        assert ".git" not in paths[0]
        assert "node_modules" not in paths[0]

    def test_match_has_required_fields(self, temp_asset_dir):
        """Each Match must have all required fields populated."""
        results = scan_for_reuse(query="logo", search_dir=str(temp_asset_dir), limit=1)
        assert results, "No matches returned"
        m = results[0]
        assert isinstance(m, Match)
        assert m.path
        assert m.type in TYPE_MAP.values() or m.type == "unknown"
        assert isinstance(m.size_kb, float)
        assert m.size_kb >= 0
        assert m.modified  # ISO 8601 string
        assert 0.0 <= m.score <= 1.0
        assert isinstance(m.reason, str)

    def test_recent_modification_boosts_score(self, tmp_path):
        """A recently-modified file should score higher than an old one
        when other factors are equal."""
        recent = tmp_path / "logo_recent.png"
        old = tmp_path / "logo_old.png"
        recent.write_bytes(b"\x89PNG recent")
        old.write_bytes(b"\x89PNG old")
        # Make old actually old
        os.utime(old, (0, 0))

        results = scan_for_reuse(query="logo", search_dir=str(tmp_path), limit=10)
        by_name = {Path(r.path).name: r for r in results}
        # Both should have filename match (0.40) and type match (0.20) = 0.60 base
        # Recent should additionally get +0.15 for recency
        assert by_name["logo_recent.png"].score > by_name["logo_old.png"].score, \
            f"Recent should score higher: {by_name}"


# ---------------------------------------------------------------------------
# reuse_scan.py — CLI tests
# ---------------------------------------------------------------------------

class TestReuseScanCLI:
    """Tests for the reuse_scan.py CLI interface."""

    @pytest.fixture
    def temp_dir_with_assets(self, tmp_path):
        (tmp_path / "logo.png").write_bytes(b"\x89PNG fake")
        return tmp_path

    def test_cli_json_output(self, temp_dir_with_assets):
        """CLI --json flag must produce valid JSON."""
        result = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / "reuse_scan.py"),
             "--query", "logo",
             "--dir", str(temp_dir_with_assets),
             "--json"],
            capture_output=True, text=True, check=True
        )
        data = json.loads(result.stdout)
        assert "matches" in data
        assert "query" in data
        assert data["query"] == "logo"
        assert isinstance(data["matches"], list)

    def test_cli_human_output(self, temp_dir_with_assets):
        """CLI without --json must produce human-readable output."""
        result = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / "reuse_scan.py"),
             "--query", "logo",
             "--dir", str(temp_dir_with_assets)],
            capture_output=True, text=True, check=True
        )
        assert "SCORE" in result.stdout or "No matches" in result.stdout

    def test_cli_no_matches_exit_zero(self, tmp_path):
        """CLI must exit 0 even when no matches found."""
        result = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / "reuse_scan.py"),
             "--query", "nonexistent_term_xyz",
             "--dir", str(tmp_path)],
            capture_output=True, text=True
        )
        assert result.returncode == 0

    def test_cli_limit_flag(self, temp_dir_with_assets):
        """--limit must cap the number of results."""
        # Create 5 matching files
        for i in range(5):
            (temp_dir_with_assets / f"logo_{i}.png").write_bytes(b"png")
        result = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / "reuse_scan.py"),
             "--query", "logo",
             "--dir", str(temp_dir_with_assets),
             "--limit", "2",
             "--json"],
            capture_output=True, text=True, check=True
        )
        data = json.loads(result.stdout)
        assert len(data["matches"]) <= 2


# ---------------------------------------------------------------------------
# Router file existence and content tests
# ---------------------------------------------------------------------------

class TestRouterFiles:
    """Verify router/ files exist and contain required sections."""

    ROUTER_DIR = SKILL_ROOT / "router"

    REQUIRED_FILES = ["triage.md", "routing_rules.md", "cost_aware.md"]

    @pytest.mark.parametrize("filename", REQUIRED_FILES)
    def test_file_exists(self, filename):
        path = self.ROUTER_DIR / filename
        assert path.exists(), f"Missing router file: {path}"

    @pytest.mark.parametrize("filename", REQUIRED_FILES)
    def test_file_nontrivial(self, filename):
        """Each router file must have substantial content (>1000 chars)."""
        path = self.ROUTER_DIR / filename
        content = path.read_text()
        assert len(content) > 1000, \
            f"{filename} too short: {len(content)} chars"

    def test_triage_has_5_types(self):
        """triage.md must define all 5 triage types (T0-T4)."""
        content = (self.ROUTER_DIR / "triage.md").read_text()
        for type_code in ["T0", "T1", "T2", "T3", "T4"]:
            assert type_code in content, f"Missing triage type {type_code}"

    def test_routing_rules_has_10_rules(self):
        """routing_rules.md must contain at least 10 numbered rules."""
        content = (self.ROUTER_DIR / "routing_rules.md").read_text()
        # Count "## Rule N" headers
        rule_count = content.count("## Rule ")
        assert rule_count >= 10, f"Expected >=10 rules, found {rule_count}"

    def test_cost_aware_has_model_tiers(self):
        """cost_aware.md must cover haiku, sonnet, opus tiers."""
        content = (self.ROUTER_DIR / "cost_aware.md").read_text()
        for tier in ["haiku", "sonnet", "opus"]:
            assert tier in content.lower(), f"Missing model tier {tier}"


# ---------------------------------------------------------------------------
# Pattern file existence and content tests
# ---------------------------------------------------------------------------

class TestPatternFiles:
    """Verify patterns/ files exist and are non-trivial."""

    PATTERNS_DIR = SKILL_ROOT / "patterns"

    REQUIRED_FILES = [
        "plan_first.md", "reuse_scan.md",
        "parallel_tools.md", "subagent_dispatch.md",
    ]

    @pytest.mark.parametrize("filename", REQUIRED_FILES)
    def test_file_exists(self, filename):
        path = self.PATTERNS_DIR / filename
        assert path.exists(), f"Missing pattern file: {path}"

    @pytest.mark.parametrize("filename", REQUIRED_FILES)
    def test_file_nontrivial(self, filename):
        """Each pattern file must have substantial content (>1500 chars)."""
        path = self.PATTERNS_DIR / filename
        content = path.read_text()
        assert len(content) > 1500, \
            f"{filename} too short: {len(content)} chars"

    def test_subagent_dispatch_has_green_red(self):
        """subagent_dispatch.md must have GREEN (delegate) and RED (don't) sections."""
        content = (self.PATTERNS_DIR / "subagent_dispatch.md").read_text()
        assert "GREEN" in content or "✅" in content, "Missing 'do delegate' section"
        assert "RED" in content or "❌" in content, "Missing 'don't delegate' section"


# ---------------------------------------------------------------------------
# Template file existence and content tests
# ---------------------------------------------------------------------------

class TestTemplateFiles:
    """Verify templates/ files exist and contain placeholders."""

    TEMPLATES_DIR = SKILL_ROOT / "templates"

    REQUIRED_TEMPLATES = [
        "prd.md", "design_doc.md", "readme.md",
        "test_plan.md", "exec_summary.md", "code_review.md", "plan.md",
    ]

    @pytest.mark.parametrize("filename", REQUIRED_TEMPLATES)
    def test_file_exists(self, filename):
        path = self.TEMPLATES_DIR / filename
        assert path.exists(), f"Missing template: {path}"

    @pytest.mark.parametrize("filename", REQUIRED_TEMPLATES)
    def test_has_placeholders(self, filename):
        """Each template must contain [BRACKETS] placeholders."""
        path = self.TEMPLATES_DIR / filename
        content = path.read_text()
        # Should have at least 3 bracket placeholders
        bracket_count = content.count("[")
        assert bracket_count >= 3, \
            f"{filename} has only {bracket_count} '[' chars, expected >=3 placeholders"


# ---------------------------------------------------------------------------
# Adapter file tests
# ---------------------------------------------------------------------------

class TestAdapterFiles:
    """Verify adapters/ files exist and cover both runtimes."""

    ADAPTERS_DIR = SKILL_ROOT / "adapters"

    def test_super_z_adapter_exists(self):
        assert (self.ADAPTERS_DIR / "super_z.md").exists()

    def test_generic_adapter_exists(self):
        assert (self.ADAPTERS_DIR / "generic.md").exists()

    def test_super_z_mentions_required_tools(self):
        content = (self.ADAPTERS_DIR / "super_z.md").read_text()
        for tool in ["TodoWrite", "AskUserQuestion", "Outline", "Task", "Skill"]:
            assert tool in content, f"Missing tool reference: {tool}"

    def test_generic_mentions_runtimes(self):
        content = (self.ADAPTERS_DIR / "generic.md").read_text()
        for runtime in ["Claude Code", "Cursor", "Aider"]:
            assert runtime in content, f"Missing runtime: {runtime}"


# ---------------------------------------------------------------------------
# SKILL.md frontmatter tests
# ---------------------------------------------------------------------------

class TestSkillMetadata:
    """Verify SKILL.md frontmatter has always-on flags set."""

    @pytest.fixture
    def skill_md_content(self):
        return (SKILL_ROOT / "SKILL.md").read_text()

    def test_skill_md_exists(self):
        assert (SKILL_ROOT / "SKILL.md").exists()

    def test_always_on_in_frontmatter(self, skill_md_content):
        """SKILL.md frontmatter must have always_on: true."""
        # Extract frontmatter (between first two ---)
        parts = skill_md_content.split("---", 2)
        assert len(parts) >= 3, "Missing frontmatter delimiters"
        frontmatter = parts[1]
        assert "always_on: true" in frontmatter, \
            f"always_on: true not found in frontmatter"

    def test_auto_load_in_frontmatter(self, skill_md_content):
        """SKILL.md frontmatter must have auto_load: true."""
        parts = skill_md_content.split("---", 2)
        frontmatter = parts[1]
        assert "auto_load: true" in frontmatter

    def test_priority_critical_in_frontmatter(self, skill_md_content):
        """SKILL.md frontmatter must have priority: critical."""
        parts = skill_md_content.split("---", 2)
        frontmatter = parts[1]
        assert "priority: critical" in frontmatter

    def test_description_starts_with_always_on(self, skill_md_content):
        """Description must lead with ALWAYS-ON for visibility."""
        parts = skill_md_content.split("---", 2)
        frontmatter = parts[1]
        assert "ALWAYS-ON" in frontmatter.upper(), \
            "Description must contain ALWAYS-ON marker"

    def test_skill_json_exists_and_valid(self):
        """skill.json must exist and be valid JSON."""
        path = SKILL_ROOT / "skill.json"
        assert path.exists()
        data = json.loads(path.read_text())
        assert data.get("name") == "agent-accelerator"
        assert data.get("triggers", {}).get("always_on") is True
        assert data.get("triggers", {}).get("auto_load") is True

    def test_meta_json_exists_and_valid(self):
        """_meta.json must exist and be valid JSON."""
        path = SKILL_ROOT / "_meta.json"
        assert path.exists()
        data = json.loads(path.read_text())
        assert data.get("always_on") is True
        assert data.get("auto_load") is True


# ---------------------------------------------------------------------------
# Integration test: full reuse scan flow
# ---------------------------------------------------------------------------

class TestIntegration:
    """End-to-end integration tests."""

    def test_full_scan_flow(self, tmp_path):
        """Full flow: create assets, scan, get ranked results, verify top match."""
        # Setup: create a few assets
        (tmp_path / "logo_v1.png").write_bytes(b"\x89PNG v1")
        (tmp_path / "logo_v2_final.png").write_bytes(b"\x89PNG v2")
        (tmp_path / "unrelated.txt").write_text("nothing here")
        (tmp_path / "report.pdf").write_bytes(b"%PDF fake")

        # Scan
        results = scan_for_reuse(
            query="logo",
            search_dir=str(tmp_path),
            limit=5,
        )

        # Verify
        assert len(results) >= 2, f"Expected >=2 matches, got {len(results)}"
        top = results[0]
        assert "logo" in top.path.lower()
        assert top.score >= 0.40  # at least filename match

    def test_scan_handles_mixed_types(self, tmp_path):
        """Scan should handle mixed file types without crashing."""
        # Create varied files
        (tmp_path / "logo.png").write_bytes(b"png")
        (tmp_path / "logo.json").write_text('{"k":1}')
        (tmp_path / "logo.py").write_text("x=1")
        (tmp_path / "logo.md").write_text("# logo")
        (tmp_path / "logo.csv").write_text("a,b\n1,2")
        (tmp_path / "empty_file").write_text("")

        # Should not crash
        results = scan_for_reuse(query="logo", search_dir=str(tmp_path), limit=20)
        assert len(results) >= 5
