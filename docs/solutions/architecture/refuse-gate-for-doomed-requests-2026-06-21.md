---
title: REFUSE-gate for doomed request classes
date: 2026-06-21
category: docs/solutions/architecture
module: scripts/triage_guard.py, router/routing_rules.md
problem_type: design_decision
component: triage_guard
severity: medium
applies_when:
  - User request matches a known doomed pattern (no spec, no scope, no target)
  - Agent is about to start work on a request that will produce low-quality output
symptoms:
  - Agent produces generic implementation because user said "implement X" with no spec
  - Agent skims entire repo for "review this codebase" and finds nothing
  - Agent writes shallow tests everywhere for "write tests for everything"
  - Agent guesses what "all the bugs" means and either fixes nothing or breaks code
root_cause: missing_workflow_step
resolution_type: code_fix
related_components:
  - scripts/triage_guard.py
  - router/routing_rules.md (Rule 12)
  - SKILL.md (LAW 9)
tags:
  - refuse-gate
  - triage
  - doomed-requests
  - preflight
---

# REFUSE-gate for doomed request classes

## Context / Problem

In v1.0.0, agent-accelerator's triage system classified requests into
T0/T1/T2/T3/T4 but didn't refuse to act on doomed requests — those
where the user's phrasing guaranteed a low-quality result. The agent
would start work, produce something generic, and the user would have
to redo it.

Research on `mvanhorn/last30days-skill` surfaced their `lib/preflight.py`
REFUSE-gate pattern: when a request matches a known doomed pattern
(their "Class 1" was demographic-shopping keyword traps like "birthday
gift for 40 year old"), the engine returns a structured `REFUSE:`
message instead of running. The model sees the refuse message and is
forced to ask the user for context.

## Symptoms / What Didn't Work

- **Asking the user clarifying questions every time**: too noisy for
  requests that ARE well-specified; users hate it.
- **Running the request and producing generic output**: wastes tokens
  and the user's time; they have to redo it.
- **Hardcoding refusal on specific phrases**: brittle; doesn't
  generalize across request phrasings.

## Solution

Added `scripts/triage_guard.py` — a Python module with 4 known doomed
classes:

| Class | Pattern | Missing input |
| --- | --- | --- |
| 1 | "implement X" with no spec | acceptance criteria, target file |
| 2 | "review this entire repo" with no scope | file list or focus area |
| 3 | "write tests for everything" with no target module | target file path |
| 4 | "fix all the bugs" with no bug list | bug list or repro steps |

Each class has:
- **patterns**: regex list, any match triggers consideration
- **qualifiers**: regex list, if any matches, request is NOT doomed
  (e.g. "implement X with acceptance criteria Y" is fine)
- **missing_input_required**: what to ask the user for

The CLI emits a structured REFUSE message:
```
[agent-accelerator] REFUSE: request matches Class N (<name>).
Ask the user for: <specific missing input>.
Set AGENT_ACCELERATOR_SKIP_GUARD=1 to bypass.
```

Wired into SKILL.md as LAW 9 and routing_rules.md as Rule 12.

## Why This Works

The qualifier-based approach solves the brittleness problem: a request
like "implement a notes app" triggers Class 1, but "implement a notes
app with these acceptance criteria: ..." doesn't, because the qualifier
regex matches "acceptance criteria."

The `AGENT_ACCELERATOR_SKIP_GUARD=1` env var escape hatch ensures the
gate is advisory, not tyrannical — users who really want to proceed
can bypass it.

The structured REFUSE message gives the LLM a concrete script to emit,
rather than forcing it to invent a clarification request each time.

## Prevention

- `tests/test_triage_guard.py` has 12 tests covering all 4 classes plus
  qualifier bypass, env-var bypass, and edge cases.
- The 4 classes are documented in SKILL.md LAW 9 so contributors know
  what triggers refusal.
- Adding a new class requires editing `_CLASSES` in `triage_guard.py`
  and adding a test — the friction is intentional.

## Related Issues

- Pattern source: `mvanhorn/last30days-skill` `lib/preflight.py:81-119`.
- See also: `docs/solutions/architecture/hoist-output-contract-to-top-2026-06-21.md`
  (LAW 9 is hoisted to the top of SKILL.md).
- Research report: `/home/z/my-project/worklog.md` Task ID 2-c.
