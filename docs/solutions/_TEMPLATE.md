---
title: <one-line title, often the symptom>
date: YYYY-MM-DD
category: docs/solutions/<architecture|logic-errors|workflow-issues|integration-issues>
module: <file path of the affected module, e.g. scripts/reuse_scan.py>
problem_type: <design_decision|logic_error|workflow_issue|integration_issue>
component: <subsystem name, e.g. triage_router>
severity: <low|medium|high>
applies_when:           # optional, for design-decision files
  - <situation 1>
  - <situation 2>
symptoms:               # for bug-fix files
  - <observable symptom 1>
  - <observable symptom 2>
root_cause: <config_error|logic_error|missing_workflow_step|...>
resolution_type: <code_fix|doc_fix|design_decision|...>
related_components:
  - <component 1>
  - <component 2>
tags:
  - <tag 1>
  - <tag 2>
---

# <title>

## Context / Problem

<2-3 paragraphs describing what happened, when, and why it mattered. Include
the date of the incident and the user-visible symptom. Be specific.>

## Symptoms / What Didn't Work

<Bullet list of rejected alternatives WITH reasons. This section is the
unique value of this archive — it captures the dead ends so a future
contributor doesn't re-walk them.>

- <Alternative 1>: <why it didn't work>
- <Alternative 2>: <why it didn't work>
- <Alternative 3>: <why it didn't work>

## Solution

<Concrete fix with code snippets, file paths, and rationale.>

```python
# Example code or pseudocode if relevant
```

## Why This Works

<Root-cause analysis. Explain WHY the solution addresses the underlying
problem, not just the symptom.>

## Prevention

<How to prevent recurrence — convention tests, docstring discipline,
CI checks, etc.>

- <Prevention measure 1>
- <Prevention measure 2>

## Related Issues

<PR/issue links + cross-references to other docs/solutions/ files>

- See also: `docs/solutions/<category>/<other-entry>.md`
- Reference: <external link if applicable>
