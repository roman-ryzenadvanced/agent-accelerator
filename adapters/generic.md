# Generic Adapter (Claude Code / Cursor / Generic Agents)

Portable mappings for runtimes that don't have Super Z's specific tool names.
Use this when running the accelerator protocol in Claude Code, Cursor, Aider,
Continue, or any other agent CLI.

## Concept → Generic equivalent

| Accelerator concept | Generic equivalent | Notes |
| --- | --- | --- |
| Triage | Inline reasoning + verbalized "Triage: T1" | Just say it out loud |
| Reuse scan | `find` / `fd` + `rg` + `ls` | Or use the bundled reuse_scan.py |
| Plan-first (TODO) | Markdown TODO list in chat | Visible to user, editable |
| Clarification | Verbalized questions OR structured prompt | Ask 6-8 batched |
| Outline | Markdown outline in chat | Visible to user |
| Skill loading | Read SKILL.md + referenced files manually | No Skill tool — must read files |
| File reads | `cat` / `Read` tool / `bat` | Batch when possible |
| File searches | `rg` (ripgrep) / `fd` / `grep` | Batch with `&` or parallel shell |
| File writes | `Write` tool / heredoc / `tee` | Always read before edit |
| Subagent dispatch | `@haiku` / `@sonnet` / `@opus` mentions | Or background shell jobs |
| Web dev completion | "Project complete" message | No formal Complete tool |
| Worklog | Append to `worklog.md` | Same convention |

## Claude Code specifics

### Model selection
```bash
# Set model for session
/model claude-haiku-4-5    # fast/cheap
/model claude-sonnet-4-5   # standard
/model claude-opus-4-1     # deep
```

### Subagent dispatch
```
# In a single message, dispatch 3 parallel subagents:
@haiku read /path/file_a and extract all URLs
@haiku read /path/file_b and extract all email addresses
@haiku read /path/file_c and extract all phone numbers
```

### Plan-first
Use the `/plan` command or just emit a markdown TODO list:

```markdown
## Plan
1. [ ] Read user requirements
2. [ ] Triage task type
3. [ ] Scan for reusable assets
4. [ ] Draft outline
5. [ ] Write content
6. [ ] Save to deliverable location
```

### AskUserQuestion equivalent
Claude Code doesn't have a structured question tool. Use verbalized questions
in chat:

```
Before I write the PRD, I need to confirm 6 things:
1. Audience: engineers / investors / execs / general?
2. Tone: formal / casual / academic / persuasive?
3. Length: ~500 / ~1500 / ~3000 words?
4. Style: minimalist / editorial / data-heavy / visual?
5. Must-include sections?
6. Output format: .docx / .pdf / .md?
```

Wait for the user's reply before proceeding.

## Cursor specifics

### Model selection
Use the model picker in the UI, or set per-file `.cursorrules`:

```yaml
# .cursorrules
model: claude-sonnet-4-5
```

### Plan-first
Use the Composer panel to draft the plan, then execute.

### Reuse scan
Cursor doesn't have a built-in equivalent. Use the bundled `reuse_scan.py`:

```bash
python3 skills/agent-accelerator/scripts/reuse_scan.py \
  --query "logo" --dir ./assets --limit 5
```

## Generic CLI agents (Aider / Continue / etc.)

### Triage
Verbalize: "Triage: this is a T1 (document) task. Loading docx skill..."

### Reuse scan
```bash
# Find by filename
fd -e png -e svg "logo|brand" ./download

# Find by content
rg -l "logo" ./download
```

### Plan-first
Use markdown TODO in chat. Wait for user confirmation before proceeding
(especially for deliverables).

### Subagent dispatch
Most generic CLIs don't support true subagents. Either:
- Use background shell jobs for parallel mechanical work
- Do everything inline (sacrifice parallelism for portability)

## Skill loading (when no Skill tool exists)

Without a Skill tool, the agent must manually read the SKILL.md and follow its
references. Protocol:

1. Read `skills/<name>/SKILL.md`
2. Parse the references section
3. Read every referenced file
4. Follow nested references recursively (skill files form a dependency chain)
5. Only then start content generation

This is error-prone. If the runtime supports a Skill tool, prefer it.

## Plan-first gate (when no TodoWrite tool exists)

Emit a markdown list in chat:

```markdown
## Plan (please confirm before I proceed)

1. [Step 1] — estimated 5 min
2. [Step 2] — estimated 10 min
3. [Step 3] — estimated 15 min

Total estimated: 30 min

Reply "go" to proceed, or edit the plan.
```

Wait for explicit confirmation. Don't start work on faith.

## Parallel tool calls (when no batch API exists)

If the runtime processes one tool call per message (older CLIs), use background
shell jobs:

```bash
# Launch 3 parallel research jobs
( curl -s "https://api.example.com/topic-a" > /tmp/a.json ) &
( curl -s "https://api.example.com/topic-b" > /tmp/b.json ) &
( curl -s "https://api.example.com/topic-c" > /tmp/c.json ) &
wait
# Now read /tmp/a.json, /tmp/b.json, /tmp/c.json
```

Or use `xargs -P`:

```bash
echo -e "a\nb\nc" | xargs -P 3 -I {} sh -c 'curl -s "https://api.example.com/topic-{}" > /tmp/{}.json'
```

## Worklog protocol (universal)

After completing any non-trivial task, append to `worklog.md`:

```bash
cat >> worklog.md << 'EOF'

---
Task ID: [N]
Agent: [name]
Task: [description]

Work Log:
- [step 1]
- [step 2]

Stage Summary:
- [results]
EOF
```

This works in any runtime.

## File path conventions (portable)

| Path | Purpose |
| --- | --- |
| `./scripts/` | Generation scripts |
| `./download/` | Final user-facing deliverables |
| `./worklog.md` | Shared work log |
| `./skills/<name>/` | Skill directories |

(For Super Z, prefix all with `/home/z/my-project/`.)

## Anti-patterns

### ❌ Assuming the runtime has a Skill tool
Most don't. Always fall back to manual file reading.

### ❌ Assuming parallel tool calls are supported
Many CLIs process one call per message. Use background shell jobs as a fallback.

### ❌ Skipping plan-first because there's no TodoWrite tool
Plan-first is a CONCEPT, not a tool. Use markdown TODOs in chat.

### ❌ Skipping the worklog because "this runtime doesn't have one"
The worklog is a markdown file. Any runtime can write to it.

## Compatibility matrix

| Runtime | Skill tool | Parallel tools | AskUserQuestion | TodoWrite | Subagents |
| --- | --- | --- | --- | --- | --- |
| Super Z | ✅ | ✅ | ✅ | ✅ | ✅ |
| Claude Code | ❌ (manual) | ✅ | ❌ (verbal) | ❌ (markdown) | ✅ (@mentions) |
| Cursor | ❌ (manual) | ⚠️ (limited) | ❌ (verbal) | ❌ (markdown) | ⚠️ (Composer) |
| Aider | ❌ | ❌ | ❌ | ❌ | ❌ |
| Continue | ❌ | ⚠️ | ❌ | ❌ | ❌ |

For runtimes marked ❌, use the generic fallbacks described above.
