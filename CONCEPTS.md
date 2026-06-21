# CONCEPTS — Shared Vocabulary

> Project-specific terms that have a precise meaning distinct from their
> general technical sense. Read this before contributing.

Pattern source: `mvanhorn/last30days-skill` `CONCEPTS.md:1-42`.

## Vocabulary

### Skill
**In this project**: the entire `agent-accelerator/` package — the SKILL.md + router/ + patterns/ + templates/ + adapters/ + scripts/ + tests/.

**NOT**: a generic capability, a Claude Code slash command, or an individual file.

### Router
**In this project**: the meta-router skill itself, OR the `router/*.md` directory containing triage logic, routing rules, and cost-aware model selection.

**NOT**: a network router, a React Router, or a generic dispatcher.

### Pattern
**In this project**: a file in `patterns/*.md` describing a reusable execution pattern (plan-first, reuse-scan, parallel-tools, subagent-dispatch).

**NOT**: a software design pattern (GoF), a regex pattern, or a UI pattern.

### Template
**In this project**: a file in `templates/*.md` providing a copy-paste-ready skeleton for a deliverable (PRD, design doc, README, test plan, exec summary, code review, plan).

**NOT**: a Jinja/Handlebars template, a C++ template, or a generic document template.

### Adapter
**In this project**: a file in `adapters/*.md` mapping agent-accelerator concepts to a specific runtime's tools (super_z.md, generic.md).

**NOT**: a software adapter pattern, a power adapter, or a generic wrapper.

### Triage
**In this project**: the T0/T1/T2/T3/T4 classification of a user request, as defined in `router/triage.md`.

**NOT**: a generic prioritization step, a medical triage, or a kanban column.

### Reuse scan
**In this project**: running `scripts/reuse_scan.py` to find existing assets in `download/` before generating new ones.

**NOT**: a generic deduplication step, a git operation, or a cache lookup.

### Plan-first gate
**In this project**: the 3-stage gate (TodoWrite → AskUserQuestion → Outline) that fires on non-trivial T1/T2/T3/T4 tasks, as defined in `patterns/plan_first.md`.

**NOT**: a generic planning step, a sprint planning meeting, or a project plan.

### Cost-aware
**In this project**: the haiku/sonnet/opus model selection guide in `router/cost_aware.md`.

**NOT**: a generic budgeting process, a cloud cost optimizer, or a FinOps practice.

### Dispatch
**In this project**: the parallel-tool-call + subagent-delegation patterns in `patterns/parallel_tools.md` and `patterns/subagent_dispatch.md`.

**NOT**: a generic task assignment, a Redux dispatch, or a network packet dispatch.

### GREEN / RED / YELLOW
**In this project**: the subagent dispatch matrix labels in `patterns/subagent_dispatch.md`:
- **GREEN**: delegate to subagent (mechanical, self-contained)
- **RED**: do inline (context-heavy, needs skill chain)
- **YELLOW**: be careful (long modules, security code, multi-file)

**NOT**: traffic lights, test result colors, or stock market indicators.

### Complete
**In this project**: the Super Z `Complete` tool, called at the end of Next.js web-dev tasks.

**NOT**: a generic "I'm done" message, a git commit, or a task closure.

### Worklog
**In this project**: the shared multi-agent log at `/home/z/my-project/worklog.md`, append-only.

**NOT**: a generic changelog, a git log, or a personal journal.

### REFUSE-gate
**In this project**: the doomed-request-class refusal pattern in `scripts/triage_guard.py` and Rule 12 in `router/routing_rules.md`.

**NOT**: a generic rejection, a 403 HTTP response, or a database constraint violation.

### RE-READ CHECK
**In this project**: the pre-Complete gate that enumerates every explicit user ask with `✓ addressed | ✗ missed | SKIP reason`, defined in Rule 11 of `router/routing_rules.md`.

**NOT**: a generic review step, a code review, or a QA pass.

### Invariant
**In this project**: one of the 10 protocol-level rules in `REALIGNMENT/01-invariants.md` that NEVER get violated by any PR.

**NOT**: a software invariant (loop invariant, class invariant), a mathematical invariant, or a generic rule.

### Doomed request class
**In this project**: one of the 4 known patterns in `scripts/triage_guard.py` (implement-without-spec, review-entire-repo, tests-for-everything, fix-all-the-bugs) that triggers a REFUSE-gate.

**NOT**: a generic error class, a Python exception class, or a generic "doomed" assessment.

## When this vocabulary is used

These terms appear throughout:
- `SKILL.md` (the LAWs)
- `router/*.md` (the rules)
- `patterns/*.md` (the patterns)
- `adapters/*.md` (the runtime mappings)
- `tests/*.py` (the test names and docstrings)
- `CHANGELOG.md` and `RELEASE_NOTES.md`
- `docs/solutions/*.md`
- `REALIGNMENT/*.md`

If you encounter one of these terms and aren't sure of the precise
meaning, refer back to this file. If you encounter a term NOT in this
file that has a project-specific meaning, add it here.
