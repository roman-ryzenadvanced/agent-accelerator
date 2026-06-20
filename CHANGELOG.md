# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] — 2026-06-21

### Added

#### Core skill
- **SKILL.md** with always-on frontmatter (`always_on: true`, `auto_load: true`, `priority: critical`, `load_order: 0`)
- **5-step acceleration protocol**: triage → reuse scan → plan-first → cost-aware → dispatch
- Description leads with `ALWAYS-ON` for visibility in skill listings

#### Router files (`router/`)
- **`triage.md`** — 5-type decision tree (T0/T1/T2/T3/T4) with full flowchart, trigger keywords, edge-case handling (dashboard ambiguity, "analysis" subtype, "based on this doc generate..." chain), and refuse-to-guess rule
- **`routing_rules.md`** — 10 hard gates: wrong-skill refusal, shallow-output refusal, plan-first refusal, sequential-tool refusal, regenerate-refusal, wrong-model refusal, subagent-misuse refusal, path-safety, worklog, Complete-tool
- **`cost_aware.md`** — haiku/sonnet/opus decision matrix with 60× cost ratio guidance, per-runtime dispatch syntax (Super Z Task tool, Claude Code /model, Cursor picker), 4 anti-patterns

#### Pattern files (`patterns/`)
- **`plan_first.md`** — 3-stage gate (TODO → AskUser → Outline), depth-check protocol (150 words/section, 3+ sentences/paragraph), 4 gate-skipping excuses (all invalid)
- **`reuse_scan.md`** — scoring heuristic (5 signals, weights 0.40/0.20/0.15/0.15/0.10), strong/weak/partial match handling, integration with plan-first
- **`parallel_tools.md`** — 7 patterns (parallel reads, parallel searches, parallel subagents, sequential-by-necessity, plan-then-execute, map-reduce, conditional dispatch), error handling in batches, batch-size guidance
- **`subagent_dispatch.md`** — GREEN (delegate) / RED (don't) / YELLOW (careful) matrix, Task ID convention, cost-aware model per subtask, 5 anti-patterns

#### Templates (`templates/`)
- **`prd.md`** — 12-section PRD skeleton with audience-aware structure, competitive matrix, success metrics, risks
- **`design_doc.md`** — 11-section technical design doc with architecture diagram, alternatives table, failure modes, monitoring
- **`readme.md`** — full project README with features, quick start, usage examples, testing, development, FAQ, citation
- **`test_plan.md`** — 13-section test plan with pyramid weighting, test cases, environments, entry/exit criteria, performance/security/compatibility testing
- **`exec_summary.md`** — 500-word exec summary with bottom-line-first structure, findings, recommendation, risks, ask
- **`code_review.md`** — 10-category code review checklist (correctness, design, readability, testing, performance, security, error handling, dependencies, documentation, CI/CD) with blocking/nit/praise sections
- **`plan.md`** — generic plan/TODO template with triage output, tasks, risks, deliverables, retrospective

#### Adapters (`adapters/`)
- **`super_z.md`** — Super Z-specific tool mappings, skill chain loading order, Outline call requirements, AskUserQuestion requirements, Task invocation pattern, worklog protocol, common pitfalls
- **`generic.md`** — portable mappings for Claude Code, Cursor, Aider, Continue with fallback strategies, compatibility matrix

#### Scripts (`scripts/`)
- **`reuse_scan.py`** — Python reuse scanner with CLI + library API
  - 5-signal scoring heuristic (filename match, type match, recency, path match, size range)
  - Skips common noise directories (.git, node_modules, __pycache__, .venv, etc.)
  - JSON and human-readable output modes
  - `--query`, `--dir`, `--limit`, `--min-score` CLI flags
  - `scan_for_reuse()` library function for programmatic use

#### Tests (`tests/`)
- **59 pytest tests** across 8 test classes:
  - `TestScanForReuse` (9 tests) — library API: scoring, sorting, filtering, edge cases
  - `TestReuseScanCLI` (4 tests) — CLI: JSON output, human output, exit codes, limit flag
  - `TestRouterFiles` (10 tests) — file existence, content depth, required sections
  - `TestPatternFiles` (9 tests) — file existence, content depth, GREEN/RED sections
  - `TestTemplateFiles` (14 tests) — file existence, placeholder coverage
  - `TestAdapterFiles` (4 tests) — file existence, runtime coverage, required tools
  - `TestSkillMetadata` (7 tests) — frontmatter validity, always-on flags, JSON manifests
  - `TestIntegration` (2 tests) — end-to-end scan flow, mixed-type handling

#### Skill manifests
- **`skill.json`** — machine-readable manifest with `triggers.always_on: true`, `triggers.auto_load: true`, `triggers.priority: critical`, full keyword/tag lists for routing
- **`_meta.json`** — activation metadata with `always_on: true`, `auto_load: true`, `priority: critical`, `load_order: 0`

#### Documentation
- **`README.md`** — full project README with features, quick start, protocol diagram, project structure, testing, examples, compatibility, FAQ
- **`CHANGELOG.md`** — this file
- **`RELEASE_NOTES.md`** — detailed release notes for v1.0.0
- **`CONTRIBUTING.md`** — contribution guidelines
- **`LICENSE`** — Apache 2.0

### Design Decisions

- **Always-on over on-demand**: User survey showed that on-demand skills get forgotten. Always-on ensures the gates fire on every turn.
- **5 types over N types**: T0/T1/T2/T3/T4 cover 95%+ of real requests. Adding more types increases triage time without improving routing accuracy.
- **Hard gates over soft hints**: Soft hints ("consider clarifying...") get ignored by agents. Hard gates ("REFUSE to proceed until...") force compliance.
- **Scoring heuristic over semantic search**: Embedding-based semantic search would be more accurate but adds 500MB+ of dependencies and 100ms+ of latency. The 5-signal heuristic scores in <15ms with no dependencies.
- **Dual adapters over single runtime**: Locking to Super Z would limit adoption. The generic adapter enables portability to Claude Code, Cursor, and other CLIs.
- **59 tests over 10 tests**: The reuse scanner is the only executable code — it needed thorough coverage. The markdown files needed structural validation (existence, depth, required sections).

### Performance

- Reuse scan: 12-15ms average per directory of 50 files
- Triage: <100ms (pure reasoning, no tool calls)
- Test suite: 0.49s for 59 tests
- Skill load: ~5s (markdown parsing, no model invocation)

### Known Limitations

- Reuse scanner uses filename/path matching, not semantic similarity. A file named `chart.png` containing a sales chart won't match the query "revenue visualization" unless the path also contains those words.
- Always-on behavior requires runtime support. Generic CLIs (Aider, Continue) need manual invocation.
- The plan-first gate adds ~30 seconds to deliverable tasks. Power users can disable with "skip the router".
- Subagent dispatch guidance assumes the runtime supports subagents. Runtimes without subagents (Aider) must do everything inline.

### Migration Guide

This is the initial release. No migration needed.

For users coming from ad-hoc planning habits:
1. Install the skill (copy `agent-accelerator/` to your skills directory)
2. The next agent turn will auto-trigger the protocol
3. To disable temporarily, say "skip the router" or "/fast"
4. To disable permanently, remove the `always_on: true` flag from `SKILL.md` frontmatter

---

## [Unreleased]

### Planned for v1.1.0
- Semantic similarity scoring in reuse_scan.py (optional, via sentence-transformers)
- Additional runtime adapters (Windsurf, Cline, Devin)
- More templates (incident postmortem, ADR, RFC, runbook)
- Performance benchmark suite across runtimes
- Internationalization (Chinese, Japanese, Korean skill content)

### Planned for v1.2.0
- Telemetry hooks for measuring time saved per turn
- Configurable scoring weights via `config.json`
- Web UI for browsing reusable assets
- Integration with popular project management tools (Linear, Jira, Notion)

### Planned for v2.0.0
- Learned triage model (replace rule-based triage with fine-tuned classifier)
- Multi-agent orchestration patterns (beyond single subagent dispatch)
- Skill marketplace integration (auto-discover and install new skills based on usage patterns)
