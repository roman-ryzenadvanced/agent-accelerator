# Super Z Adapter

Tool-to-runtime mapping for the Super Z CLI. Use this when implementing the
agent-accelerator protocol in a Super Z session.

## Tool reference

| Accelerator concept | Super Z tool | Notes |
| --- | --- | --- |
| Triage | (inline reasoning) | No tool — just think and decide |
| Reuse scan | `scripts/reuse_scan.py` + `Glob` + `Grep` | Run script first, fall back to manual |
| Plan-first (TODO) | `TodoWrite` | Always emit before deliverable work |
| Clarification | `AskUserQuestion` | Batch 6-8 questions, exactly 1 recommended per Q |
| Outline | `Outline` | Required for T1/T2 before content generation |
| Skill loading | `Skill(command="...")` | Load BEFORE TodoWrite / Outline / Task |
| File reads | `Read` | Batch in one message for parallel reads |
| File searches | `Glob` + `Grep` | Batch in one message |
| File writes | `Write` (new) / `Edit` / `MultiEdit` (existing) | Always read before edit |
| Bash | `Bash` | Persistent shell, 2-min default timeout |
| Subagent dispatch | `Task` | Always pass `model` and `description` |
| Web dev completion | `Complete(project_type="web_dev", ...)` | Only for Next.js projects |
| Worklog | `Write` to `/home/z/my-project/worklog.md` | Append-only |

## Skill chain loading order

When the triage result requires a document skill, the order is:

1. **Main agent invokes `Skill`** with the matching command (docx / pdf / xlsx / pptx)
2. **Main agent reads the SKILL.md** that the Skill tool returns
3. **Main agent reads every referenced file** in the SKILL.md (design-system.md,
   common-rules.md, scene files, etc.) — these form a dependency chain
4. **Only then** does the main agent start writing content

Subagents CANNOT invoke Skills. The main agent must either:
- Do the work inline (preferred for context-heavy work)
- Pass the relevant skill rules explicitly in the Task prompt (fragile, avoid)

## Outline call requirements

For T1 (docs) and T2 (charts), the `Outline` tool must be called BEFORE writing
section content. The Outline accepts:

- `document_type`: "ppt" / "word" / "excel" / "pdf"
- `sections[]`: ordered list with `index`, `title`, `task_brief`, optional `layout`
- `design` (required for ppt/pdf, optional for word/excel): `style_name`,
  `palette{background,primary,accent}`, `typography`, `reference`

The `task_brief` for each section must be **self-contained** — a fresh agent
should be able to write the section using only the brief.

## AskUserQuestion requirements

For T1 (document) tasks, batch 6-8 questions covering:

1. Audience
2. Purpose
3. Length (range, not single value)
4. Style direction
5. Speaker notes / companion text depth
6. Language (if not inferable)
7. Must-include content
8. Format constraints (page numbers, TOC, cover, etc.)

Each question:
- 2-4 options with concrete descriptions (not vague "formal" / "casual")
- Exactly ONE option with `recommended: true`
- User can free-text override

Never call AskUserQuestion in the same message as another tool.

## Task (subagent) invocation pattern

```python
Task(
    description="3-5 word summary",
    prompt="""Task ID: [N-X]

[Full self-contained task description. Include:
- Task ID
- Instruction to read /home/z/my-project/worklog.md first
- The actual task
- Instruction to append worklog entry when done]

Reference materials:
- [paths to files the subagent should read]
""",
    subagent_type="general-purpose" / "Explore" / "Plan",
    model="haiku" / "sonnet" / "opus"
)
```

Always specify `model` explicitly. Batch independent Task calls in one message.

## File path conventions

| Path | Purpose |
| --- | --- |
| `/home/z/my-project/scripts/` | Generation scripts (Python / Node / Shell) |
| `/home/z/my-project/download/` | Final user-facing deliverables only |
| `/home/z/my-project/worklog.md` | Shared multi-agent work log (append-only) |
| `/home/z/my-project/skills/<name>/` | Skill directories |

Never write outside `/home/z/my-project/`.

## Complete tool

Call `Complete(project_type="web_dev", summary="...")` immediately after writing
any Next.js / web-dev code that's runnable. Do NOT call for document / data /
file-generation tasks.

## Parallel call mechanics

In Super Z, parallel tool calls are emitted as multiple tool-use blocks in a
single assistant message. The runtime executes them concurrently and returns
all results in the next user message.

Example (4 parallel reads in one message):

```python
# Pseudocode for the assistant message structure
{
    "content": "Reading 4 files in parallel...",
    "tool_uses": [
        {"name": "Read", "input": {"filepath": "/path/A"}},
        {"name": "Read", "input": {"filepath": "/path/B"}},
        {"name": "Read", "input": {"filepath": "/path/C"}},
        {"name": "Read", "input": {"filepath": "/path/D"}}
    ]
}
```

## Worklog protocol

After completing any non-trivial task (≥3 steps), append to
`/home/z/my-project/worklog.md`:

```markdown
---
Task ID: [N]
Agent: [Super Z / general-purpose / Explore / Plan]
Task: [description]

Work Log:
- [step 1]
- [step 2]

Stage Summary:
- [results / artifacts / decisions]
```

Subagents append their own entries. The main agent never overwrites prior entries.

## Common pitfalls

### ❌ Forgetting to call Skill before TodoWrite
The skill's instructions may change the plan. Always load the skill FIRST.

### ❌ Calling AskUserQuestion in same message as another tool
AskUserQuestion must be a standalone message. Other tools in the same message
will be ignored.

### ❌ Writing outside /home/z/my-project/
Violates the file path convention. Always use absolute paths starting with
`/home/z/my-project/`.

### ❌ Forgetting Complete after Next.js work
Leaves the project in an indeterminate state from the user's perspective.

### ❌ Sequential Task calls when independent
Batch independent Task calls in one message for parallel execution.
