# Parallel Tool Call Patterns

The biggest hidden time-waste in agent sessions is **sequential tool calls when
parallel would work**. Each sequential round-trip costs ~500ms-2s of latency;
parallel calls collapse that to a single round-trip.

## The golden rule

> **If two tool calls have no data dependency, they MUST be in the same message.**

A "data dependency" means: call B needs the RESULT of call A to construct its
arguments. If B's arguments can be written without seeing A's output, batch them.

## Pattern library

### Pattern 1: Parallel file reads

**Wrong** (sequential, slow):
```
Message 1: Read file A
Message 2: Read file B    ← waited for A unnecessarily
Message 3: Read file C    ← waited for B unnecessarily
Message 4: Read file D    ← waited for C unnecessarily
Total: 4 round-trips
```

**Right** (parallel, fast):
```
Message 1: Read A + Read B + Read C + Read D   ← all in one message
Total: 1 round-trip
```

In Super Z syntax, this means emitting multiple `<Read>` blocks in a single
assistant message.

### Pattern 2: Parallel searches

**Wrong**:
```
Message 1: Grep "TODO" in src/
Message 2: Grep "FIXME" in src/
Message 3: Glob "**/*.py" in src/
Message 4: Glob "**/*.test.py" in src/
```

**Right**:
```
Message 1: Grep "TODO" + Grep "FIXME" + Glob "**/*.py" + Glob "**/*.test.py"
```

### Pattern 3: Parallel subagent dispatch

**Wrong**:
```
Message 1: Task("research topic A", model="haiku")
[user waits ~30s for A to finish]
Message 2: Task("research topic B", model="haiku")
[user waits ~30s for B to finish]
Message 3: Task("research topic C", model="haiku")
[user waits ~30s for C to finish]
Total: ~90s
```

**Right**:
```
Message 1: Task("research A") + Task("research B") + Task("research C")
[all 3 run concurrently]
Total: ~30s
```

### Pattern 4: Read-then-act (sequential by necessity)

Some patterns are inherently sequential. Example:

```
Message 1: Read config.json              ← need to see content
Message 2: Read <path-from-config>       ← path came from config.json
```

This is correct — there IS a data dependency. Don't try to parallelize it.

**How to recognize**: if you literally cannot write the second tool call's
arguments without seeing the first call's output, it's sequential.

### Pattern 5: Plan-then-execute (sequential by necessity)

```
Message 1: TodoWrite(plan)
Message 2: AskUserQuestion(clarifications)   ← depends on plan being visible
Message 3: Outline(structure)                ← depends on clarifications
Message 4: Write section 1 content           ← depends on outline
```

Each step depends on the prior. Don't parallelize.

### Pattern 6: Map-reduce (mixed)

```
Message 1 (map): Task(analyze file 1) + Task(analyze file 2) + Task(analyze file 3)
                  ← all parallel
Message 2 (reduce): synthesize the 3 analyses into a report
                    ← depends on all 3 results
```

The map phase is parallel; the reduce phase is sequential. This is the optimal
structure for batch processing.

### Pattern 7: Conditional dispatch (sequential)

```
Message 1: Task("check if X is true")
Message 2: if X: Task("do A") else: Task("do B")
```

Sequential by necessity — the second call's existence depends on the first
call's output.

## How many calls is too many in one message?

- **2-5 calls**: always batch if independent
- **6-10 calls**: batch if all truly independent; split if any have weak dependencies
- **10+ calls**: split into 2-3 messages of 5-7 each (avoids context bloat and
  makes error recovery easier if one call fails)

## Error handling in parallel batches

If one call in a parallel batch fails, the others still execute. You'll see all
results (successes + failures) in the response. Handle each independently:

```
Message 1: Read A + Read B + Read C + Read D

Response: A=ok, B=error("file not found"), C=ok, D=ok

Message 2: [use A, C, D results] + Read B_alt
```

Don't re-issue the successful calls — only retry the failed one (with a fix).

## Super Z-specific notes

In Super Z, parallel calls are emitted as multiple tool-use blocks in a single
assistant message. The runtime executes them concurrently and returns all
results in the next user message.

```python
# Pseudocode for Super Z parallel emission
assistant_message = {
    "content": "Reading 4 files in parallel...",
    "tool_calls": [
        {"name": "Read", "args": {"filepath": "/path/A"}},
        {"name": "Read", "args": {"filepath": "/path/B"}},
        {"name": "Read", "args": {"filepath": "/path/C"}},
        {"name": "Read", "args": {"filepath": "/path/D"}},
    ]
}
```

## Claude Code-specific notes

Claude Code supports parallel tool calls natively. Use `@` mentions to dispatch
parallel subagents:

```
@haiku read /path/A and summarize
@haiku read /path/B and summarize
@haiku read /path/C and summarize
```

All three run in parallel.

## Anti-patterns

### ❌ "I'll batch after I see what's needed"
No — predict what's needed UP FRONT based on the task, and batch the first round
of calls. Don't wait for the first result to decide what to read next.

### ❌ "One tool call per message to be safe"
There's nothing "safe" about sequential calls. They're just slow. Parallel calls
return the same data.

### ❌ "I'll batch only when there are 5+ calls"
Even 2 independent calls should be batched. The latency saving is real.

### ❌ "Parallel calls are confusing to debug"
Use clear descriptions in each tool call's `description` field. Failed calls
return their own error — debug per-call, not per-batch.

## Worked example: research task

User: "Compare the climate policies of US, EU, and China"

### Wrong (sequential, ~3 minutes)
```
Message 1: web_search("US climate policy 2025")
Message 2: web_search("EU climate policy 2025")    ← waited for #1
Message 3: web_search("China climate policy 2025") ← waited for #2
Message 4: web_reader(url1)
Message 5: web_reader(url2)
Message 6: web_reader(url3)
Message 7: synthesize
```

### Right (parallel, ~1 minute)
```
Message 1: web_search("US climate policy 2025")
         + web_search("EU climate policy 2025")
         + web_search("China climate policy 2025")

Message 2: web_reader(url1) + web_reader(url2) + web_reader(url3)

Message 3: synthesize the 3 results
```

3x speedup with no quality loss.
