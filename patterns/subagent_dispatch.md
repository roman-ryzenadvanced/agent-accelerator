# Subagent Dispatch Matrix

Subagents (the `Task` tool in Super Z, `@` mentions in Claude Code) are powerful
but dangerous. They run in isolated contexts — they do NOT see the conversation
history, skill instructions, or user preferences. Misuse them and you'll get
mechanically-correct-but-context-wrong outputs.

## The dispatch rule

> **Delegate mechanical work. Keep context-heavy work inline.**

"Mechanical" = the task can be fully specified in a self-contained prompt.
"Context-heavy" = the task depends on conversation history, skill rules, or
user preferences that can't be compressed into a prompt.

## When to delegate (GREEN ✅)

### 1. Independent file searches
```python
Task(
    description="find all API endpoints",
    prompt="Grep the codebase for route definitions (Flask @app.route, FastAPI @router.get, Next.js API routes). Return a JSON list of {file, line, method, path}.",
    subagent_type="Explore",
    model="haiku"
)
```
Why it's safe: the search is fully specified, no context needed.

### 2. Independent code module implementation (with detailed spec)
```python
Task(
    description="implement CSV parser",
    prompt="""Implement a CSV parser module at /home/z/my-project/scripts/csv_parser.py with:
    - Function: parse_csv(filepath: str) -> List[Dict[str, str]]
    - Handle quoted fields, escaped quotes, embedded newlines (RFC 4180)
    - Raise ValueError on malformed input with line number
    - Include docstrings and 5+ test cases in __main__
    Return the file path when done.""",
    subagent_type="general-purpose",
    model="sonnet"
)
```
Why it's safe: the spec is fully self-contained.

### 3. Format conversions
```python
Task(
    description="convert JSON to YAML",
    prompt="Read /path/input.json and write the same data as YAML to /path/output.yaml. Preserve key order. Use 2-space indent.",
    subagent_type="general-purpose",
    model="haiku"
)
```

### 4. Test generation for self-contained code
```python
Task(
    description="generate pytest tests",
    prompt="""Read /path/my_module.py and generate pytest tests at /path/test_my_module.py covering:
    - All public functions
    - Edge cases (empty input, None, max int, unicode)
    - Error cases (invalid input raises expected exception)
    Use parametrize. Aim for 90%+ coverage.""",
    subagent_type="general-purpose",
    model="sonnet"
)
```

### 5. Research queries (web search + summarize)
```python
Task(
    description="research X",
    prompt="Use web_search to find 3-5 authoritative sources about [topic]. For each, use web_reader to extract content. Return a 500-word summary with citations.",
    subagent_type="general-purpose",
    model="haiku"
)
```

### 6. Multi-file parallel research (batch dispatch)
```python
# In ONE message, dispatch 3 parallel research subagents
Task(description="research topic A", ..., model="haiku")
Task(description="research topic B", ..., model="haiku")
Task(description="research topic C", ..., model="haiku")
```

## When NOT to delegate (RED ❌)

### 1. Writing document content that must follow skill rules
```python
# WRONG — subagent doesn't know about docx skill's formatting rules
Task(description="write PRD section", prompt="write the executive summary")
```
Why it's wrong: the subagent doesn't have the docx skill's design-system.md,
common-rules.md, or faq.md loaded. It'll produce content that violates the
skill's formatting requirements.

**Correct**: write the section inline in the main agent.

### 2. Decisions that depend on conversation context
```python
# WRONG — subagent doesn't know the user previously rejected approach X
Task(description="decide architecture", prompt="pick between REST and GraphQL")
```
**Correct**: make the decision inline, referencing the prior conversation.

### 3. Tasks requiring user-preference awareness
```python
# WRONG — subagent doesn't know the user prefers minimalist style
Task(description="design logo", prompt="design a logo for the company")
```
**Correct**: either inline, OR pass the user preference explicitly in the prompt:
`"User prefers minimalist Swiss design. Design a logo accordingly."`

### 4. Anything that needs the skill chain loaded
```python
# WRONG — subagent doesn't have docx/xlsx/pptx skill instructions
Task(description="generate docx", prompt="create a Word document with...")
```
**Correct**: the MAIN agent invokes the Skill and does the work. Subagents can't
invoke Skills.

### 5. Tasks with multi-turn clarification needs
```python
# WRONG — subagent can't ask the user follow-up questions
Task(description="write report", prompt="write a report on X")
```
**Correct**: inline, so the agent can use AskUserQuestion when needed.

## When to be careful (YELLOW ⚠️)

### 1. Long code modules (>500 lines)
Delegate the implementation, but REVIEW the result inline before saving.

### 2. Code with security implications (auth, crypto, input validation)
Delegate only if the spec is extremely detailed. Otherwise inline.

### 3. Tasks that touch multiple files
OK to delegate if the spec lists every file. Otherwise inline.

### 4. Tasks with creative judgment (logos, marketing copy, names)
OK to delegate for a DRAFT, but expect to refine inline.

## The dispatch checklist

Before delegating, verify:

- [ ] Can a fresh agent do this task with ONLY the prompt I'm about to write?
- [ ] Does the task require any conversation context? (If yes → inline)
- [ ] Does the task require skill instructions? (If yes → inline)
- [ ] Does the task require user preferences? (If yes → either inline OR pass prefs explicitly)
- [ ] Can the task run in parallel with other work? (If yes → delegate + batch)
- [ ] Is the task mechanical enough for `haiku`? (If yes → use haiku, save tokens)

## Task ID convention

When dispatching subagents, assign Task IDs that reflect the global plan:

- `1` — first task in the plan
- `2-a`, `2-b`, `2-c` — three parallel subtasks at step 2
- `3` — sequential third step

Pass the Task ID in the prompt so the subagent can reference it in the worklog:

```python
Task(
    description="research topic A",
    prompt="""Task ID: 2-a
    
    Read /home/z/my-project/worklog.md first to understand prior work.
    
    Research topic A and return a 500-word summary.
    
    After finishing, append a worklog entry to /home/z/my-project/worklog.md
    using the standard template (Task ID: 2-a, Agent: general-purpose, ...).""",
    subagent_type="general-purpose",
    model="haiku"
)
```

## Cost-aware dispatch

Always specify the `model` parameter when delegating:

| Subtask type | Model |
| --- | --- |
| File search / format conversion / simple extraction | `haiku` |
| Code implementation / test generation / research | `sonnet` |
| Architecture design / hard debugging / long-form | `opus` |

If `model` is omitted, the subagent inherits the parent's model — usually
wasteful for mechanical tasks.

## Anti-patterns

### ❌ "Delegate everything to save my context"
Subagents can't access skills or conversation. Delegating context-heavy work
produces context-wrong output. The "saved context" is wasted on rework.

### ❌ "Delegate without specifying model"
You'll burn opus tokens on haiku-suitable tasks. Always specify.

### ❌ "Delegate without Task ID"
The worklog becomes untraceable. Always assign and pass the ID.

### ❌ "Delegate, then trust the output blindly"
Review subagent outputs against the original spec. Subagents hallucinate,
skip requirements, and misinterpret prompts. A 30-second review saves 30-minute
debugging sessions.

### ❌ "Sequential subagent calls when parallel would work"
If three subagents are independent, dispatch all three in ONE message. Don't
wait for #1 to finish before starting #2.
