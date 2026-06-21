---
title: RE-READ CHECK gate before Complete
date: 2026-06-21
category: docs/solutions/architecture
module: router/routing_rules.md, SKILL.md
problem_type: design_decision
component: completion_gate
severity: high
applies_when:
  - Any non-trivial task with ≥3 explicit user asks
  - Before calling Complete tool on web-dev tasks
  - Before declaring any T1/T2/T3/T4 deliverable done
symptoms:
  - User reports "you missed X" after the agent declared the task complete
  - User repeats the request because part of it was missed
  - Complete fires prematurely with 1-2 of N asks still undone
root_cause: missing_workflow_step
resolution_type: doc_fix
related_components:
  - SKILL.md (LAW 8)
  - router/routing_rules.md (Rule 11)
tags:
  - completion-gate
  - re-read-check
  - missed-ask
  - complete-tool
---

# RE-READ CHECK gate before Complete

## Context / Problem

In v1.0.0, agent-accelerator's Rule 10 required calling `Complete` for
Next.js projects, but did NOT verify that all explicit user asks were
addressed before Complete fired. This led to the "missed ask" failure
mode: the agent would complete a task, the user would respond with "you
missed X", and the agent would have to redo work.

Research on `danielmiessler/Personal_AI_Infrastructure` v5.0.0 surfaced
their `RE-READ CHECK` gate (in `ALGORITHM/v6.3.0.md:553-564`), which
targets the "missed ask" cluster — PAI cites this as **82% of user
complaints**.

## Symptoms / What Didn't Work

- **"Did you do everything?" self-check**: too generic. The model says
  "yes" even when it missed asks, because it interprets "everything" as
  "everything I remember doing."
- **Trusting the TODO list as complete**: the agent crosses off items
  it actually did, but never noticed asks that weren't in the TODO
  because they were implicit in the user's phrasing.
- **Asking the user "anything else?"**: shifts the burden back to the
  user, who already stated their asks once and shouldn't have to repeat.

## Solution

Added Rule 11 to `router/routing_rules.md` and LAW 8 to `SKILL.md`:
before calling `Complete` (or declaring any non-trivial task done), the
agent MUST emit a `🔄 RE-READ:` block enumerating every explicit ask
from the user's last message, quoting distinctive phrasing:

```
🔄 RE-READ:
 🔄 [ask 1 — quote distinctive phrasing]: [✓ addressed | ✗ missed | SKIP reason]
 🔄 [ask 2 — quote distinctive phrasing]: [✓ addressed | ✗ missed | SKIP reason]
```

**Blocking rule: ANY `✗` blocks Complete.**

The "quote distinctive phrasing" requirement is the key innovation —
generic "did you do everything?" checks pass even when asks were missed.
Quoting the user's literal phrasing forces real verification.

## Why This Works

The gate converts the "missed ask" failure mode from a post-hoc user
complaint into a pre-Complete agent catch. By forcing the agent to
enumerate asks verbatim, it can't claim "yes I did everything" without
actually checking each one.

The blocking rule (`ANY ✗ blocks Complete`) ensures the gate has teeth.
Without it, the gate would be advisory and the agent would proceed
anyway.

The "quote distinctive phrasing" requirement defeats the failure mode
where the agent invents a generic ask ("did the user want a doc? yes")
instead of checking the actual asks ("did the user want a 'competitive
matrix' in the PRD?").

## Prevention

- `tests/test_routing_convention.py::TestRoutingRulesStructure::test_rule_11_re_read_check_exists`
  asserts Rule 11 exists in routing_rules.md.
- `tests/test_routing_convention.py::TestSkillMdStructure::test_law_8_re_read_check_exists`
  asserts LAW 8 exists in SKILL.md.
- The RE-READ block format is documented in both SKILL.md and
  routing_rules.md so contributors can't drift the format.

## Related Issues

- Pattern source: `danielmiessler/Personal_AI_Infrastructure`
  `Releases/v5.0.0/.claude/PAI/ALGORITHM/v6.3.0.md:553-564`.
- PAI capability row: `capabilities.md:17` ("ReReadCheck — Targets the
  82% 'missed ask' complaint cluster").
- See also: `docs/solutions/architecture/hoist-output-contract-to-top-2026-06-21.md`
  (LAW 8 is hoisted to the top of SKILL.md).
- Research report: `/home/z/my-project/worklog.md` Task ID 2-d.
