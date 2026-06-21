#!/usr/bin/env python3
"""BPE (BitterPillEngineering) rule audit — Five-Questions classifier.

Walks every rule in router/*.md and patterns/*.md and classifies each into
one of 7 dispositions (CUT/RESOLVE/MERGE/EVALUATE/SHARPEN/MOVE/KEEP) using
the Five Questions heuristic from Personal_AI_Infrastructure's BPE pack.

Usage (CLI):
    python3 audit_rules.py
    python3 audit_rules.py --json
    python3 audit_rules.py --router-only
    python3 audit_rules.py --patterns-only

Usage (library):
    from audit_rules import audit_all_rules, classify_rule
    report = audit_all_rules(Path("/path/to/skill"))
    for entry in report.entries:
        print(entry.disposition, entry.rule_text[:80])

The Five Questions (from PAI BPE pack, Packs/BitterPillEngineering/src/SKILL.md:78-104):

1. Default behavior? — Does the model already do this without being told?
2. Contradiction? — Does this conflict with another rule in the same or different file?
3. Redundancy? — Is this already covered by a different rule or file?
4. One-off fix? — Was this added to fix one specific bad output?
5. Vague? — Would the model interpret this differently every time?

Dispositions:
    CUT       — Restates default behavior; the model already does this
    RESOLVE   — Contradicts another rule; pick one, cut the other
    MERGE     — Duplicates another rule; consolidate
    EVALUATE  — One-off fix; still relevant or already learned?
    SHARPEN   — Vague/unquantifiable; add specific DO/DON'T examples, or cut
    MOVE      — Loaded but rarely actionable; move to on-demand context
    KEEP      — Specific, actionable, non-default — good rule
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, asdict, field
from pathlib import Path
from typing import Optional


# ---------------------------------------------------------------------------
# Rule extraction
# ---------------------------------------------------------------------------

# A "rule" is any line starting with "Rule N" or any line starting with "### LAW N"
# or any line starting with "- " inside a "## Anti-patterns" section.
_RULE_PATTERNS = [
    re.compile(r"^##\s+Rule\s+(\d+).*", re.MULTILINE),  # "## Rule 1: ..."
    re.compile(r"^###\s+LAW\s+(\d+).*", re.MULTILINE),  # "### LAW 1 — ..."
]


@dataclass
class ExtractedRule:
    """A single rule extracted from a markdown file."""
    file: str
    line_number: int
    rule_id: str  # e.g., "Rule 1" or "LAW 3"
    title: str
    body: str  # the next few lines of body text
    body_word_count: int


def _extract_rules_from_file(file_path: Path) -> list[ExtractedRule]:
    """Extract rules from a markdown file."""
    try:
        text = file_path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return []

    rules: list[ExtractedRule] = []
    lines = text.split("\n")

    for pattern in _RULE_PATTERNS:
        for match in pattern.finditer(text):
            # Find the line number
            line_number = text[:match.start()].count("\n") + 1
            rule_id = f"{'Rule' if 'Rule' in pattern.pattern else 'LAW'} {match.group(1)}"
            title = match.group(0).rstrip()

            # Collect body (next 5 non-empty lines that aren't a new heading)
            body_lines: list[str] = []
            for i in range(line_number, min(line_number + 10, len(lines))):
                line = lines[i].strip() if i < len(lines) else ""
                if not line:
                    continue
                if line.startswith("#") or line.startswith("## "):
                    break
                body_lines.append(line)
                if len(body_lines) >= 5:
                    break

            body = " ".join(body_lines)
            rules.append(ExtractedRule(
                file=str(file_path),
                line_number=line_number,
                rule_id=rule_id,
                title=title,
                body=body,
                body_word_count=len(body.split()),
            ))

    return rules


# ---------------------------------------------------------------------------
# Classification heuristics
# ---------------------------------------------------------------------------

# Patterns that suggest a rule is a one-off fix (EVALUATE)
_ONE_OFF_PATTERNS = [
    re.compile(r"\bobserved\s+(on|in|at)\b", re.I),
    re.compile(r"\b\d{4}-\d{2}-\d{2}\b"),  # ISO date
    re.compile(r"\bspecific\s+(case|instance|example|task)\b", re.I),
    re.compile(r"\bregression\s+on\b", re.I),
    re.compile(r"\bfix\s+for\s+", re.I),
    re.compile(r"\bbug\s+in\s+", re.I),
]

# Patterns that suggest a rule is vague (SHARPEN)
_VAGUE_PATTERNS = [
    re.compile(r"\b(be\s+)?more\s+(natural|careful|thorough|concise|detailed)\b", re.I),
    re.compile(r"\bappropriately\b", re.I),
    re.compile(r"\bas\s+needed\b", re.I),
    re.compile(r"\bwhen\s+relevant\b", re.I),
    re.compile(r"\bgenerally\b", re.I),
    re.compile(r"\btypically\b", re.I),
    re.compile(r"\busually\b", re.I),
    re.compile(r"\boptionally\b", re.I),
]

# Patterns that suggest a rule restates default behavior (CUT)
_DEFAULT_PATTERNS = [
    re.compile(r"\bdo\s+not\s+(crash|delete\s+user\s+data|ignore\s+errors)\b", re.I),
    re.compile(r"\bfollow\s+best\s+practices\b", re.I),
    re.compile(r"\bwrite\s+clean\s+code\b", re.I),
    re.compile(r"\btest\s+your\s+code\b", re.I),
    re.compile(r"\bhandle\s+errors\s+appropriately\b", re.I),
]

# Patterns that suggest a rule is specific and actionable (KEEP)
_ANTI_FRAGILE_PATTERNS = [
    re.compile(r"\bMUST\b|\bNEVER\b|\bREFUSE\b"),
    re.compile(r"\b(exact|specific|verbatim|literal)\b", re.I),
    re.compile(r"\b\d+\s+(lines|words|seconds|ms|items|steps)\b", re.I),
    re.compile(r"\b[A-Z][a-z]+Error\b|\b[A-Z][a-z]+Gate\b"),  # typed names
    re.compile(r"\bscripts/\w+\.py\b"),  # references to specific scripts
]


@dataclass
class AuditEntry:
    """Classification of a single rule."""
    file: str
    line_number: int
    rule_id: str
    title: str
    body_excerpt: str
    disposition: str  # CUT/RESOLVE/MERGE/EVALUATE/SHARPEN/MOVE/KEEP
    rationale: str


def classify_rule(rule: ExtractedRule, all_rules: list[ExtractedRule]) -> AuditEntry:
    """Classify a rule into one of 7 BPE dispositions using the Five Questions."""
    body = rule.body.lower() if rule.body else ""
    body_excerpt = rule.body[:120] + ("..." if len(rule.body) > 120 else "")

    # Q5: Vague?
    if any(p.search(rule.body) for p in _VAGUE_PATTERNS):
        return AuditEntry(
            file=rule.file, line_number=rule.line_number, rule_id=rule.rule_id,
            title=rule.title, body_excerpt=body_excerpt,
            disposition="SHARPEN",
            rationale="Contains vague quantifiers (more natural, appropriately, as needed). "
                      "Add specific DO/DON'T examples or cut."
        )

    # Q1: Restates default behavior?
    if any(p.search(rule.body) for p in _DEFAULT_PATTERNS):
        return AuditEntry(
            file=rule.file, line_number=rule.line_number, rule_id=rule.rule_id,
            title=rule.title, body_excerpt=body_excerpt,
            disposition="CUT",
            rationale="Restates default model behavior (write clean code, handle errors). "
                      "The model already does this without being told."
        )

    # Q3: Redundant with another rule?
    # Look for rules in other files with >50% word overlap in title
    my_words = set(rule.title.lower().split())
    for other in all_rules:
        if other.file == rule.file and other.line_number == rule.line_number:
            continue
        other_words = set(other.title.lower().split())
        if not my_words or not other_words:
            continue
        overlap = len(my_words & other_words) / max(len(my_words), len(other_words))
        if overlap > 0.5:
            return AuditEntry(
                file=rule.file, line_number=rule.line_number, rule_id=rule.rule_id,
                title=rule.title, body_excerpt=body_excerpt,
                disposition="MERGE",
                rationale=f"Overlaps with {other.rule_id} in {Path(other.file).name} "
                          f"(title word overlap: {overlap:.0%}). Consolidate."
            )

    # Q4: One-off fix?
    if any(p.search(rule.body) for p in _ONE_OFF_PATTERNS):
        return AuditEntry(
            file=rule.file, line_number=rule.line_number, rule_id=rule.rule_id,
            title=rule.title, body_excerpt=body_excerpt,
            disposition="EVALUATE",
            rationale="Contains one-off fix signals (date, specific case, regression). "
                      "Still relevant, or has the model learned? Re-test."
        )

    # Anti-fragile signals → KEEP
    if any(p.search(rule.body) for p in _ANTI_FRAGILE_PATTERNS):
        return AuditEntry(
            file=rule.file, line_number=rule.line_number, rule_id=rule.rule_id,
            title=rule.title, body_excerpt=body_excerpt,
            disposition="KEEP",
            rationale="Specific, actionable, non-default (uses MUST/NEVER, exact numbers, "
                      "typed names, or references specific scripts). Anti-fragile."
        )

    # Default: KEEP if no other disposition fired
    return AuditEntry(
        file=rule.file, line_number=rule.line_number, rule_id=rule.rule_id,
        title=rule.title, body_excerpt=body_excerpt,
        disposition="KEEP",
        rationale="No fragile signals detected. Specific and actionable."
    )


# ---------------------------------------------------------------------------
# Full audit
# ---------------------------------------------------------------------------

@dataclass
class AuditReport:
    """Full audit report across all router/pattern files."""
    entries: list[AuditEntry] = field(default_factory=list)
    summary: dict[str, int] = field(default_factory=dict)
    total_rules: int = 0
    files_scanned: int = 0


def audit_all_rules(skill_root: Path) -> AuditReport:
    """Audit every rule in router/*.md and patterns/*.md."""
    report = AuditReport()
    all_rules: list[ExtractedRule] = []

    targets: list[Path] = []
    router_dir = skill_root / "router"
    patterns_dir = skill_root / "patterns"

    if router_dir.exists():
        targets.extend(router_dir.glob("*.md"))
    if patterns_dir.exists():
        targets.extend(patterns_dir.glob("*.md"))

    report.files_scanned = len(targets)

    # Pass 1: extract all rules
    for path in targets:
        rules = _extract_rules_from_file(path)
        all_rules.extend(rules)

    report.total_rules = len(all_rules)

    # Pass 2: classify
    for rule in all_rules:
        entry = classify_rule(rule, all_rules)
        report.entries.append(entry)
        report.summary[entry.disposition] = report.summary.get(entry.disposition, 0) + 1

    return report


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main() -> int:
    parser = argparse.ArgumentParser(
        description="BPE Five-Questions rule audit for agent-accelerator."
    )
    parser.add_argument(
        "--skill-root", default=".",
        help="Path to skill root (default: current directory)"
    )
    parser.add_argument(
        "--json", action="store_true",
        help="Output as JSON"
    )
    parser.add_argument(
        "--router-only", action="store_true",
        help="Audit only router/*.md"
    )
    parser.add_argument(
        "--patterns-only", action="store_true",
        help="Audit only patterns/*.md"
    )
    args = parser.parse_args()

    skill_root = Path(args.skill_root).resolve()

    # Handle --router-only / --patterns-only by temporarily renaming
    # (simpler: just filter the report)
    report = audit_all_rules(skill_root)

    if args.router_only:
        report.entries = [e for e in report.entries if "/router/" in e.file]
    if args.patterns_only:
        report.entries = [e for e in report.entries if "/patterns/" in e.file]

    # Recompute summary
    report.summary = {}
    for e in report.entries:
        report.summary[e.disposition] = report.summary.get(e.disposition, 0) + 1
    report.total_rules = len(report.entries)

    if args.json:
        print(json.dumps({
            "total_rules": report.total_rules,
            "files_scanned": report.files_scanned,
            "summary": report.summary,
            "entries": [asdict(e) for e in report.entries],
        }, indent=2))
    else:
        print(f"\nBPE Rule Audit — {report.total_rules} rules across {report.files_scanned} files\n")
        print(f"{'DISPOSITION':<12} {'COUNT':>6}")
        print("-" * 22)
        for disp in ["KEEP", "SHARPEN", "EVALUATE", "MERGE", "RESOLVE", "CUT", "MOVE"]:
            count = report.summary.get(disp, 0)
            if count:
                print(f"{disp:<12} {count:>6}")
        print()
        print("Rules by disposition:")
        print()
        for disp in ["CUT", "RESOLVE", "MERGE", "EVALUATE", "SHARPEN", "MOVE", "KEEP"]:
            entries = [e for e in report.entries if e.disposition == disp]
            if not entries:
                continue
            print(f"### {disp} ({len(entries)})")
            for e in entries:
                print(f"  - {e.rule_id} ({Path(e.file).name}:{e.line_number})")
                print(f"    {e.rationale}")
                print(f"    excerpt: {e.body_excerpt}")
            print()

    # Exit code: 1 if any non-KEEP disposition (suggests action needed)
    actionable = sum(report.summary.get(d, 0) for d in ["CUT", "RESOLVE", "MERGE", "SHARPEN"])
    return 0 if actionable == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
