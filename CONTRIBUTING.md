# Contributing to Agent Accelerator

Thanks for your interest in contributing! This document covers the basics.

## Code of Conduct

Be kind. Disagree respectfully. Assume good intent.

## How to Contribute

### Reporting bugs

Open a GitHub issue with:

1. **What happened** — exact symptom
2. **What you expected** — what should have happened
3. **Reproduction** — minimal steps to reproduce
4. **Environment** — runtime (Super Z / Claude Code / Cursor / etc.), OS, Python version
5. **Logs** — relevant error messages or output

### Suggesting features

Open a GitHub issue with the `enhancement` label. Describe:

1. **The problem** — what time-waste or friction are you trying to eliminate?
2. **The proposed solution** — what new gate / pattern / template would help?
3. **Alternatives considered** — what other approaches did you consider?
4. **Impact estimate** — how many minutes per task would this save?

### Pull requests

1. Fork the repo
2. Create a feature branch: `git checkout -b feature/my-feature`
3. Make your changes
4. Add or update tests in `tests/`
5. Run the test suite: `python3 -m pytest tests/ -v`
6. Update `CHANGELOG.md` under `[Unreleased]`
7. Submit a PR with a clear description

## Development Setup

```bash
git clone https://github.com/super-z/agent-accelerator.git
cd agent-accelerator
python3 -m pytest tests/ -v  # should pass: 59 tests
```

No external dependencies required for the test suite. The reuse scanner uses
only Python standard library.

## Areas We'd Love Help On

### Runtime adapters

Currently we have Super Z and a generic adapter. We'd love adapters for:
- Windsurf
- Cline
- Devin
- GitHub Copilot Workspace
- Replit Agent

Each adapter should follow the structure of `adapters/super_z.md` and
`adapters/generic.md`.

### Templates

Currently we ship 7 templates. We'd love:
- Incident postmortem
- Architecture Decision Record (ADR)
- Request for Comments (RFC)
- Runbook / Operations Guide
- Onboarding Doc
- API Documentation
- User Research Synthesis

Each template should be in `templates/` with bracket placeholders and a
header explaining when to use it.

### Scoring heuristic improvements

The current 5-signal heuristic works but has known limitations (see Known
Limitations in CHANGELOG.md). We'd love:
- Optional embedding-based semantic similarity (via sentence-transformers)
- Learned weights via logistic regression on labeled examples
- Domain-specific TYPE_HINTS packs (healthcare, finance, e-commerce, etc.)

### Performance benchmarks

We need rigorous benchmarks across runtimes:
- Time saved per turn (vs baseline without the skill)
- Token cost reduction (vs baseline)
- Rework round reduction (vs baseline)

If you have an agent CLI benchmark harness, we'd love to collaborate.

### Internationalization

The skill content is currently English-only. We'd love translations for:
- 简体中文 (Simplified Chinese)
- 繁體中文 (Traditional Chinese)
- 日本語 (Japanese)
- 한국어 (Korean)
- Español (Spanish)
- Français (French)

## Coding Standards

### Python (scripts/)

- Python 3.10+ (uses `from __future__ import annotations` and `|` union syntax)
- Standard library only (no external dependencies for the core scanner)
- Type hints required on all public functions
- Docstrings required on all public functions
- Line length: 88 chars (ruff default)
- Indent: 4 spaces (NOT 2 — the timesfm repo uses 2, we use the Python standard)

### Markdown (router/, patterns/, templates/, adapters/)

- Maximum line length: 100 chars (for readability in diffs)
- Use ATX-style headers (`#` not `===`)
- Tables for structured data
- Code blocks with language tags
- No emojis in the core skill content (only in user-facing README/CHANGELOG)

### Tests (tests/)

- pytest framework
- One test class per file section being tested
- Descriptive test names: `test_<thing>_<condition>_<expected>`
- Each test should fail clearly if the assertion fails (good error messages)
- Tests must run in <1 second total (no network calls, no heavy computation)

## Review Process

PRs are reviewed by maintainers. We look for:

1. **Tests pass** — `python3 -m pytest tests/ -v` must show all green
2. **CHANGELOG updated** — describe the change under `[Unreleased]`
3. **Documentation updated** — if you add a feature, document it in README.md
4. **No breaking changes** without a major version bump and prior discussion
5. **Code style** — matches existing patterns in the codebase

## Release Process

Maintainers follow this process for releases:

1. Update `CHANGELOG.md` — move `[Unreleased]` items to a new versioned section
2. Update `RELEASE_NOTES.md` — add detailed release notes for the new version
3. Update `skill.json` and `_meta.json` — bump `version`
4. Tag the release: `git tag v1.0.0 && git push --tags`
5. Create a GitHub Release with the RELEASE_NOTES.md content

## License

By contributing, you agree that your contributions will be licensed under the
Apache 2.0 license (see [LICENSE](./LICENSE)).

## Questions?

Open a GitHub issue with the `question` label. We respond within 2 business days.
