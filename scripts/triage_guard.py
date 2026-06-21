#!/usr/bin/env python3
"""Triage guard — REFUSE-gate for doomed request classes.

Inspection-only module that classifies a user request against known doomed
patterns. If a match is found, returns a structured REFUSE message the agent
emits to the user instead of starting work. Inspired by the
`last30days-skill` `lib/preflight.py` REFUSE-gate pattern.

Usage (CLI):
    python3 triage_guard.py "<request text>"
    python3 triage_guard.py "<request text>" --json
    AGENT_ACCELERATOR_SKIP_GUARD=1 python3 triage_guard.py "<request text>"  # bypass

Usage (library):
    from triage_guard import check_request
    result = check_request("implement a notes app")
    if result:
        print(result.refuse_message)

Exit codes:
    0  — request is fine, proceed
    1  — request matched a doomed class, REFUSE message printed to stdout
    2  — invalid arguments / usage error
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from dataclasses import dataclass, asdict
from typing import Optional


# ---------------------------------------------------------------------------
# Doomed-request classes
# ---------------------------------------------------------------------------

@dataclass
class DoomedClass:
    """A known doomed request class."""
    class_id: int
    name: str
    description: str
    patterns: list[re.Pattern]
    qualifiers: list[re.Pattern]  # if any qualifier matches, don't refuse
    missing_input_required: str


# Qualifiers that, if present, mean the request is NOT doomed even if the
# pattern matches. E.g. "implement X with acceptance criteria Y" is fine.
_QUALIFIER_PATTERNS = [
    re.compile(r"\bacceptance\s+criteri", re.I),
    re.compile(r"\bspec\b", re.I),
    re.compile(r"\bspecific", re.I),
    re.compile(r"\btarget\s+(file|module|path|component)", re.I),
    re.compile(r"\bfile\s+path\b", re.I),
    re.compile(r"\bas\s+(a\s+)?(user|developer|engineer)\b", re.I),  # user story
    re.compile(r"\bshould\s+(be|do|return)", re.I),  # acceptance-style
    re.compile(r"\bgiven\s+.+\bwhen\s+.+\bthen\s+", re.I | re.S),  # Gherkin
    re.compile(r"\bBUG-\d+\b|\b#\d+\b", re.I),  # bug references
    re.compile(r"\breproduc", re.I),  # repro steps
    re.compile(r"\btests?\s+for\s+(test_|tests?/|src/)", re.I),  # explicit path
    re.compile(r"\breview\s+(only\s+)?(file|src|tests?|api|component|module)\b", re.I),
]


_CLASSES: list[DoomedClass] = [
    DoomedClass(
        class_id=1,
        name="implement-without-spec",
        description=(
            '"implement X" / "build X" / "add feature X" with no acceptance '
            "criteria, target file, or spec. The agent will guess scope and "
            "produce a generic implementation the user has to redo."
        ),
        patterns=[
            re.compile(r"\b(implement|build|add|create|develop)\b\s+(a|an|the)?\s*\w+\s+(app|feature|module|component|system|service|api|function|class|endpoint|page|tool|script)", re.I),
            re.compile(r"\bmake\s+(me\s+)?(a|an)\s+\w+\s+(app|feature|tool|service|component|module|page)", re.I),
            re.compile(r"\b(implement|build|create|develop)\s+(a|an|the)\s+(notes|todo|chat|login|auth|user|admin|dashboard|search)\s+(app|feature|tool|service|api)", re.I),
        ],
        qualifiers=_QUALIFIER_PATTERNS,
        missing_input_required=(
            "acceptance criteria (what should it do, specifically?) AND "
            "target file or module path (where should it live?)"
        ),
    ),
    DoomedClass(
        class_id=2,
        name="review-entire-repo",
        description=(
            '"review this repo" / "review the codebase" with no file list or '
            "focus area. The agent will skim everything, find nothing, and "
            "produce a generic review."
        ),
        patterns=[
            re.compile(r"\breview\s+(this|the|entire|whole|all)\s+(repo|repository|codebase|project|code|files|things)\b", re.I),
            re.compile(r"\breview\s+(this|the)\s+(entire|whole)\s+(repo|repository|codebase|project|code)\b", re.I),
            re.compile(r"\breview\s+(everything|all\s+(of\s+)?(it|the\s+code))\b", re.I),
            re.compile(r"\bcode\s+review\s+(this|the|entire|whole)\s+(repo|repository|codebase|project)\b", re.I),
        ],
        qualifiers=[
            re.compile(r"\b(focus|focus\s+area|scope|specific\s+file|file\s+list|directory|module|component|path)\b", re.I),
            re.compile(r"\bfor\s+(security|performance|accessibility|api\s+design|error\s+handling)\b", re.I),
            re.compile(r"\b(src/|tests?/|api/|components/|lib/)", re.I),
        ],
        missing_input_required=(
            "file list OR focus area (e.g. 'review src/auth/ for security') "
            "OR specific concern (e.g. 'review for performance')"
        ),
    ),
    DoomedClass(
        class_id=3,
        name="tests-for-everything",
        description=(
            '"write tests for everything" / "add test coverage" with no target '
            "module. The agent will scan everything and produce shallow tests "
            "everywhere instead of deep tests where it matters."
        ),
        patterns=[
            re.compile(r"\bwrite\s+tests?\s+for\s+(everything|all\s+(of\s+)?(it|the\s+code|the\s+module)|the\s+whole\s+(repo|codebase))\b", re.I),
            re.compile(r"\badd\s+(test\s+coverage|tests?)\s+(to\s+)?(everything|all|the\s+whole|entire)\b", re.I),
            re.compile(r"\b(100\s*%|full|complete)\s+(test\s+)?coverage\b", re.I),
            re.compile(r"\btest\s+(everything|all\s+the\s+things|all\s+files)\b", re.I),
        ],
        qualifiers=[
            re.compile(r"\b(src/|tests?/|api/|components/|lib/|file\s*[:=]\s|module\s*[:=]\s)", re.I),
            re.compile(r"\bfor\s+(the\s+)?\w+\.(py|js|ts|tsx|jsx|go|rs|java|rb|php)\b", re.I),
            re.compile(r"\btarget\s+(file|module|path|class|function)", re.I),
        ],
        missing_input_required=(
            "target file or module path (e.g. 'write tests for src/auth/login.py') "
            "OR specific behavior to test"
        ),
    ),
    DoomedClass(
        class_id=4,
        name="fix-all-the-bugs",
        description=(
            '"fix all the bugs" / "fix all the issues" with no bug list or '
            "repro steps. The agent will guess what 'all the bugs' means and "
            "either fix nothing or break working code."
        ),
        patterns=[
            re.compile(r"\bfix\s+(all\s+the\s+)?(bugs|issues|errors|defects|problems)\b", re.I),
            re.compile(r"\b(fix|resolve|address)\s+(everything|all\s+(of\s+)?them|all\s+(the\s+)?(bugs|issues))\b", re.I),
            re.compile(r"\bclean\s+up\s+(all\s+the\s+)?(bugs|issues|errors)\b", re.I),
        ],
        qualifiers=[
            re.compile(r"\b(BUG-?\d+|#\d+|issue\s*#?\s*\d+|ticket\s*#?\s*\d+)", re.I),
            re.compile(r"\breproduc|\brepro\s|\bsteps\s+to\s+reproduce|stack\s+trace|error\s+message|error\s+log", re.I),
            re.compile(r"\b(in|of|for)\s+(src/|tests?/|api/|components/|lib/)", re.I),
            re.compile(r"\bspecific\s+(bug|issue|error)", re.I),
        ],
        missing_input_required=(
            "bug list (e.g. 'fix BUG-123 and BUG-456') OR repro steps for "
            "specific bugs OR error messages with stack traces"
        ),
    ),
]


# ---------------------------------------------------------------------------
# Result type
# ---------------------------------------------------------------------------

@dataclass
class GuardResult:
    """Result of checking a request against doomed classes."""
    matched: bool
    class_id: Optional[int]
    class_name: Optional[str]
    description: Optional[str]
    missing_input_required: Optional[str]
    refuse_message: Optional[str]


# ---------------------------------------------------------------------------
# Core check logic
# ---------------------------------------------------------------------------

def _has_qualifier(text: str, qualifiers: list[re.Pattern]) -> bool:
    """True if any qualifier pattern matches the text."""
    return any(q.search(text) for q in qualifiers)


def _build_refuse_message(cls: DoomedClass, request: str) -> str:
    """Build the structured REFUSE message for a matched class."""
    return (
        f"[agent-accelerator] REFUSE: request matches Class {cls.class_id} "
        f"({cls.name}).\n"
        f"\n"
        f"Request: \"{request[:200]}{'...' if len(request) > 200 else ''}\"\n"
        f"\n"
        f"Why this is doomed: {cls.description}\n"
        f"\n"
        f"Ask the user for: {cls.missing_input_required}\n"
        f"\n"
        f"Then re-run with the enriched request. If the user insists 'just do "
        f"it anyway', re-invoke with AGENT_ACCELERATOR_SKIP_GUARD=1 to bypass "
        f"this gate.\n"
    )


def check_request(request: str) -> Optional[GuardResult]:
    """Check a request against known doomed classes.

    Args:
        request: the user's request text

    Returns:
        GuardResult if matched, None if request is fine.
    """
    if not request or not request.strip():
        return None

    # Bypass via env var
    if os.environ.get("AGENT_ACCELERATOR_SKIP_GUARD", "").lower() in ("1", "true", "yes"):
        return None

    for cls in _CLASSES:
        if any(p.search(request) for p in cls.patterns):
            # Check qualifiers — if any match, this request is NOT doomed
            if _has_qualifier(request, cls.qualifiers):
                continue
            return GuardResult(
                matched=True,
                class_id=cls.class_id,
                class_name=cls.name,
                description=cls.description,
                missing_input_required=cls.missing_input_required,
                refuse_message=_build_refuse_message(cls, request),
            )

    return None


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main() -> int:
    parser = argparse.ArgumentParser(
        description="Triage guard — REFUSE-gate for doomed request classes."
    )
    parser.add_argument(
        "request",
        help="The user request text to check"
    )
    parser.add_argument(
        "--json", action="store_true",
        help="Output as JSON (default: human-readable)"
    )
    args = parser.parse_args()

    result = check_request(args.request)

    if result is None:
        if args.json:
            print(json.dumps({"matched": False, "refuse_message": None}))
        else:
            print("[agent-accelerator] OK: request does not match any doomed class.")
        return 0

    if args.json:
        print(json.dumps(asdict(result), indent=2))
    else:
        print(result.refuse_message)
    return 1


if __name__ == "__main__":
    sys.exit(main())
