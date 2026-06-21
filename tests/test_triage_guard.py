"""Test suite for the triage_guard.py REFUSE-gate module.

Covers:
- All 4 doomed-request classes (positive matches)
- Qualifier bypass (request with spec/acceptance criteria is NOT doomed)
- Env var bypass (AGENT_ACCELERATOR_SKIP_GUARD=1)
- CLI behavior (JSON output, exit codes)
- Edge cases (empty input, no match, multi-class precedence)

Run with:
    pytest tests/test_triage_guard.py -v
"""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

SKILL_ROOT = Path(__file__).parent.parent
SCRIPTS_DIR = SKILL_ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

from triage_guard import check_request, GuardResult, DoomedClass, _CLASSES  # noqa: E402


# ---------------------------------------------------------------------------
# Class 1: implement-without-spec
# ---------------------------------------------------------------------------

class TestClass1ImplementWithoutSpec:
    """Tests for the 'implement X with no spec' doomed class."""

    @pytest.mark.parametrize("request_text", [
        "implement a notes app",
        "build a todo feature",
        "add a search component to the system",
        "create a new api endpoint",
        "develop a user service",
        "make me a notes app",
    ])
    def test_matches_implement_patterns(self, request_text):
        """Each of these should match Class 1."""
        result = check_request(request_text)
        assert result is not None, f"Expected Class 1 match for: {request_text}"
        assert result.class_id == 1
        assert result.class_name == "implement-without-spec"

    @pytest.mark.parametrize("qualified_request", [
        "implement a notes app with these acceptance criteria: ...",
        "build a todo feature, spec attached",
        "add a search component to src/search/, specifically the SearchBar",
        "create a new api endpoint, target file: src/api/users.py",
        "develop a user service as a developer I want to ...",
        "implement a notes app given X when Y then Z",
        "implement a notes app should return 200 on success",
    ])
    def test_qualifiers_prevent_refuse(self, qualified_request):
        """Requests with specifiers should NOT be refused."""
        result = check_request(qualified_request)
        # Either no match, or matched a different class — but NOT Class 1
        if result is not None:
            assert result.class_id != 1, \
                f"Request with qualifier should not match Class 1: {qualified_request}"

    def test_refuse_message_format(self):
        """REFUSE message must follow the structured format."""
        result = check_request("implement a notes app")
        assert result.refuse_message is not None
        assert "[agent-accelerator] REFUSE:" in result.refuse_message
        assert "Class 1" in result.refuse_message
        assert "implement-without-spec" in result.refuse_message
        assert "Ask the user for:" in result.refuse_message
        assert "AGENT_ACCELERATOR_SKIP_GUARD=1" in result.refuse_message

    def test_missing_input_required_in_message(self):
        """REFUSE message must include the required missing input."""
        result = check_request("implement a notes app")
        assert "acceptance criteria" in result.refuse_message.lower()
        assert "target file" in result.refuse_message.lower()


# ---------------------------------------------------------------------------
# Class 2: review-entire-repo
# ---------------------------------------------------------------------------

class TestClass2ReviewEntireRepo:
    """Tests for the 'review this repo' doomed class."""

    @pytest.mark.parametrize("request_text", [
        "review this repo",
        "review the entire codebase",
        "review the whole project",
        "code review this repository",
        "review everything",
        "review all the code",
    ])
    def test_matches_review_patterns(self, request_text):
        """Each of these should match Class 2."""
        result = check_request(request_text)
        assert result is not None, f"Expected Class 2 match for: {request_text}"
        assert result.class_id == 2
        assert result.class_name == "review-entire-repo"

    @pytest.mark.parametrize("qualified_request", [
        "review this repo for security",
        "review the codebase, focus area: authentication",
        "review this repo, scope: src/api/",
        "review the codebase for performance",
        "review this repo, specific file: src/auth/login.py",
    ])
    def test_qualifiers_prevent_refuse(self, qualified_request):
        """Reviews with scope should NOT be refused."""
        result = check_request(qualified_request)
        if result is not None:
            assert result.class_id != 2


# ---------------------------------------------------------------------------
# Class 3: tests-for-everything
# ---------------------------------------------------------------------------

class TestClass3TestsForEverything:
    """Tests for the 'write tests for everything' doomed class."""

    @pytest.mark.parametrize("request_text", [
        "write tests for everything",
        "write tests for all of the code",
        "write tests for the whole repo",
        "add test coverage to everything",
        "add tests to all modules",
        "100% test coverage",
        "full test coverage",
        "complete test coverage",
        "test everything",
        "test all the things",
    ])
    def test_matches_tests_patterns(self, request_text):
        """Each of these should match Class 3."""
        result = check_request(request_text)
        assert result is not None, f"Expected Class 3 match for: {request_text}"
        assert result.class_id == 3
        assert result.class_name == "tests-for-everything"

    @pytest.mark.parametrize("qualified_request", [
        "write tests for src/auth/login.py",
        "write tests for tests/test_foo.py",
        "write tests for the user_service.py module",
        "add tests, target file: src/api/users.py",
        "write tests, target module: auth",
    ])
    def test_qualifiers_prevent_refuse(self, qualified_request):
        """Test requests with target file should NOT be refused."""
        result = check_request(qualified_request)
        if result is not None:
            assert result.class_id != 3


# ---------------------------------------------------------------------------
# Class 4: fix-all-the-bugs
# ---------------------------------------------------------------------------

class TestClass4FixAllTheBugs:
    """Tests for the 'fix all the bugs' doomed class."""

    @pytest.mark.parametrize("request_text", [
        "fix all the bugs",
        "fix all the issues",
        "fix all the errors",
        "fix all the defects",
        "fix all the problems",
        "fix everything",
        "fix all of them",
        "resolve all the bugs",
        "address all the issues",
        "clean up all the bugs",
        "clean up all the issues",
    ])
    def test_matches_fix_patterns(self, request_text):
        """Each of these should match Class 4."""
        result = check_request(request_text)
        assert result is not None, f"Expected Class 4 match for: {request_text}"
        assert result.class_id == 4
        assert result.class_name == "fix-all-the-bugs"

    @pytest.mark.parametrize("qualified_request", [
        "fix all the bugs in src/auth/",
        "fix BUG-123 and BUG-456",
        "fix issue #42",
        "fix all the bugs, repro steps: ...",
        "fix all the bugs, stack trace: ...",
        "fix all the bugs, specific bug: login fails on Chrome",
        "fix all the errors in tests/",
    ])
    def test_qualifiers_prevent_refuse(self, qualified_request):
        """Fix requests with bug list or repro should NOT be refused."""
        result = check_request(qualified_request)
        if result is not None:
            assert result.class_id != 4


# ---------------------------------------------------------------------------
# Env var bypass
# ---------------------------------------------------------------------------

class TestEnvVarBypass:
    """Tests for the AGENT_ACCELERATOR_SKIP_GUARD bypass."""

    def test_bypass_with_env_var_1(self, monkeypatch):
        """AGENT_ACCELERATOR_SKIP_GUARD=1 bypasses the gate."""
        monkeypatch.setenv("AGENT_ACCELERATOR_SKIP_GUARD", "1")
        result = check_request("implement a notes app")
        assert result is None, "Should bypass with env var=1"

    def test_bypass_with_env_var_true(self, monkeypatch):
        """AGENT_ACCELERATOR_SKIP_GUARD=true bypasses the gate."""
        monkeypatch.setenv("AGENT_ACCELERATOR_SKIP_GUARD", "true")
        result = check_request("implement a notes app")
        assert result is None

    def test_bypass_with_env_var_yes(self, monkeypatch):
        """AGENT_ACCELERATOR_SKIP_GUARD=yes bypasses the gate."""
        monkeypatch.setenv("AGENT_ACCELERATOR_SKIP_GUARD", "yes")
        result = check_request("implement a notes app")
        assert result is None

    def test_no_bypass_with_env_var_0(self, monkeypatch):
        """AGENT_ACCELERATOR_SKIP_GUARD=0 does NOT bypass."""
        monkeypatch.setenv("AGENT_ACCELERATOR_SKIP_GUARD", "0")
        result = check_request("implement a notes app")
        assert result is not None, "Should NOT bypass with env var=0"

    def test_no_bypass_without_env_var(self, monkeypatch):
        """No env var means no bypass."""
        monkeypatch.delenv("AGENT_ACCELERATOR_SKIP_GUARD", raising=False)
        result = check_request("implement a notes app")
        assert result is not None


# ---------------------------------------------------------------------------
# Edge cases
# ---------------------------------------------------------------------------

class TestEdgeCases:
    """Tests for edge cases and boundary conditions."""

    def test_empty_request_returns_none(self):
        """Empty string should return None (no match)."""
        assert check_request("") is None

    def test_whitespace_request_returns_none(self):
        """Whitespace-only string should return None."""
        assert check_request("   ") is None

    def test_unrelated_request_returns_none(self):
        """A normal well-specified request should return None."""
        result = check_request("Add a --verbose flag to the CLI tool")
        assert result is None

    def test_conversational_request_returns_none(self):
        """Conversational requests should return None."""
        assert check_request("What is the capital of France?") is None
        assert check_request("How are you?") is None

    def test_first_match_wins(self):
        """If multiple classes match, the first one in _CLASSES wins."""
        # "implement a notes app, fix all the bugs in it" — matches Class 1 (implement)
        # AND Class 4 (fix all the bugs). Class 1 should win (first in _CLASSES).
        text = "implement a notes app, then fix all the bugs in it"
        result = check_request(text)
        assert result is not None, "Should match at least one class"
        # Class 1 should win because it's first in _CLASSES
        assert result.class_id == 1, \
            f"Expected Class 1 (first match), got Class {result.class_id}"

    def test_result_has_all_fields(self):
        """GuardResult must have all fields populated when matched."""
        result = check_request("implement a notes app")
        assert result.matched is True
        assert result.class_id is not None
        assert result.class_name is not None
        assert result.description is not None
        assert result.missing_input_required is not None
        assert result.refuse_message is not None

    def test_class_count_is_4(self):
        """There must be exactly 4 doomed classes defined."""
        assert len(_CLASSES) == 4

    def test_all_classes_have_distinct_ids(self):
        """Each class must have a unique class_id."""
        ids = [c.class_id for c in _CLASSES]
        assert len(ids) == len(set(ids)), "Duplicate class_ids"

    def test_all_classes_have_qualifiers(self):
        """Each class must have at least one qualifier pattern."""
        for cls in _CLASSES:
            assert len(cls.qualifiers) > 0, \
                f"Class {cls.class_id} has no qualifiers"


# ---------------------------------------------------------------------------
# CLI tests
# ---------------------------------------------------------------------------

class TestTriageGuardCLI:
    """Tests for the triage_guard.py CLI interface."""

    def test_cli_json_output_matched(self):
        """CLI --json on a matched request returns valid JSON with matched=true."""
        result = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / "triage_guard.py"),
             "implement a notes app", "--json"],
            capture_output=True, text=True
        )
        assert result.returncode == 1  # matched = exit 1
        data = json.loads(result.stdout)
        assert data["matched"] is True
        assert data["class_id"] == 1
        assert "refuse_message" in data

    def test_cli_json_output_not_matched(self):
        """CLI --json on an unmatched request returns matched=false."""
        result = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / "triage_guard.py"),
             "What is the capital of France?", "--json"],
            capture_output=True, text=True
        )
        assert result.returncode == 0  # not matched = exit 0
        data = json.loads(result.stdout)
        assert data["matched"] is False

    def test_cli_human_output_matched(self):
        """CLI without --json on matched request prints refuse message."""
        result = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / "triage_guard.py"),
             "implement a notes app"],
            capture_output=True, text=True
        )
        assert result.returncode == 1
        assert "[agent-accelerator] REFUSE:" in result.stdout

    def test_cli_human_output_not_matched(self):
        """CLI without --json on unmatched request prints OK."""
        result = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / "triage_guard.py"),
             "Tell me about France"],
            capture_output=True, text=True
        )
        assert result.returncode == 0
        assert "OK" in result.stdout

    def test_cli_env_var_bypass(self):
        """CLI respects AGENT_ACCELERATOR_SKIP_GUARD=1."""
        env = os.environ.copy()
        env["AGENT_ACCELERATOR_SKIP_GUARD"] = "1"
        result = subprocess.run(
            [sys.executable, str(SCRIPTS_DIR / "triage_guard.py"),
             "implement a notes app", "--json"],
            capture_output=True, text=True, env=env
        )
        assert result.returncode == 0  # bypassed = exit 0
        data = json.loads(result.stdout)
        assert data["matched"] is False
