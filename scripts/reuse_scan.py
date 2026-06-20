#!/usr/bin/env python3
"""Reuse scanner — find existing assets in a project directory before regenerating.

This is the helper script for the agent-accelerator skill. It scans a directory
tree for files whose name, path, or type match a query, scores each match on a
0-1 scale, and returns the top N candidates as JSON.

Usage (CLI):
    python3 reuse_scan.py --query "logo" --dir /home/z/my-project/download --limit 10

Usage (library):
    from reuse_scan import scan_for_reuse
    results = scan_for_reuse(query="logo", search_dir="/path", limit=5)

Scoring heuristic (0-1):
    + 0.40 if filename contains query term
    + 0.20 if file type matches expected type (image/chart/code/data)
    + 0.15 if modified within 7 days
    + 0.15 if path contains query term
    + 0.10 if file size in expected range (1B-50MB)

    Strong match: score >= 0.60  → reuse
    Weak match:   0.30 <= score < 0.60 → ask user
    No match:     score < 0.30 → generate new
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

# File extension -> type mapping
TYPE_MAP = {
    # Images
    ".png": "image", ".jpg": "image", ".jpeg": "image", ".gif": "image",
    ".svg": "image", ".webp": "image", ".ico": "image", ".bmp": "image",
    # Charts / diagrams
    ".pdf": "document", ".eps": "image",
    # Documents
    ".docx": "document", ".doc": "document", ".odt": "document",
    ".pptx": "document", ".ppt": "document",
    ".xlsx": "data", ".xls": "data", ".csv": "data", ".tsv": "data",
    ".md": "document", ".txt": "document", ".rtf": "document",
    # Data
    ".json": "data", ".yaml": "data", ".yml": "data", ".xml": "data",
    ".parquet": "data", ".feather": "data", ".h5": "data",
    # Code
    ".py": "code", ".js": "code", ".ts": "code", ".tsx": "code",
    ".jsx": "code", ".go": "code", ".rs": "code", ".java": "code",
    ".rb": "code", ".php": "code", ".sh": "code", ".bash": "code",
    # Archives
    ".zip": "archive", ".tar": "archive", ".gz": "archive", ".bz2": "archive",
}

# Query -> expected type hints (used for type-match scoring)
TYPE_HINTS = {
    "logo": ["image"], "icon": ["image"], "image": ["image"], "picture": ["image"],
    "photo": ["image"], "illustration": ["image"], "branding": ["image"],
    "chart": ["image", "data"], "graph": ["image", "data"], "plot": ["image", "data"],
    "diagram": ["image", "document"], "visualization": ["image"],
    "report": ["document"], "document": ["document"], "doc": ["document"],
    "presentation": ["document"], "slides": ["document"], "deck": ["document"],
    "prd": ["document"], "spec": ["document"], "design": ["document"],
    "data": ["data"], "csv": ["data"], "table": ["data"],
    "spreadsheet": ["data"], "excel": ["data"],
    "code": ["code"], "script": ["code"], "module": ["code"],
    "function": ["code"], "class": ["code"], "component": ["code"],
    "template": ["code", "document"],
}

# Size limits for "expected range" scoring
MIN_SIZE_BYTES = 1
MAX_SIZE_BYTES = 50 * 1024 * 1024  # 50 MB

# Recency window for "modified recently" scoring
RECENT_DAYS = 7

# Directories to skip during scan
SKIP_DIRS = {
    ".git", ".svn", ".hg", "node_modules", "__pycache__", ".venv", "venv",
    ".pytest_cache", ".mypy_cache", ".ruff_cache", "dist", "build", ".next",
    ".cache", "tmp", "temp",
}


# ---------------------------------------------------------------------------
# Result type
# ---------------------------------------------------------------------------

@dataclass
class Match:
    """A single reuse candidate."""
    path: str
    type: str
    size_kb: float
    modified: str  # ISO 8601
    score: float
    reason: str


# ---------------------------------------------------------------------------
# Core scan logic
# ---------------------------------------------------------------------------

def _file_type(path: Path) -> str:
    """Return the file type based on extension, or 'unknown'."""
    return TYPE_MAP.get(path.suffix.lower(), "unknown")


def _modified_iso(stats: os.stat_result) -> str:
    """Return modification time as ISO 8601 UTC."""
    dt = datetime.fromtimestamp(stats.st_mtime, tz=timezone.utc)
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def _is_recent(stats: os.stat_result, now: float, days: int = RECENT_DAYS) -> bool:
    """True if file modified within `days` of `now`."""
    age_seconds = now - stats.st_mtime
    return age_seconds < days * 86400


def _size_in_range(stats: os.stat_result) -> bool:
    """True if file size is in expected range (not 0, not absurdly large)."""
    return MIN_SIZE_BYTES <= stats.st_size <= MAX_SIZE_BYTES


def _score_match(
    file_path: Path,
    query_terms: list[str],
    now: float,
) -> tuple[float, list[str]]:
    """Score a candidate file. Returns (score, reasons)."""
    score = 0.0
    reasons = []

    filename_lower = file_path.name.lower()
    path_lower = str(file_path).lower()
    file_type = _file_type(file_path)

    # +0.40 if filename contains any query term
    if any(term in filename_lower for term in query_terms):
        score += 0.40
        matched = [t for t in query_terms if t in filename_lower]
        reasons.append(f"filename contains {matched}")

    # +0.20 if file type matches expected type for the query
    for term in query_terms:
        expected_types = TYPE_HINTS.get(term, [])
        if expected_types and file_type in expected_types:
            score += 0.20
            reasons.append(f"type '{file_type}' matches '{term}'")
            break

    # +0.15 if modified within 7 days
    try:
        stats = file_path.stat()
        if _is_recent(stats, now):
            score += 0.15
            reasons.append("modified recently")
    except OSError:
        pass

    # +0.15 if path contains any query term
    if any(term in path_lower for term in query_terms):
        # Only count if filename didn't already match (avoid double-counting)
        if not any(term in filename_lower for term in query_terms):
            score += 0.15
            reasons.append("path contains query term")

    # +0.10 if file size in expected range
    try:
        stats = file_path.stat()
        if _size_in_range(stats):
            score += 0.10
            reasons.append("size in expected range")
    except OSError:
        pass

    return min(score, 1.0), reasons


def scan_for_reuse(
    query: str,
    search_dir: str = "/home/z/my-project/download",
    limit: int = 10,
    min_score: float = 0.0,
) -> list[Match]:
    """Scan a directory for files matching the query.

    Args:
        query: search terms (space-separated words all must match in some way)
        search_dir: directory to scan recursively
        limit: max number of results
        min_score: filter out matches below this score

    Returns:
        List of Match objects, sorted by score descending.
    """
    query_terms = [t.lower() for t in query.split() if t]
    if not query_terms:
        return []

    search_path = Path(search_dir)
    if not search_path.exists() or not search_path.is_dir():
        return []

    now = time.time()
    matches: list[Match] = []

    for root, dirs, files in os.walk(search_path):
        # Prune skip directories in-place
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not d.startswith(".")]

        for fname in files:
            file_path = Path(root) / fname
            try:
                stats = file_path.stat()
            except OSError:
                continue

            score, reasons = _score_match(file_path, query_terms, now)
            if score < min_score:
                continue

            matches.append(Match(
                path=str(file_path),
                type=_file_type(file_path),
                size_kb=round(stats.st_size / 1024, 2),
                modified=_modified_iso(stats),
                score=round(score, 2),
                reason="; ".join(reasons) if reasons else "no strong signal",
            ))

    # Sort by score descending, then by modification time descending
    matches.sort(key=lambda m: (-m.score, m.modified), reverse=False)
    matches.sort(key=lambda m: -m.score)

    return matches[:limit]


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main() -> int:
    parser = argparse.ArgumentParser(
        description="Scan a directory for reusable assets matching a query."
    )
    parser.add_argument(
        "--query", "-q", required=True,
        help="Search terms (e.g., 'logo branding' or 'sales chart')"
    )
    parser.add_argument(
        "--dir", "-d", default="/home/z/my-project/download",
        help="Directory to scan (default: /home/z/my-project/download)"
    )
    parser.add_argument(
        "--limit", "-l", type=int, default=10,
        help="Max number of results (default: 10)"
    )
    parser.add_argument(
        "--min-score", "-m", type=float, default=0.0,
        help="Filter out matches below this score (0-1, default: 0.0)"
    )
    parser.add_argument(
        "--json", action="store_true",
        help="Output as JSON (default: human-readable)"
    )
    args = parser.parse_args()

    start = time.time()
    matches = scan_for_reuse(
        query=args.query,
        search_dir=args.dir,
        limit=args.limit,
        min_score=args.min_score,
    )
    elapsed_ms = round((time.time() - start) * 1000, 1)

    if args.json:
        output = {
            "query": args.query,
            "search_dir": args.dir,
            "matches": [asdict(m) for m in matches],
            "count": len(matches),
            "elapsed_ms": elapsed_ms,
        }
        print(json.dumps(output, indent=2))
    else:
        if not matches:
            print(f"No matches for '{args.query}' in {args.dir} (scanned in {elapsed_ms}ms)")
            return 0
        print(f"\nFound {len(matches)} match(es) for '{args.query}' in {args.dir}")
        print(f"(scanned in {elapsed_ms}ms)\n")
        print(f"{'SCORE':<6} {'TYPE':<10} {'SIZE':>10}  {'MODIFIED':<20} PATH")
        print("-" * 100)
        for m in matches:
            print(f"{m.score:<6.2f} {m.type:<10} {m.size_kb:>8.1f}KB  {m.modified:<20} {m.path}")
            print(f"       reason: {m.reason}")
        print()

    return 0


if __name__ == "__main__":
    sys.exit(main())
