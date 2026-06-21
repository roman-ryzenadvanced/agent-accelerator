"""Convention tests for router/, patterns/, templates/, adapters/ files.

Walks every markdown file in these directories and asserts required
structural anchors exist. Inspired by `mvanhorn/last30days-skill`
`tests/test_source_log_visibility.py:35-97` (AST-walked convention test).

Also enforces the closed-enumeration rule: triage labels must be one of
T0/T1/T2/T3/T4; dispatch labels must be one of GREEN/RED/YELLOW. Any
phantom label (T2.5, GREENISH) is a CRITICAL FAILURE.

Pattern source: `danielmiessler/Personal_AI_Infrastructure`
`ALGORITHM/v6.3.0.md:39-65` (closed-enumeration audit gate).

Run with:
    pytest tests/test_routing_convention.py -v
"""

import re
import sys
from pathlib import Path

import pytest

SKILL_ROOT = Path(__file__).parent.parent


# ---------------------------------------------------------------------------
# Closed enumeration enforcement
# ---------------------------------------------------------------------------

CANONICAL_TRIAGE_TYPES = {"T0", "T1", "T2", "T3", "T4"}
CANONICAL_DISPATCH_LABELS = {"GREEN", "RED", "YELLOW"}


def _all_md_files_in(dirs: list[str]) -> list[Path]:
    """Return all .md files in the given subdirectories."""
    files: list[Path] = []
    for d in dirs:
        path = SKILL_ROOT / d
        if path.exists():
            files.extend(path.glob("*.md"))
    return sorted(files)


def _extract_triage_labels(text: str) -> set[str]:
    """Extract all T<digit>(.digit)? labels from text."""
    # Match T0, T1, T2, T3, T4, T2.5, T3.5, etc.
    matches = re.findall(r"\bT(\d+(?:\.\d+)?)\b", text)
    return {f"T{m}" for m in matches}


def _extract_dispatch_labels(text: str) -> set[str]:
    """Extract all GREEN/RED/YELLOW(ISH)? labels from text."""
    matches = re.findall(r"\b(GREEN(?:ISH)?|RED(?:ISH)?|YELLOW(?:ISH)?)\b", text, re.IGNORECASE)
    return {m.upper() for m in matches}


class TestClosedEnumeration:
    """Enforce closed enumeration of triage and dispatch labels."""

    def test_no_phantom_triage_labels_in_router(self):
        """Router files must not contain phantom triage labels like T2.5."""
        files = _all_md_files_in(["router", "patterns"])
        violations: list[str] = []
        for f in files:
            text = f.read_text(encoding="utf-8")
            labels = _extract_triage_labels(text)
            phantoms = labels - CANONICAL_TRIAGE_TYPES
            if phantoms:
                violations.append(f"{f.relative_to(SKILL_ROOT)}: phantom labels {phantoms}")
        assert not violations, \
            "Phantom triage labels found (allowed: T0/T1/T2/T3/T4):\n  " + \
            "\n  ".join(violations)

    def test_no_phantom_dispatch_labels_in_patterns(self):
        """Pattern files must not contain phantom dispatch labels like GREENISH."""
        files = _all_md_files_in(["patterns"])
        violations: list[str] = []
        for f in files:
            text = f.read_text(encoding="utf-8")
            labels = _extract_dispatch_labels(text)
            phantoms = labels - CANONICAL_DISPATCH_LABELS
            if phantoms:
                violations.append(f"{f.relative_to(SKILL_ROOT)}: phantom labels {phantoms}")
        assert not violations, \
            "Phantom dispatch labels found (allowed: GREEN/RED/YELLOW):\n  " + \
            "\n  ".join(violations)

    def test_canonical_triage_types_complete(self):
        """CANONICAL_TRIAGE_TYPES must contain all 5 types."""
        assert CANONICAL_TRIAGE_TYPES == {"T0", "T1", "T2", "T3", "T4"}

    def test_canonical_dispatch_labels_complete(self):
        """CANONICAL_DISPATCH_LABELS must contain all 3 labels."""
        assert CANONICAL_DISPATCH_LABELS == {"GREEN", "RED", "YELLOW"}


# ---------------------------------------------------------------------------
# Structural anchors — router files
# ---------------------------------------------------------------------------

class TestRouterFileStructure:
    """Every router/*.md must have required structural anchors."""

    REQUIRED_ANCHORS = {
        "triage.md": ["## ", "T0", "T1", "T2", "T3", "T4"],
        "routing_rules.md": ["## Rule ", "Priority order"],
        "cost_aware.md": ["haiku", "sonnet", "opus"],
    }

    @pytest.mark.parametrize("filename,anchors", [
        ("triage.md", REQUIRED_ANCHORS["triage.md"]),
        ("routing_rules.md", REQUIRED_ANCHORS["routing_rules.md"]),
        ("cost_aware.md", REQUIRED_ANCHORS["cost_aware.md"]),
    ])
    def test_required_anchors_present(self, filename, anchors):
        path = SKILL_ROOT / "router" / filename
        assert path.exists(), f"Missing router file: {path}"
        text = path.read_text(encoding="utf-8")
        missing = [a for a in anchors if a not in text]
        assert not missing, \
            f"{filename} missing required anchors: {missing}"

    def test_routing_rules_has_at_least_12_rules(self):
        """routing_rules.md must contain at least 12 numbered rules (v1.1.0 added 11+12)."""
        path = SKILL_ROOT / "router" / "routing_rules.md"
        text = path.read_text(encoding="utf-8")
        rule_count = len(re.findall(r"^##\s+Rule\s+\d+", text, re.MULTILINE))
        assert rule_count >= 12, \
            f"Expected ≥12 rules (v1.1.0 added 11 and 12), found {rule_count}"

    def test_rule_11_re_read_check_exists(self):
        """routing_rules.md must contain Rule 11 (RE-READ CHECK)."""
        path = SKILL_ROOT / "router" / "routing_rules.md"
        text = path.read_text(encoding="utf-8")
        assert re.search(r"^##\s+Rule\s+11:.*RE-READ", text, re.MULTILINE | re.IGNORECASE), \
            "Rule 11 (RE-READ CHECK) not found"

    def test_rule_12_refuse_gate_exists(self):
        """routing_rules.md must contain Rule 12 (REFUSE-gate)."""
        path = SKILL_ROOT / "router" / "routing_rules.md"
        text = path.read_text(encoding="utf-8")
        assert re.search(r"^##\s+Rule\s+12:.*REFUSE", text, re.MULTILINE | re.IGNORECASE), \
            "Rule 12 (REFUSE-gate) not found"


# ---------------------------------------------------------------------------
# Structural anchors — pattern files
# ---------------------------------------------------------------------------

class TestPatternFileStructure:
    """Every patterns/*.md must have required structural anchors."""

    REQUIRED_ANCHORS = {
        "plan_first.md": ["## ", "TodoWrite", "AskUserQuestion", "Outline"],
        "reuse_scan.md": ["score", "## "],
        "parallel_tools.md": ["## ", "parallel"],
        "subagent_dispatch.md": ["GREEN", "RED", "YELLOW"],
    }

    @pytest.mark.parametrize("filename,anchors", [
        ("plan_first.md", REQUIRED_ANCHORS["plan_first.md"]),
        ("reuse_scan.md", REQUIRED_ANCHORS["reuse_scan.md"]),
        ("parallel_tools.md", REQUIRED_ANCHORS["parallel_tools.md"]),
        ("subagent_dispatch.md", REQUIRED_ANCHORS["subagent_dispatch.md"]),
    ])
    def test_required_anchors_present(self, filename, anchors):
        path = SKILL_ROOT / "patterns" / filename
        assert path.exists(), f"Missing pattern file: {path}"
        text = path.read_text(encoding="utf-8")
        missing = [a for a in anchors if a not in text]
        assert not missing, \
            f"{filename} missing required anchors: {missing}"


# ---------------------------------------------------------------------------
# Structural anchors — template files
# ---------------------------------------------------------------------------

class TestTemplateFileStructure:
    """Every templates/*.md must have placeholders."""

    REQUIRED_TEMPLATES = [
        "prd.md", "design_doc.md", "readme.md",
        "test_plan.md", "exec_summary.md", "code_review.md", "plan.md",
    ]

    @pytest.mark.parametrize("filename", REQUIRED_TEMPLATES)
    def test_template_exists(self, filename):
        path = SKILL_ROOT / "templates" / filename
        assert path.exists(), f"Missing template: {path}"

    @pytest.mark.parametrize("filename", REQUIRED_TEMPLATES)
    def test_template_has_placeholders(self, filename):
        """Each template must contain at least 3 bracket placeholders."""
        path = SKILL_ROOT / "templates" / filename
        text = path.read_text(encoding="utf-8")
        bracket_count = text.count("[")
        assert bracket_count >= 3, \
            f"{filename} has only {bracket_count} '[' chars, expected ≥3"


# ---------------------------------------------------------------------------
# Structural anchors — adapter files
# ---------------------------------------------------------------------------

class TestAdapterFileStructure:
    """Every adapters/*.md must have required structural anchors."""

    def test_super_z_adapter_has_tool_mappings(self):
        path = SKILL_ROOT / "adapters" / "super_z.md"
        text = path.read_text(encoding="utf-8")
        for tool in ["TodoWrite", "AskUserQuestion", "Outline", "Task"]:
            assert tool in text, f"super_z.md missing tool reference: {tool}"

    def test_generic_adapter_mentions_runtimes(self):
        path = SKILL_ROOT / "adapters" / "generic.md"
        text = path.read_text(encoding="utf-8")
        for runtime in ["Claude Code", "Cursor"]:
            assert runtime in text, f"generic.md missing runtime: {runtime}"


# ---------------------------------------------------------------------------
# SKILL.md structural anchors
# ---------------------------------------------------------------------------

class TestSkillMdStructure:
    """SKILL.md must have the hoisted OUTPUT CONTRACT and 10 LAWs."""

    def test_output_contract_at_top(self):
        """OUTPUT CONTRACT section must appear within the first 60 lines."""
        path = SKILL_ROOT / "SKILL.md"
        text = path.read_text(encoding="utf-8")
        lines = text.split("\n")
        # Find the OUTPUT CONTRACT heading
        for i, line in enumerate(lines[:60]):
            if "OUTPUT CONTRACT" in line and line.startswith("##"):
                return
        # Not found in first 60 lines
        # Find where it is, if anywhere
        for i, line in enumerate(lines):
            if "OUTPUT CONTRACT" in line and line.startswith("##"):
                pytest.fail(
                    f"OUTPUT CONTRACT found at line {i+1}, must be within first 60 lines "
                    f"(currently {len(lines)} total lines)"
                )
        pytest.fail("OUTPUT CONTRACT heading not found in SKILL.md")

    @pytest.mark.parametrize("law_num", range(1, 11))
    def test_law_n_exists(self, law_num):
        """Each of the 10 LAWs must exist in SKILL.md."""
        path = SKILL_ROOT / "SKILL.md"
        text = path.read_text(encoding="utf-8")
        # Match "### LAW N —" or "### LAW N:" or "### LAW N "
        pattern = rf"^###\s+LAW\s+{law_num}\b"
        assert re.search(pattern, text, re.MULTILINE), \
            f"LAW {law_num} not found in SKILL.md"

    def test_law_8_re_read_check_exists(self):
        """LAW 8 must mention RE-READ CHECK."""
        path = SKILL_ROOT / "SKILL.md"
        text = path.read_text(encoding="utf-8")
        # Find LAW 8 section
        match = re.search(r"^###\s+LAW\s+8\b.*?(?=^###\s+LAW\s+9\b)",
                          text, re.MULTILINE | re.DOTALL)
        assert match, "LAW 8 section not found"
        assert "RE-READ" in match.group(0).upper(), \
            "LAW 8 must mention RE-READ CHECK"

    def test_law_9_refuse_gate_exists(self):
        """LAW 9 must mention REFUSE."""
        path = SKILL_ROOT / "SKILL.md"
        text = path.read_text(encoding="utf-8")
        match = re.search(r"^###\s+LAW\s+9\b.*?(?=^###\s+LAW\s+10\b)",
                          text, re.MULTILINE | re.DOTALL)
        assert match, "LAW 9 section not found"
        assert "REFUSE" in match.group(0).upper(), \
            "LAW 9 must mention REFUSE-gate"

    def test_always_on_in_frontmatter(self):
        """SKILL.md frontmatter must have always_on: true."""
        path = SKILL_ROOT / "SKILL.md"
        text = path.read_text(encoding="utf-8")
        parts = text.split("---", 2)
        assert len(parts) >= 3, "Missing frontmatter delimiters"
        frontmatter = parts[1]
        assert "always_on: true" in frontmatter

    def test_version_is_1_1_0(self):
        """SKILL.md version must be 1.1.0."""
        path = SKILL_ROOT / "SKILL.md"
        text = path.read_text(encoding="utf-8")
        parts = text.split("---", 2)
        frontmatter = parts[1]
        assert 'version: "1.1.0"' in frontmatter or "version: '1.1.0'" in frontmatter \
               or "version: 1.1.0" in frontmatter


# ---------------------------------------------------------------------------
# Strategic docs existence
# ---------------------------------------------------------------------------

class TestStrategicDocs:
    """Verify the new strategic docs exist and are non-trivial."""

    @pytest.mark.parametrize("filepath", [
        "CONCEPTS.md",
        "llms.txt",
        "REALIGNMENT/00-overview.md",
        "REALIGNMENT/01-invariants.md",
        "REALIGNMENT/02-decisions-needed.md",
        "docs/solutions/README.md",
        "docs/solutions/_TEMPLATE.md",
    ])
    def test_strategic_doc_exists(self, filepath):
        path = SKILL_ROOT / filepath
        assert path.exists(), f"Missing strategic doc: {filepath}"

    def test_invariants_has_10_invariants(self):
        """REALIGNMENT/01-invariants.md must contain 10 numbered invariants."""
        path = SKILL_ROOT / "REALIGNMENT" / "01-invariants.md"
        text = path.read_text(encoding="utf-8")
        # Match "### I1 — " through "### I10 — "
        count = len(re.findall(r"^###\s+I\d+\s", text, re.MULTILINE))
        assert count >= 10, f"Expected ≥10 invariants, found {count}"

    def test_decisions_needed_has_5_questions(self):
        """REALIGNMENT/02-decisions-needed.md must contain ≥5 questions."""
        path = SKILL_ROOT / "REALIGNMENT" / "02-decisions-needed.md"
        text = path.read_text(encoding="utf-8")
        count = len(re.findall(r"^##\s+Q\d+\.", text, re.MULTILINE))
        assert count >= 5, f"Expected ≥5 questions, found {count}"

    def test_concepts_has_vocabulary_section(self):
        """CONCEPTS.md must define key vocabulary terms."""
        path = SKILL_ROOT / "CONCEPTS.md"
        text = path.read_text(encoding="utf-8")
        for term in ["Triage", "Reuse scan", "Plan-first gate", "REFUSE-gate", "RE-READ CHECK"]:
            assert term in text, f"CONCEPTS.md missing term: {term}"

    @pytest.mark.parametrize("solution_file", [
        "docs/solutions/architecture/hoist-output-contract-to-top-2026-06-21.md",
        "docs/solutions/architecture/re-read-check-before-complete-2026-06-21.md",
        "docs/solutions/architecture/refuse-gate-for-doomed-requests-2026-06-21.md",
        "docs/solutions/architecture/closed-enumeration-enforcement-2026-06-21.md",
        "docs/solutions/architecture/cross-file-consistency-check-2026-06-21.md",
    ])
    def test_solution_entry_exists(self, solution_file):
        path = SKILL_ROOT / solution_file
        assert path.exists(), f"Missing solution entry: {solution_file}"

    @pytest.mark.parametrize("solution_file", [
        "docs/solutions/architecture/hoist-output-contract-to-top-2026-06-21.md",
        "docs/solutions/architecture/re-read-check-before-complete-2026-06-21.md",
        "docs/solutions/architecture/refuse-gate-for-doomed-requests-2026-06-21.md",
        "docs/solutions/architecture/closed-enumeration-enforcement-2026-06-21.md",
        "docs/solutions/architecture/cross-file-consistency-check-2026-06-21.md",
    ])
    def test_solution_entry_has_yaml_frontmatter(self, solution_file):
        """Each solution entry must have YAML frontmatter."""
        path = SKILL_ROOT / solution_file
        text = path.read_text(encoding="utf-8")
        assert text.startswith("---\n"), \
            f"{solution_file} must start with YAML frontmatter (---)"
        parts = text.split("---", 2)
        assert len(parts) >= 3, f"{solution_file} missing frontmatter close"
        frontmatter = parts[1]
        for field in ["title:", "date:", "category:", "tags:"]:
            assert field in frontmatter, \
                f"{solution_file} frontmatter missing field: {field}"


# ---------------------------------------------------------------------------
# New scripts existence
# ---------------------------------------------------------------------------

class TestNewScripts:
    """Verify the 3 new scripts exist and are executable."""

    @pytest.mark.parametrize("script", [
        "scripts/triage_guard.py",
        "scripts/skill_meta.py",
        "scripts/audit_rules.py",
    ])
    def test_script_exists(self, script):
        path = SKILL_ROOT / script
        assert path.exists(), f"Missing script: {script}"

    @pytest.mark.parametrize("script", [
        "scripts/triage_guard.py",
        "scripts/skill_meta.py",
        "scripts/audit_rules.py",
    ])
    def test_script_has_main_guard(self, script):
        """Each script must have `if __name__ == \"__main__\"`."""
        path = SKILL_ROOT / script
        text = path.read_text(encoding="utf-8")
        assert '__name__ == "__main__"' in text, \
            f"{script} missing __main__ guard"

    @pytest.mark.parametrize("script", [
        "scripts/triage_guard.py",
        "scripts/skill_meta.py",
        "scripts/audit_rules.py",
    ])
    def test_script_has_argparse(self, script):
        """Each script must use argparse for CLI."""
        path = SKILL_ROOT / script
        text = path.read_text(encoding="utf-8")
        assert "argparse" in text, f"{script} should use argparse"
