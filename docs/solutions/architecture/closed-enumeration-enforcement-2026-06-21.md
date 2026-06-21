---
title: Closed-enumeration enforcement for triage labels
date: 2026-06-21
category: docs/solutions/architecture
module: tests/test_routing_convention.py
problem_type: design_decision
component: triage_router
severity: medium
applies_when:
  - Adding new triage types or routing labels
  - Reviewing PRs that touch router/*.md or patterns/*.md
symptoms:
  - LLM invents labels like "T2.5" or "T3-ish" that don't exist
  - LLM uses "GREENISH" or "YELLOWISH" for subagent dispatch
  - Routing labels drift across files (one file says T1, another says Type1)
root_cause: missing_workflow_step
resolution_type: code_fix
related_components:
  - router/triage.md
  - patterns/subagent_dispatch.md
  - tests/test_routing_convention.py
tags:
  - closed-enumeration
  - triage
  - label-drift
  - convention-test
---

# Closed-enumeration enforcement for triage labels

## Context / Problem

In v1.0.0, agent-accelerator's triage types (T0/T1/T2/T3/T4), routing
rule numbers (1-10), and subagent dispatch labels (GREEN/RED/YELLOW)
were defined in prose but had no machine-checkable closed enumeration.
The LLM was free to invent intermediate labels like "T2.5" or
"GREENISH" that drifted from the canonical set.

Research on `danielmiessler/Personal_AI_Infrastructure` v5.0.0 surfaced
their "Capability-Name Audit Gate" pattern (in
`ALGORITHM/v6.3.0.md:39-65`): the thinking-capability vocabulary is a
CLOSED ENUMERATION, and any name not in the list verbatim is a "phantom"
that counts as a CRITICAL FAILURE.

## Symptoms / What Didn't Work

- **Listing allowed labels in a doc**: the LLM still invented
  intermediates because it didn't read the doc.
- **Grepping for specific phantoms**: brittle; new phantoms appeared
  faster than the grep list could be updated.
- **Asking the LLM nicely to use canonical labels**: advisory only; no
  enforcement.

## Solution

Added `tests/test_routing_convention.py::TestClosedEnumeration` which
greps every `router/*.md` and `patterns/*.md` for labels matching
`T\d+(\.\d+)?` and `GREEN|RED|YELLOW(ISH)?`, then asserts every match
is in the canonical set:

- Triages: `T0, T1, T2, T3, T4`
- Dispatch: `GREEN, RED, YELLOW`

Any match outside the canonical set fails the test.

## Why This Works

The test runs in CI on every PR. A contributor who introduces "T2.5"
in a router file gets a test failure that names the violation and the
file:line. This converts the closed-enumeration rule from prose
advisory into mechanical enforcement.

The test is deliberately strict — it greps for `\d+\.\d+` patterns
specifically to catch "T2.5" and "T3.5" phantoms, not just label
inventions.

## Prevention

- `tests/test_routing_convention.py::TestClosedEnumeration` runs on
  every PR.
- Adding a new triage type requires updating both `router/triage.md`
  AND the `CANONICAL_TRIAGE_TYPES` set in the test — the friction is
  intentional.
- The test's docstring references this solutions entry so contributors
  understand why it exists.

## Related Issues

- Pattern source: `danielmiessler/Personal_AI_Infrastructure`
  `Releases/v5.0.0/.claude/PAI/ALGORITHM/v6.3.0.md:39-65`.
- See also: `docs/solutions/architecture/hoist-output-contract-to-top-2026-06-21.md`
  (LAW 1 references the closed enumeration).
- Research report: `/home/z/my-project/worklog.md` Task ID 2-d.
