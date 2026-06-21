---
title: Cross-file activation-flag consistency check
date: 2026-06-21
category: docs/solutions/architecture
module: scripts/skill_meta.py, tests/test_activation_consistency.py
problem_type: design_decision
component: skill_manifest
severity: medium
applies_when:
  - Editing skill.json, _meta.json, or SKILL.md frontmatter
  - Reviewing PRs that touch activation flags
symptoms:
  - skill.json says always_on=true but _meta.json says false
  - SKILL.md version disagrees with skill.json version
  - Skill behaves differently across runtimes because flags disagree
root_cause: missing_workflow_step
resolution_type: code_fix
related_components:
  - SKILL.md
  - skill.json
  - _meta.json
  - scripts/skill_meta.py
  - tests/test_activation_consistency.py
tags:
  - consistency
  - activation-flags
  - manifest
  - convention-test
---

# Cross-file activation-flag consistency check

## Context / Problem

In v1.0.0, agent-accelerator set activation flags (`always_on`,
`auto_load`, `priority`, `load_order`, `version`) in THREE places:
SKILL.md frontmatter, `skill.json`, and `_meta.json`. With no test
that they agreed, any contributor who edited one file and forgot the
others would silently break activation in one runtime while it worked
in another.

Research on `mvanhorn/last30days-skill` surfaced their
`tests/test_plugin_contract.py` and `tests/test_version_consistency.py`
pattern: a single test asserts the version agrees across `pyproject.toml`,
SKILL.md, `.claude-plugin/plugin.json`, `gemini-extension.json`, and
`marketplace.json` — 5 files. Their `lib/skill_meta.py` is a 33-line
module that centralizes the parsing.

## Symptoms / What Didn't Work

- **Manual review during PR**: easy to miss; reviewers gloss over
  manifest diffs.
- **Documenting "keep these in sync" in CONTRIBUTING.md**: advisory
  only; contributors still forgot.
- **Single-sourcing from one file**: would require runtime to know
  about SKILL.md frontmatter, which not all runtimes support.

## Solution

Added `scripts/skill_meta.py` with:
- `read_frontmatter_field(path, field)` — parses any YAML frontmatter
  field from SKILL.md (handles double-quoted, single-quoted, unquoted)
- `read_skill_json(path)` and `read_meta_json(path)` — JSON loaders
  with error tolerance
- `consistency_check(skill_root)` — compares `version`, `always_on`,
  `auto_load`, `priority` across all 3 files; returns a list of
  inconsistencies

Added `tests/test_activation_consistency.py` with 5 tests:
- Version agrees across SKILL.md, skill.json, _meta.json
- always_on agrees
- auto_load agrees
- priority agrees
- consistency_check returns no inconsistencies on the current repo

## Why This Works

The test runs in CI on every PR. A contributor who bumps the version
in SKILL.md but forgets `skill.json` gets a test failure naming the
inconsistency. This converts "keep these in sync" from prose advisory
into mechanical enforcement.

The `skill_meta.py` module centralizes the parsing so the test doesn't
have to re-implement YAML frontmatter extraction (which has subtle
edge cases around quoting).

The CLI (`python3 skill_meta.py --consistency-check`) lets contributors
run the check locally before pushing, getting faster feedback than
waiting for CI.

## Prevention

- `tests/test_activation_consistency.py` runs on every PR.
- `CONTRIBUTING.md` mentions the check in the PR checklist.
- The `skill_meta.py` CLI is documented in README.md.

## Related Issues

- Pattern source: `mvanhorn/last30days-skill` `lib/skill_meta.py:1-33`
  and `tests/test_plugin_contract.py:23-41`.
- Research report: `/home/z/my-project/worklog.md` Task ID 2-c.
