# Cost-Aware Model Selection

Pick the **cheapest sufficient** model for every subtask. Over-provisioning wastes
tokens and time; under-provisioning produces bad output that needs rework (which
is even more expensive).

## Model tier reference (Super Z / Claude / OpenAI equivalents)

| Tier | Super Z | Claude Code | OpenAI | Strength |
| --- | --- | --- | --- | --- |
| **Fast** | `haiku` | haiku | gpt-4o-mini | Trivial tasks, formatting, search |
| **Standard** | `sonnet` | sonnet | gpt-4o | Normal writing, coding, analysis |
| **Deep** | `opus` | opus | o1 / o3 | Hard reasoning, architecture, long-form |

## Decision matrix

### Use `haiku` (fast/cheap) for:

- File format conversions (JSON ↔ YAML ↔ CSV)
- Renaming variables across a codebase
- Reading a file and extracting a specific field
- Generating boilerplate (function signatures, class skeletons)
- Simple regex matching / find-and-replace
- Summarizing a single short document (<2000 tokens)
- Answering "what is X?" factual questions
- Generating test cases for self-contained functions
- Running `reuse_scan.py` and interpreting output

### Use `sonnet` (standard) for:

- Writing document sections (reports, PRDs, design docs)
- Implementing well-specified code modules
- Generating charts with non-trivial styling
- Multi-file refactors with clear specs
- Analyzing CSV/JSON data and producing summary statistics
- Code review against a checklist
- Translating between languages
- Generating detailed test plans
- Most deliverable-creation tasks

### Use `opus` (deep) for:

- Architecture design (system design, schema design, API design)
- Long-form writing (>5000 words) requiring sustained coherence
- Debugging subtle bugs that resist pattern-matching
- Cross-cutting refactors affecting many modules
- Decisions with significant trade-offs (e.g., monolith vs microservices)
- Security review of authentication / authorization code
- Novel problems not covered by existing patterns

## Cost-estimation heuristic

Token cost ≈ (input_tokens × input_rate) + (output_tokens × output_rate)

Rough ratios (Claude pricing as of 2025):
- haiku: $0.25 / $1.25 per M tokens (in/out)
- sonnet: $3 / $15 per M tokens
- opus: $15 / $75 per M tokens

**Rule of thumb**: opus is 60× more expensive than haiku per token. Only use opus
when sonnet demonstrably cannot do the task.

## How to dispatch in each runtime

### Super Z

Pass `model` parameter to the `Task` tool:

```python
Task(
    description="extract fields",
    prompt="Read /path/file.json and extract the 'id' and 'email' fields...",
    subagent_type="general-purpose",
    model="haiku"  # ← explicit
)
```

If `model` is omitted, the subagent inherits the parent's model. **Always specify
explicitly** when delegating to a subagent.

### Claude Code

Use the `/model` command interactively, or set `CLAUDE_MODEL` env var:

```bash
CLAUDE_MODEL=claude-haiku-4-5  # for a single session
```

For subagents in Claude Code, prepend the model in the prompt:

```
@haiku read this file and extract...
```

### Cursor

Use the model picker in the UI, or set per-file `.cursorrules` with a `model:` field.

### Generic agents

If the runtime doesn't expose per-task model selection, fall back to using
`sonnet` for the main loop and only escalate to `opus` when you detect a hard
problem (failed attempts, user frustration, architectural decisions).

## Anti-patterns to avoid

### ❌ "Use opus for everything to be safe"
Wastes 60× the cost. Most tasks are sonnet-level. Reserve opus for genuinely hard problems.

### ❌ "Use haiku to write the whole report"
Haiku can't sustain coherence across 5000+ words. You'll get shallow, repetitive
output that needs full rework — more expensive than just using sonnet.

### ❌ "Switch models mid-task without reason"
Each model switch loses context. Pick a tier at the start and stick with it for
the duration of a subtask. Only escalate if the model demonstrably fails.

### ❌ "Use the same model for research and writing"
Research (search + summarize) → haiku. Writing (synthesize + draft) → sonnet.
Splitting these saves cost without quality loss.

## Cost-aware dispatch example (Super Z)

```python
# Step 1: research phase — cheap and parallel
research_results = [
    Task(description="search X", prompt="...", subagent_type="general-purpose", model="haiku"),
    Task(description="search Y", prompt="...", subagent_type="general-purpose", model="haiku"),
    Task(description="read file Z", prompt="...", subagent_type="Explore", model="haiku"),
]  # all 3 in ONE message

# Step 2: synthesis phase — standard
synthesis = Task(
    description="synthesize findings",
    prompt=f"Based on: {research_results}. Write a 1500-word analysis...",
    subagent_type="general-purpose",
    model="sonnet"
)

# Step 3: hard architectural decision — escalate
architecture = Task(
    description="design system",
    prompt="Given these constraints, design the system architecture...",
    subagent_type="Plan",
    model="opus"
)
```

Total cost ≈ 3 × haiku + 1 × sonnet + 1 × opus, vs. the naive approach of
5 × opus which would cost ~30× more.
