# Solutions Archive

This directory is the structured decision archive for agent-accelerator.
Every non-trivial design decision, bug fix, or workflow pattern gets a
file here with YAML frontmatter so the archive is queryable.

## Why this exists

CHANGELOG records *what* was decided. This archive records *why*,
*what didn't work*, and *how to prevent recurrence*. Without it, future
contributors re-walk the same dead ends.

Pattern source: `mvanhorn/last30days-skill` `docs/solutions/` directory
(which itself was inspired by ADR practice).

## Structure

```
docs/solutions/
├── README.md                    # This file
├── _TEMPLATE.md                 # Copy this when adding a new entry
├── architecture/                # Design decisions affecting overall structure
│   └── <slug>-<YYYY-MM-DD>.md
├── logic-errors/                # Bugs in routing/triage/scoring logic
│   └── <slug>-<YYYY-MM-DD>.md
├── workflow-issues/             # Process / testing / release problems
│   └── <slug>-<YYYY-MM-DD>.md
└── integration-issues/          # Adapter / cross-runtime problems
    └── <slug>-<YYYY-MM-DD>.md
```

## Adding an entry

1. Copy `_TEMPLATE.md` to the appropriate subdirectory
2. Name it `<short-slug>-<YYYY-MM-DD>.md`
3. Fill in the YAML frontmatter
4. Write the body following the section structure
5. Add `tags:` that describe the affected components (e.g. `triage`, `reuse-scan`, `cost-aware`)
6. Add a CHANGELOG line referencing the new entry

## Querying

```bash
# Find all triage-related decisions
rg --type md 'tags:.*triage' docs/solutions/

# Find all high-severity issues
rg --type md 'severity:.*high' docs/solutions/

# Find all entries from June 2026
rg --type md 'date: 2026-06' docs/solutions/
```

## When to add an entry

**Add an entry when:**
- A routing decision has trade-offs that future contributors should understand
- A bug fix has a non-obvious root cause
- A workflow pattern was adopted after rejecting alternatives
- An integration issue required a workaround

**Don't add an entry for:**
- Trivial fixes (typos, formatting)
- Changes fully covered by CHANGELOG with no design decision
- Hypothetical concerns without a concrete incident
