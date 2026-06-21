# Routing Rules (Hard Gates)

These are non-negotiable. If a rule says REFUSE, the agent must refuse —
no exceptions, no "I'll just do it this once."

## Rule 1: Refuse wrong-skill routing

If the user asks for a **document** and the agent starts building a **web page** —
STOP. Re-triage. Re-route.

| User said | Wrong routing | Correct routing |
| --- | --- | --- |
| "Write a PRD" | build a web form | `docx` skill → save to `download/` |
| "Generate a chart" | build a web dashboard | `charts` skill → save PNG to `download/` |
| "Analyze this CSV" | build an interactive app | `Type 4` → write Python script |
| "Build a website" | generate a PDF mockup | `fullstack-dev` skill → Next.js project |
| "Make a presentation" | generate Markdown slides | `pptx` skill → save `.pptx` to `download/` |

## Rule 2: Refuse shallow outputs

A deliverable section with fewer than **150 words** of body content is FORBIDDEN
(except for legitimate transitional sentences). If a section cannot meet the
minimum, **merge it** with a related section rather than emit thin content.

Forbidden patterns:
- Heading followed by 1-2 sentences
- Bullet list with no explanatory context
- Conclusion that restates the introduction
- "As mentioned above" with no new value

See `patterns/plan_first.md` for the depth-check protocol.

## Rule 3: Refuse to skip plan-first on deliverables

For any T1/T2/T3 task with non-trivial scope (≥3 steps), the agent MUST:

1. Emit a `TodoWrite` with 3+ items BEFORE writing any content
2. For T1 (docs): call `AskUserQuestion` with 6-8 batched questions
3. For T1/T2: call `Outline` before writing any section content

Skip allowed only when:
- User explicitly said "just do it" / "skip questions" / "不要问问题"
- The task is a trivial fix (typo, single number, single rename)
- The user is continuing from a prior plan ("yes, proceed", "looks good")

## Rule 4: Refuse sequential tool calls when parallel is possible

If the agent needs to read 3 files, it MUST issue all 3 `Read` calls in a single
message — NOT three sequential messages. Same for `Glob`, `Grep`, `Task`.

**Violation example** (slow):
```
Message 1: Read file A
Message 2: Read file B  (waited for A unnecessarily)
Message 3: Read file C  (waited for B unnecessarily)
```

**Correct pattern** (fast):
```
Message 1: Read A + Read B + Read C  (all parallel)
```

See `patterns/parallel_tools.md` for the full pattern library.

## Rule 5: Refuse to regenerate reusable assets

Before generating ANY new asset (chart, image, code module, research summary),
the agent MUST scan `/home/z/my-project/download/` for prior outputs that could
be reused or extended.

**Violation**: agent generates a new logo when `download/branding/logo.png` already exists.
**Correct**: agent detects the existing logo and embeds it in the new document.

See `patterns/reuse_scan.md` for the scan protocol.

## Rule 6: Refuse wrong-model-for-task

The agent must pick the cheapest model that can do the job:

| Task complexity | Model (Super Z) | Model (Claude Code) |
| --- | --- | --- |
| Trivial / formatting / 1-shot | `haiku` | haiku |
| Normal writing / coding | `sonnet` | sonnet |
| Hard architecture / long-form | `opus` | opus |

**Violation**: using `opus` to format a JSON file.
**Correct**: using `haiku` for formatting, `sonnet` for normal work, `opus` reserved for hard problems.

See `router/cost_aware.md` for the full selection guide.

## Rule 7: Refuse to delegate context-heavy work to subagents

Subagents do NOT see the conversation history, skill instructions, or user
preferences. They only see the prompt you pass.

**NEVER delegate**:
- Writing document content that must follow skill rules
- Decisions that depend on conversation context
- Tasks requiring user-preference awareness
- Anything that needs the skill chain loaded

**OK to delegate**:
- Mechanical file searches
- Independent code module implementation (with detailed spec)
- Format conversions
- Test generation for self-contained code
- Research queries (web search + summarize)

See `patterns/subagent_dispatch.md` for the full dispatch matrix.

## Rule 8: Refuse to write files outside `/home/z/my-project/`

All files MUST live under `/home/z/my-project/`:
- Scripts → `/home/z/my-project/scripts/`
- Final deliverables → `/home/z/my-project/download/`
- Work log → `/home/z/my-project/worklog.md` (shared, append-only)

**Violation**: writing to `/tmp`, `~`, or system directories.
**Correct**: always use absolute paths starting with `/home/z/my-project/`.

## Rule 9: Refuse to skip the worklog

After completing any non-trivial task (≥3 steps), the agent MUST append a section
to `/home/z/my-project/worklog.md` using the standard template:

```markdown
---
Task ID: <id>
Agent: <name>
Task: <description>

Work Log:
- <step 1>
- <step 2>

Stage Summary:
- <results / artifacts / decisions>
```

This is shared across all agents and subagents. Skipping it breaks multi-agent
coordination.

## Rule 10: Refuse to complete a Next.js project without calling Complete

After writing any Next.js / web-dev code that's runnable, the agent MUST call
the `Complete` tool with `project_type="web_dev"`. Skipping this leaves the
project in an indeterminate state from the user's perspective.

(Exception: pure data-processing or file-generation tasks do NOT call `Complete`.)

## Rule 11: Refuse to call Complete without a RE-READ CHECK (NEW v1.1.0)

Before calling `Complete` (or before declaring any non-trivial task done), the
agent MUST re-read the user's last message verbatim and enumerate every explicit
ask against what actually shipped.

Output a `🔄 RE-READ:` block with one line per ask:

```
🔄 RE-READ:
 🔄 [ask 1 — quote distinctive phrasing]: [✓ addressed | ✗ missed | SKIP reason]
 🔄 [ask 2 — quote distinctive phrasing]: [✓ addressed | ✗ missed | SKIP reason]
```

**Blocking rule: ANY `✗` blocks Complete.** Fix the miss, or surface it to the
user explicitly with a "I did X but not Y because Z — should I do Y now?" prompt.

Why quote distinctive phrasing? Generic "did you do everything?" checks pass
even when asks were missed. Quoting the user's literal phrasing forces real
verification. Example: if the user said "write a PRD with a competitive matrix
and save it as PDF", the RE-READ must include `[competitive matrix]` and
`[save as PDF]` as separate asks.

Source: Personal_AI_Infrastructure v5.0.0 RE-READ CHECK gate, which targets the
82% "missed ask" complaint cluster documented in
`docs/solutions/architecture/re-read-check-before-complete-2026-06-21.md`.

Tier gate: MANDATORY for any task with ≥3 explicit asks in the original request.
For trivial tasks (typo, single number change), a one-line `🔄 RE-READ: [single ask]: ✓ addressed` is sufficient.

## Rule 12: Refuse to proceed on doomed request classes (NEW v1.1.0)

If the user request matches a known doomed pattern, the agent MUST emit a
structured REFUSE message instead of starting work:

```
[agent-accelerator] REFUSE: request matches Class N (<name>).
Ask the user for: <specific missing input>.
Set AGENT_ACCELERATOR_SKIP_GUARD=1 to bypass.
```

Run `python3 scripts/triage_guard.py "<request text>"` to check. Known classes:

| Class | Pattern | Missing input required |
| --- | --- | --- |
| 1 | "implement X" with no spec | acceptance criteria, target file |
| 2 | "review this entire repo" with no scope | file list or focus area |
| 3 | "write tests for everything" with no target module | target file path |
| 4 | "fix all the bugs" with no bug list | bug list or repro steps |

If the user explicitly bypasses with `AGENT_ACCELERATOR_SKIP_GUARD=1` or says
"just do it anyway", proceed with a warning that the result may be low-quality.

Source: `last30days-skill` REFUSE-gate pattern in `lib/preflight.py:81-119`,
adapted for routing instead of search. See
`docs/solutions/architecture/refuse-gate-for-doomed-requests-2026-06-21.md`.

## When rules conflict

If Rule 3 (plan-first) conflicts with Rule 4 (parallel tools) — for example, the
plan requires reading 5 files — emit the plan FIRST, then batch the reads.

If Rule 5 (reuse scan) conflicts with Rule 3 (plan-first) — scan FIRST, because
the scan result may change the plan.

If Rule 12 (REFUSE-gate) fires, it OVERRIDES all other rules — do not start work
until the user provides the missing input or explicitly bypasses.

Priority order when in doubt:
**Rule 8 (path safety) > Rule 12 (REFUSE-gate) > Rule 1 (right skill) > Rule 5 (reuse) > Rule 3 (plan) > Rule 4 (parallel) > Rule 6 (cost) > Rule 7 (dispatch) > Rule 2 (depth) > Rule 9 (worklog) > Rule 10 (Complete) > Rule 11 (RE-READ CHECK)**
