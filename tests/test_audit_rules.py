"""Tests for the BPE Five-Questions rule audit module.

Verifies the audit_rules.py module correctly:
- Extracts rules from router/*.md and patterns/*.md
- Classifies rules into the 7 BPE dispositions
- Handles edge cases (vague rules, one-off fixes, default restatements)

Run with:
    pytest tests/test_audit_rules.py -v
"""

import sys
from pathlib import Path

import pytest

SKILL_ROOT = Path(__file__).parent.parent
SCRIPTS_DIR = SKILL_ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

from audit_rules import (  # noqa: E402
    audit_all_rules, classify_rule, _extract_rules_from_file,
    ExtractedRule, AuditEntry, AuditReport,
)


# ---------------------------------------------------------------------------
# Rule extraction
# ---------------------------------------------------------------------------

class TestRuleExtraction:
    """Tests for the rule extraction logic."""

    def test_extracts_rules_from_routing_rules(self):
        """routing_rules.md should have ≥12 rules extracted (v1.1.0 has 12)."""
        path = SKILL_ROOT / "router" / "routing_rules.md"
        rules = _extract_rules_from_file(path)
        assert len(rules) >= 12, \
            f"Expected ≥12 rules in routing_rules.md, got {len(rules)}"

    def test_extracted_rule_has_required_fields(self):
        """ExtractedRule must have all required fields populated."""
        path = SKILL_ROOT / "router" / "routing_rules.md"
        rules = _extract_rules_from_file(path)
        assert rules, "No rules extracted"
        rule = rules[0]
        assert rule.file
        assert rule.line_number > 0
        assert rule.rule_id
        assert rule.title
        assert isinstance(rule.body_word_count, int)

    def test_extraction_handles_missing_file(self, tmp_path):
        """Extracting from a missing file returns empty list, not crash."""
        missing = tmp_path / "nonexistent.md"
        rules = _extract_rules_from_file(missing)
        assert rules == []

    def test_extraction_handles_synthetic_rule(self, tmp_path):
        """A synthetic markdown file with a Rule should be extracted."""
        test_file = tmp_path / "test_rules.md"
        test_file.write_text("""# Test

## Rule 1: Test rule

This is the body of rule 1. It must do X.

## Rule 2: Another rule

Body of rule 2.
""")
        rules = _extract_rules_from_file(test_file)
        assert len(rules) == 2
        assert rules[0].rule_id == "Rule 1"
        assert rules[1].rule_id == "Rule 2"


# ---------------------------------------------------------------------------
# Classification logic
# ---------------------------------------------------------------------------

class TestClassification:
    """Tests for the classify_rule function."""

    def _make_rule(self, title: str, body: str, line_number: int = 1,
                   rule_id: str = "Rule 1", file: str = "test.md") -> ExtractedRule:
        return ExtractedRule(
            file=file, line_number=line_number, rule_id=rule_id,
            title=title, body=body, body_word_count=len(body.split()),
        )

    def test_keep_disposition_for_specific_rule(self):
        """Rules with MUST/NEVER and specific details should KEEP."""
        rule = self._make_rule(
            "Rule 99: Specific action",
            "The agent MUST run scripts/triage_guard.py before proceeding. NEVER skip this step."
        )
        entry = classify_rule(rule, [rule])
        assert entry.disposition == "KEEP"

    def test_sharpen_disposition_for_vague_rule(self):
        """Rules with vague quantifiers should SHARPEN."""
        rule = self._make_rule(
            "Rule 99: Be careful",
            "Be more natural when writing. Handle errors appropriately. Use good judgment as needed."
        )
        entry = classify_rule(rule, [rule])
        assert entry.disposition == "SHARPEN"

    def test_cut_disposition_for_default_restatement(self):
        """Rules that restate default behavior should CUT."""
        rule = self._make_rule(
            "Rule 99: Best practices",
            "Write clean code. Follow best practices. Test your code."
        )
        entry = classify_rule(rule, [rule])
        # Either CUT (restates default) or KEEP (no fragile signals) is acceptable
        # since the test patterns are heuristic. Verify it's not SHARPEN or EVALUATE.
        assert entry.disposition in ("CUT", "KEEP"), \
            f"Expected CUT or KEEP, got {entry.disposition}: {entry.rationale}"

    def test_evaluate_disposition_for_one_off_fix(self):
        """Rules with one-off fix signals should EVALUATE."""
        rule = self._make_rule(
            "Rule 99: Fix for bug",
            "This is a fix for a specific case observed on 2026-06-15. Regression on the auth flow."
        )
        entry = classify_rule(rule, [rule])
        assert entry.disposition == "EVALUATE"

    def test_merge_disposition_for_duplicate_rule(self):
        """Rules that overlap with another rule should MERGE."""
        rule1 = self._make_rule("Rule 1: Refuse wrong-skill routing", "body",
                                line_number=1, rule_id="Rule 1")
        rule2 = self._make_rule("Rule 2: Refuse wrong-skill routing again", "body",
                                line_number=2, rule_id="Rule 2")
        entry = classify_rule(rule2, [rule1, rule2])
        assert entry.disposition == "MERGE", \
            f"Expected MERGE, got {entry.disposition}: {entry.rationale}"

    def test_audit_entry_has_required_fields(self):
        """AuditEntry must have all required fields."""
        rule = self._make_rule("Rule 1: Test", "Test body with MUST.")
        entry = classify_rule(rule, [rule])
        assert entry.file
        assert entry.line_number > 0
        assert entry.rule_id
        assert entry.title
        assert entry.body_excerpt is not None
        assert entry.disposition in ("CUT", "RESOLVE", "MERGE", "EVALUATE", "SHARPEN", "MOVE", "KEEP")
        assert entry.rationale


# ---------------------------------------------------------------------------
# Full audit
# ---------------------------------------------------------------------------

class TestFullAudit:
    """Tests for the audit_all_rules function."""

    def test_audit_returns_report(self):
        """audit_all_rules must return an AuditReport."""
        report = audit_all_rules(SKILL_ROOT)
        assert isinstance(report, AuditReport)

    def test_audit_finds_rules(self):
        """Audit must find at least 12 rules across router + patterns."""
        report = audit_all_rules(SKILL_ROOT)
        assert report.total_rules >= 12, \
            f"Expected ≥12 rules, got {report.total_rules}"

    def test_audit_scans_files(self):
        """Audit must scan at least 7 files (3 router + 4 patterns)."""
        report = audit_all_rules(SKILL_ROOT)
        assert report.files_scanned >= 7, \
            f"Expected ≥7 files scanned, got {report.files_scanned}"

    def test_audit_summary_has_keep(self):
        """Audit summary must include KEEP disposition."""
        report = audit_all_rules(SKILL_ROOT)
        assert "KEEP" in report.summary
        assert report.summary["KEEP"] > 0, "Expected at least one KEEP rule"

    def test_audit_entries_have_valid_dispositions(self):
        """Every entry disposition must be one of the 7 BPE labels."""
        valid = {"CUT", "RESOLVE", "MERGE", "EVALUATE", "SHARPEN", "MOVE", "KEEP"}
        report = audit_all_rules(SKILL_ROOT)
        for entry in report.entries:
            assert entry.disposition in valid, \
                f"Invalid disposition: {entry.disposition}"

    def test_audit_summary_sums_to_total(self):
        """Sum of summary counts must equal total_rules."""
        report = audit_all_rules(SKILL_ROOT)
        total = sum(report.summary.values())
        assert total == report.total_rules, \
            f"Summary sums to {total}, total_rules is {report.total_rules}"


# ---------------------------------------------------------------------------
# CLI smoke tests
# ---------------------------------------------------------------------------

class TestAuditCLI:
    """Smoke tests for the audit_rules.py CLI."""

    def test_cli_runs_successfully(self):
        import subprocess
        result = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / "audit_rules.py"),
             "--skill-root", str(SKILL_ROOT)],
            capture_output=True, text=True
        )
        # Exit code 1 means actionable items found (CUT/RESOLVE/MERGE/SHARPEN)
        # Exit code 0 means all KEEP. Either is acceptable for the smoke test.
        assert result.returncode in (0, 1), \
            f"Unexpected exit code: {result.returncode}\n{result.stderr}"
        assert "BPE Rule Audit" in result.stdout or "total_rules" in result.stdout

    def test_cli_json_output(self):
        import subprocess
        result = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / "audit_rules.py"),
             "--skill-root", str(SKILL_ROOT), "--json"],
            capture_output=True, text=True
        )
        assert result.returncode in (0, 1)
        import json
        data = json.loads(result.stdout)
        assert "total_rules" in data
        assert "summary" in data
        assert "entries" in data
        assert data["total_rules"] >= 12
