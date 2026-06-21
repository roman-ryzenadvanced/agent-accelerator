# REALIGNMENT — Agent Accelerator Strategic Docs

This directory contains the meta-level strategic documents for
agent-accelerator: the cross-cutting invariants that never get violated,
and the open decisions that need resolution.

Pattern source: `chopratejas/headroom` `REALIGNMENT/` directory (14
phased realignment docs), adapted to a smaller scope.

## Files

| File | Purpose |
| --- | --- |
| `00-overview.md` | Executive summary of the skill's protocol + 3 highest-priority invariants |
| `01-invariants.md` | 10 protocol-level invariants that NEVER get violated by any PR |
| `02-decisions-needed.md` | Open routing decisions with recommendation / alternative / risk |

## When to read these

- **Contributing a PR**: read `01-invariants.md` first to make sure your change doesn't violate an invariant
- **Reviewing a PR**: check the change against the invariants; if it violates one, request changes
- **Deciding roadmap**: read `02-decisions-needed.md` to see what's still open
- **Onboarding**: read `00-overview.md` first, then the rest of this directory

## Relationship to other docs

- `CHANGELOG.md` records what shipped
- `docs/solutions/` records why specific decisions were made
- `REALIGNMENT/01-invariants.md` records what must NEVER change
- `REALIGNMENT/02-decisions-needed.md` records what hasn't been decided yet

These four together form the complete decision history of the skill.
