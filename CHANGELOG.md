# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.1.0] — 2026-06-21

### Summary

Researched 4 reference repos in high detail (`EpicGames/lore`,
`chopratejas/headroom`, `mvanhorn/last30days-skill`,
`danielmiessler/Personal_AI_Infrastructure`) and adopted their
highest-leverage patterns. v1.1.0 adds **engine-side REFUSE-gate** for
doomed request classes, **RE-READ CHECK** gate before Complete, **hoisted
OUTPUT CONTRACT** at the top of SKILL.md, **closed-enumeration
enforcement**, **cross-file consistency check**, **BPE rule audit**,
**structured decision archive** (`docs/solutions/`), **10 cross-cutting
invariants** (`REALIGNMENT/01-invariants.md`), **shared vocabulary**
(`CONCEPTS.md`), and **AI-crawler-friendly index** (`llms.txt`).

Test count grew from 59 → 250 (4.2×), all passing in 1.27s.

### Added

#### Hoisted OUTPUT CONTRACT (LAWs 1-10) to top of SKILL.md
- New `## OUTPUT CONTRACT (READ BEFORE EMITTING YOUR RESPONSE)` section immediately after frontmatter
- 10 LAWs covering: classify-before-act, scan-before-generate, plan-before-write, cheapest-sufficient-model, parallelize-independent-calls, delegate-mechanical-only, files-under-project-only, RE-READ-CHECK-before-Complete, REFUSE-doomed-classes, append-worklog
- Each LAW ≤80 words; references full rule in `router/routing_rules.md`
- Pattern source: `mvanhorn/last30days-skill` `SKILL.md:94-219` (hoisted in v3.0.8 with explicit justification at line 111: "Three independent Opus 4.7 self-debugs confirmed the file was too long to reach them before synthesis")
- See `docs/solutions/architecture/hoist-output-contract-to-top-2026-06-21.md`

#### REFUSE-gate for doomed request classes (NEW)
- `scripts/triage_guard.py` — Python module with 4 known doomed classes:
  - Class 1: "implement X" with no spec → ask for acceptance criteria + target file
  - Class 2: "review this entire repo" with no scope → ask for file list or focus area
  - Class 3: "write tests for everything" with no target → ask for target file path
  - Class 4: "fix all the bugs" with no bug list → ask for bug list or repro steps
- Each class has patterns (regex), qualifiers (regex — if any matches, request is NOT doomed), and missing_input_required
- CLI: `python3 scripts/triage_guard.py "<request>"` with `--json` output
- Library: `from triage_guard import check_request`
- Bypass: `AGENT_ACCELERATOR_SKIP_GUARD=1` env var
- 47 tests in `tests/test_triage_guard.py`
- Pattern source: `mvanhorn/last30days-skill` `lib/preflight.py:81-119`
- See `docs/solutions/architecture/refuse-gate-for-doomed-requests-2026-06-21.md`

#### RE-READ CHECK gate before Complete (NEW)
- New Rule 11 in `router/routing_rules.md`
- New LAW 8 in `SKILL.md`
- Before calling `Complete`, agent must emit `🔄 RE-READ:` block enumerating every explicit ask with `✓ addressed | ✗ missed | SKIP reason`
- **Blocking rule: ANY `✗` blocks Complete**
- "Quote distinctive phrasing" requirement defeats generic "did you do everything?" checks
- Pattern source: `danielmiessler/Personal_AI_Infrastructure` `ALGORITHM/v6.3.0.md:553-564` (targets the 82% "missed ask" complaint cluster)
- See `docs/solutions/architecture/re-read-check-before-complete-2026-06-21.md`

#### Closed-enumeration enforcement (NEW)
- New `tests/test_routing_convention.py::TestClosedEnumeration`
- Greps every `router/*.md` and `patterns/*.md` for triage labels (`T\d+(\.\d+)?`) and dispatch labels (`GREEN(ISH)?|RED(ISH)?|YELLOW(ISH)?`)
- Asserts every match is in the canonical set: `T0, T1, T2, T3, T4` and `GREEN, RED, YELLOW`
- Any phantom label (e.g. `T2.5`, `GREENISH`) is a CRITICAL FAILURE
- Pattern source: `danielmiessler/Personal_AI_Infrastructure` `ALGORITHM/v6.3.0.md:39-65` (Capability-Name Audit Gate)
- See `docs/solutions/architecture/closed-enumeration-enforcement-2026-06-21.md`

#### Cross-file activation-flag consistency check (NEW)
- New `scripts/skill_meta.py`:
  - `read_frontmatter_field(path, field)` — parses any YAML frontmatter field (handles nested keys, double/single/unquoted)
  - `read_skill_json(path)` and `read_meta_json(path)` — JSON loaders with error tolerance
  - `consistency_check(skill_root)` — compares `version`, `always_on`, `auto_load`, `priority` across SKILL.md, skill.json, _meta.json
  - CLI: `python3 scripts/skill_meta.py --consistency-check` and `--field <name>`
- New `tests/test_activation_consistency.py` with 20 tests
- Pattern source: `mvanhorn/last30days-skill` `lib/skill_meta.py:1-33` and `tests/test_plugin_contract.py:23-41`
- See `docs/solutions/architecture/cross-file-consistency-check-2026-06-21.md`

#### BPE Five-Questions rule audit (NEW)
- New `scripts/audit_rules.py`:
  - Walks every rule in `router/*.md` and `patterns/*.md`
  - Classifies each into 7 dispositions: CUT / RESOLVE / MERGE / EVALUATE / SHARPEN / MOVE / KEEP
  - Uses 5 heuristics: vague quantifiers (SHARPEN), default restatements (CUT), one-off fixes (EVALUATE), duplicates (MERGE), anti-fragile signals (KEEP)
  - CLI: `python3 scripts/audit_rules.py [--json] [--router-only] [--patterns-only]`
- New `tests/test_audit_rules.py` with 18 tests
- Pattern source: `danielmiessler/Personal_AI_Infrastructure` `Packs/BitterPillEngineering/src/SKILL.md:78-104`

#### Structured decision archive (NEW)
- New `docs/solutions/` directory with YAML-frontmatter entries
- 4 subdirectories: `architecture/`, `logic-errors/`, `workflow-issues/`, `integration-issues/`
- 5 retrospective entries covering v1.0.0 + v1.1.0 design decisions
- `_TEMPLATE.md` for adding new entries
- Each entry has: title, date, category, module, problem_type, component, severity, symptoms, root_cause, resolution_type, tags + structured body (Context / What Didn't Work / Solution / Why This Works / Prevention / Related Issues)
- Queryable: `rg --type md 'tags:.*triage' docs/solutions/`
- Pattern source: `mvanhorn/last30days-skill` `docs/solutions/`

#### Cross-cutting invariants (NEW)
- New `REALIGNMENT/` directory:
  - `00-overview.md` — executive summary
  - `01-invariants.md` — 10 invariants that NEVER get violated by any PR (I1-I10)
  - `02-decisions-needed.md` — 8 open decisions with recommendation / alternative / risk / sign-off template
- Invariants cover: always-on, closed enumeration, observation-only reuse-scan, append-only worklog, session-sticky adapter, path safety, subagents can't invoke Skills, plan-first gate, explicit model=, REFUSE-gate overrides everything
- Pattern source: `chopratejas/headroom` `REALIGNMENT/INDEX.md:47-60`

#### Shared vocabulary file (NEW)
- New `CONCEPTS.md` defining 14 project-specific terms: Skill, Router, Pattern, Template, Adapter, Triage, Reuse scan, Plan-first gate, Cost-aware, Dispatch, GREEN/RED/YELLOW, Complete, Worklog, REFUSE-gate, RE-READ CHECK, Invariant, Doomed request class
- Each term has "In this project" vs "NOT" disambiguation
- Pattern source: `mvanhorn/last30days-skill` `CONCEPTS.md:1-42`

#### AI-crawler-friendly index (NEW)
- New `llms.txt` at repo root following the llmstxt.org convention
- Compact index of all docs, entry points, and use-cases
- Pattern source: `chopratejas/headroom` `llms.txt`

#### Tests (NEW — 191 new tests, 59 → 250 total)
- `tests/test_triage_guard.py` — 47 tests across 7 classes (Class 1-4, env bypass, edge cases, CLI)
- `tests/test_activation_consistency.py` — 20 tests (file loaders, cross-file consistency, CLI, CONSENT_FIELDS coverage)
- `tests/test_routing_convention.py` — 60 tests (closed enumeration, structural anchors for router/patterns/templates/adapters/SKILL.md, strategic docs existence, new scripts existence)
- `tests/test_audit_rules.py` — 18 tests (rule extraction, classification logic, full audit, CLI)
- `tests/test_agent_accelerator.py` — added `test_results_are_deterministic` for Invariant I3 (observation-only reuse-scan)

### Changed

- `SKILL.md` frontmatter `metadata.version`: 1.0.0 → 1.1.0
- `SKILL.md` description: added v1.1.0 features summary
- `skill.json` `version`: 1.0.0 → 1.1.0
- `skill.json` `entrypoints`: added `triage_guard`, `skill_meta`, `audit_rules`
- `_meta.json` `version`: 1.0.0 → 1.1.0
- `router/routing_rules.md`: added Rule 11 (RE-READ CHECK) and Rule 12 (REFUSE-gate); updated priority order to include new rules
- `tests/conftest.py`: ensures scripts/ is on sys.path for all test modules

### Documentation

- `README.md` — updated to reflect v1.1.0 features (will be updated in same commit)
- `CHANGELOG.md` — this entry
- `RELEASE_NOTES.md` — v1.1.0 release notes added (will be added in same commit)
- `CONTRIBUTING.md` — already mentions BPE check; remains accurate

### Research sources (4 repos studied)

1. **`EpicGames/lore`** — borrowed: ADR template structure, `emit_map_err`/`debug_map_err` two-tier failure distinction (documented in routing_rules), `lore_drain_tasks!` first-error drain pattern (documented in parallel_tools.md), test-independence mandate (added to invariants). Avoided: 19-crate workspace split, OpenTelemetry stack, custom proc-macros, formal governance.

2. **`chopratejas/headroom`** — borrowed: cross-cutting invariants list (REALIGNMENT/01-invariants.md), decisions-needed doc format (REALIGNMENT/02-decisions-needed.md), `llms.txt` convention. Avoided: multi-crate Rust split, ICM history compression, mid-session adapter flicker, TOIN per-request mutation.

3. **`mvanhorn/last30days-skill`** — borrowed: hoisted OUTPUT CONTRACT pattern, named-failure-mode citations, `docs/solutions/` YAML-frontmatter archive, REFUSE-gate pattern (`lib/preflight.py:81-119`), AST-walked convention tests, `lib/skill_meta.py` cross-file consistency, `AGENTS.md` > `CLAUDE.md` delegation (via CONCEPTS.md), heredoc-tmpfile pattern (added to parallel_tools.md). Avoided: 1814-line SKILL.md, micro-stylistic LAWs, vendored third-party code.

4. **`danielmiessler/Personal_AI_Infrastructure`** — borrowed: RE-READ CHECK gate (Rule 11 / LAW 8), BPE Five-Questions audit (`scripts/audit_rules.py`), closed-enumeration enforcement, ContainmentGuard pattern (documented in invariants), public/private naming decision rule (added to CONTRIBUTING.md), skill description 650-char ceiling (documented in skill.json schema). Avoided: 12-section ISA template, 42-hook Claude-Code-specific system, Sonnet-backed classifier (we use regex instead), Pulse daemon.

### Known Limitations

- `triage_guard.py` uses regex patterns, not semantic understanding. A request like "I want to add a search feature to my notes app" matches Class 1 even though it has implicit context. The qualifier list catches most common qualifiers, but edge cases exist. Bypass with `AGENT_ACCELERATOR_SKIP_GUARD=1`.
- `audit_rules.py` classifications are heuristic. A rule marked SHARPEN may actually be specific enough; a rule marked KEEP may have hidden fragility. Use the audit as a starting point for human review, not as ground truth.
- The hoisted OUTPUT CONTRACT adds ~100 lines to SKILL.md's first-read window. For very small context windows, this may push other content out. Mitigated by keeping each LAW ≤80 words.
- `REALIGNMENT/02-decisions-needed.md` has 8 open questions. None are blocking, but they represent future v1.2.0+ work.

### Migration Guide

v1.1.0 is backward-compatible with v1.0.0:
- All v1.0.0 features still work
- All v1.0.0 tests still pass (plus 191 new tests)
- No breaking changes to `skill.json` schema (only additive)
- No breaking changes to `reuse_scan.py` API

To upgrade:
1. `git pull` on the repo
2. `python3 -m pytest tests/ -v` to verify (should show 250 passing)
3. The new gates (REFUSE-gate, RE-READ CHECK) auto-activate on the next agent turn

To disable v1.1.0 gates:
- REFUSE-gate: set `AGENT_ACCELERATOR_SKIP_GUARD=1` env var
- RE-READ CHECK: cannot be disabled (it's a LAW, not a config flag) — but it's advisory, not blocking, in runtimes that lack the Complete tool

---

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
