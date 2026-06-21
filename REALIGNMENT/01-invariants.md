# Cross-cutting Invariants

> These NEVER get violated by any PR. If a change requires violating one,
> the change is wrong — find another approach.

Pattern source: `chopratejas/headroom` `REALIGNMENT/INDEX.md:47-60`
(10 cross-cutting invariants), adapted to agent-accelerator's scope.

## The 10 Invariants

### I1 — Always-on means always-on

The skill loads on EVERY user turn, before any other skill. There is no
"disable for this session" toggle other than the user explicitly saying
"skip the router" or "/fast". A PR that adds a config flag to disable
always-on by default is rejected.

**Test gate**: `tests/test_activation_consistency.py::test_always_on_is_true_everywhere`

### I2 — Triage uses a closed enumeration

Triage labels are exactly `T0, T1, T2, T3, T4`. Inventing intermediate
labels like "T2.5" or "T3-ish" is a phantom classification and a
CRITICAL FAILURE. Adding a new triage type requires updating the closed
list in `router/triage.md` AND the canonical set in
`tests/test_routing_convention.py`.

**Test gate**: `tests/test_routing_convention.py::TestClosedEnumeration::test_no_phantom_triage_labels`

### I3 — Reuse-scan is observation-only

`scripts/reuse_scan.py` reads the file tree and produces scores. It
MUST NOT let accumulating stats (e.g. "file X was reused 5 times
before") bias the current routing decision. Same input bytes → same
output scores, every time.

**Test gate**: `tests/test_agent_accelerator.py::TestScanForReuse::test_results_are_deterministic`

### I4 — Worklog is append-only

`/home/z/my-project/worklog.md` is strictly append-only. No agent or
subagent ever edits or deletes prior entries. Compression or
summarization of past entries mid-session destroys the user's audit
trail and is FORBIDDEN.

**Test gate**: (convention — enforced by docstring in worklog protocol,
not by code)

### I5 — Adapter choice is session-sticky

The adapter (Super Z vs. generic) is evaluated ONCE per session and
stays. Re-evaluating every turn would let the LLM oscillate between
dispatch syntaxes and confuse the user. The user can change adapters
by restarting the session with a different runtime.

**Test gate**: (convention — documented in `adapters/generic.md`)

### I6 — Files only under /home/z/my-project/

All files written by the skill or its subagents live under
`/home/z/my-project/`:
- Scripts → `/home/z/my-project/scripts/`
- Deliverables → `/home/z/my-project/download/`
- Worklog → `/home/z/my-project/worklog.md`

Never write to `/tmp`, `~`, or system directories. This is Rule 8 in
`router/routing_rules.md` and is the highest-priority rule.

**Test gate**: (convention — enforced by Rule 8 in routing_rules.md)

### I7 — Subagents cannot invoke Skills

Subagents run in isolated contexts. They cannot see conversation
history, skill instructions, or user preferences. Therefore, subagents
CANNOT invoke Skills — only the main agent can. Work requiring a
loaded skill chain MUST be done inline by the main agent.

**Test gate**: (convention — documented in `patterns/subagent_dispatch.md` RED list)

### I8 — Plan-first gate fires on non-trivial deliverables

For any T1/T2/T3/T4 task with ≥3 steps: TODO + clarification + outline
MUST fire before any content or code is written. Exceptions:
- Trivial fixes (typo, single number)
- User explicitly says "just do it" / "skip questions"
- Continuation of prior plan ("yes, proceed")

A PR that weakens this gate (e.g. "skip plan-first for docs under 500
words") is rejected without explicit user demand.

**Test gate**: (convention — enforced by Rule 3 in routing_rules.md)

### I9 — Cost-aware model pick is explicit

Every `Task` call MUST specify `model=` explicitly. No inheriting the
parent's model by default. This prevents the failure mode where
"dispatch a subagent to extract a JSON field" silently uses opus and
burns 60× the necessary token cost.

**Test gate**: (convention — documented in `router/cost_aware.md`)

### I10 — REFUSE-gate overrides everything

If `scripts/triage_guard.py` returns a REFUSE message, the agent MUST
emit it and stop. No "let me try anyway" — the user must provide the
missing input or explicitly bypass with `AGENT_ACCELERATOR_SKIP_GUARD=1`.

This is the highest-priority rule after path safety (Rule 8). It
overrides plan-first, reuse-scan, and all other gates.

**Test gate**: `tests/test_triage_guard.py::test_refuse_message_format`
and Rule 12 priority in `router/routing_rules.md`.

## Violation examples (rejected approaches)

- "Let's add a `T5` for hybrid doc+web tasks" → violates I2. Use T1 or T3, not a new type.
- "Let's cache reuse-scan results to speed up repeat queries" → violates I3 if the cache affects scoring.
- "Let's summarize worklog entries older than 7 days to save context" → violates I4.
- "Let's re-evaluate the adapter on every turn in case the runtime changed" → violates I5.
- "Let's let subagents invoke Skills by passing the skill instructions in the prompt" → violates I7 (fragile, the subagent won't follow them correctly).
- "Let's skip plan-first for short docs to save time" → violates I8.
- "Let's default subagent model to parent's model for convenience" → violates I9.
- "Let's add a 'try anyway' flag to triage_guard.py that defaults to true" → violates I10.
