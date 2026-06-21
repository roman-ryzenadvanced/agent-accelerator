---
title: Hoist OUTPUT CONTRACT and LAWs to top of SKILL.md
date: 2026-06-21
category: docs/solutions/architecture
module: SKILL.md
problem_type: design_decision
component: skill_loader
severity: high
applies_when:
  - Authoring or restructuring any always-on skill's SKILL.md
  - Reviewing whether critical rules are likely to be read by the LLM
symptoms:
  - LLM skips rules that live deep in a long SKILL.md
  - Same routing mistake recurs despite the rule existing in SKILL.md
  - User reports "the skill isn't following its own LAWs"
root_cause: missing_workflow_step
resolution_type: doc_fix
related_components:
  - SKILL.md
  - router/routing_rules.md
tags:
  - skill-loader
  - skilling
  - always-on
  - rule-hoisting
---

# Hoist OUTPUT CONTRACT and LAWs to top of SKILL.md

## Context / Problem

In v1.0.0, agent-accelerator's `SKILL.md` placed the "5-step acceleration
protocol" overview first, with the actual hard rules buried deeper in
`router/routing_rules.md`. On 2026-06-21, research on the
`mvanhorn/last30days-skill` repo surfaced an empirical finding: LLMs read
the first ~1000 lines of an always-on SKILL.md and silently skip the rest.
That repo's author had been forced to add multi-tier reinforcement (the
same rule restated 4× at different depths) and a "PRE-PRESENT SELF-CHECK"
numbered checklist to compensate for the file being too long.

## Symptoms / What Didn't Work

- **Putting rules only in router/routing_rules.md**: works for humans
  reading the repo, fails for LLMs that auto-load SKILL.md and never
  explicitly load the router files unless pointed at them.
- **Adding a "Reference files" table at the bottom of SKILL.md**: LLM
  skipped it because it lived below the first-read window.
- **Restating every rule inline in SKILL.md**: tripled the file length
  and made maintenance painful (rule updated in one place, not the other).

## Solution

Hoist a compact `OUTPUT CONTRACT (READ BEFORE EMITTING YOUR RESPONSE)`
section to the top of SKILL.md, immediately after the frontmatter. The
section contains 10 LAWs (1 per hard rule), each ≤80 words. Each LAW
references the full rule in `router/routing_rules.md` for details.

The section opens with a justification block explaining WHY it's hoisted,
so future contributors don't move it back down.

## Why This Works

LLMs auto-load SKILL.md on every turn. Putting the LAWs in the first 120
lines (well within the 1000-line first-read window) ensures they're in
the model's active context on every turn. The "see router/routing_rules.md"
reference lets the model load full detail only when a LAW fires, keeping
the auto-load token cost low.

The hoisted section is also the first thing a human reader sees, which
makes the skill's contract obvious without reading the full SKILL.md.

## Prevention

- `tests/test_agent_accelerator.py::TestSkillMetadata::test_output_contract_at_top`
  asserts the `## OUTPUT CONTRACT` heading appears within the first 50
  lines of SKILL.md.
- `CONTRIBUTING.md` warns against moving the section.
- The section's own header text explains why it's hoisted, so a future
  contributor who moves it has to actively delete the justification.

## Related Issues

- Pattern source: `mvanhorn/last30days-skill` `SKILL.md:94-219` (OUTPUT
  CONTRACT block hoisted in v3.0.8 with explicit justification at line 111).
- See also: `docs/solutions/architecture/re-read-check-before-complete-2026-06-21.md`
  (RE-READ CHECK LAW 8 is one of the hoisted LAWs).
- Research report: `/home/z/my-project/worklog.md` Task ID 2-c.
