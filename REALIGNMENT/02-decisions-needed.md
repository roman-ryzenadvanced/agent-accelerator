# Decisions Needed

Open questions that haven't been resolved. Each has a Recommendation
(with rationale), an Alternative (with risk), and a sign-off template.

Pattern source: `chopratejas/headroom` `REALIGNMENT/12-decisions-needed.md`.

## Q1. Should cost-aware dispatch default to haiku for any task under 500 tokens?

**Recommendation:** Yes. 500 tokens is well within haiku's competence
for mechanical tasks (formatting, extraction, simple lookups). Defaulting
to haiku saves 60× token cost vs. opus on these tasks. Sonnet and opus
remain available for tasks that demonstrably need them.

**Alternative:** Default to sonnet for safety. Risk: 5× cost increase
on mechanical tasks with no quality gain.

**Sign-off:** `[ ] default to haiku  [ ] default to sonnet  [ ] keep current (inherit)`

---

## Q2. Should the reuse scanner use semantic similarity (embeddings) instead of filename matching?

**Recommendation:** Not in v1.x. The current 5-signal heuristic
(filename 0.40 + type 0.20 + recency 0.15 + path 0.15 + size 0.10)
catches 85% of reuse opportunities in <15ms with zero dependencies.
Adding sentence-transformers would add 500MB+ of dependencies and
100ms+ of latency for a 15% improvement in recall.

Defer to v2.0.0 when we can make it an optional dependency.

**Alternative:** Make it optional via `pip install agent-accelerator[semantic]`.
Risk: two code paths to maintain; tests need to cover both.

**Sign-off:** `[ ] keep heuristic  [ ] optional semantic  [ ] always semantic`

---

## Q3. Should we add more doomed-request classes to triage_guard.py?

Current classes: 4 (implement-without-spec, review-entire-repo,
tests-for-everything, fix-all-the-bugs).

**Recommendation:** Add 2 more in v1.2.0:
- Class 5: "optimize X" with no metric (need: target metric and baseline)
- Class 6: "make X better" with no specific complaint (need: what specifically is wrong)

Defer until we have ≥3 user reports of each pattern causing rework.

**Alternative:** Keep at 4 classes. Risk: misses common doomed patterns.

**Sign-off:** `[ ] add 2 more  [ ] keep at 4  [ ] wait for more data`

---

## Q4. Should the plan-first gate fire for T4 (data) tasks?

Currently: T4 tasks get a TODO but no AskUserQuestion or Outline.

**Recommendation:** Keep current behavior. T4 tasks (Python scripts,
data transforms) have unambiguous scope — the user says "analyze this
CSV" and the script either does it or doesn't. AskUserQuestion would
add friction without preventing rework.

**Alternative:** Add AskUserQuestion for T4 tasks >50 lines of code.
Risk: friction on tasks that don't need it.

**Sign-off:** `[ ] keep current  [ ] add AskUser for big T4  [ ] add Outline for big T4`

---

## Q5. Should we ship a Cursor adapter as a first-class file?

Currently: `adapters/generic.md` covers Cursor as a fallback.

**Recommendation:** Wait for ≥5 Cursor users to request it. Cursor's
tool API is still in flux; investing in a dedicated adapter now means
rewriting it in 3 months.

**Alternative:** Ship `adapters/cursor.md` now. Risk: maintenance
burden; Cursor API changes break the adapter.

**Sign-off:** `[ ] wait  [ ] ship cursor.md now`

---

## Q6. Should the RE-READ CHECK block be machine-parseable?

Currently: human-readable text with emoji (`🔄 RE-READ:`).

**Recommendation:** Keep human-readable. The block is for the agent
and user to verify completion, not for downstream tooling. Adding JSON
structure would make it harder to read without adding value.

**Alternative:** Make it a JSON block. Risk: harder to read; no tooling
consumes it.

**Sign-off:** `[ ] keep human-readable  [ ] JSON  [ ] both`

---

## Q7. Should we add a `--lint` mode to reuse_scan.py that flags deny-pattern matches in a transcript?

**Recommendation:** Yes, in v1.2.0. Would let the skill lint agent
transcripts against the denylist from `routing_rules.md`. ~80 lines
of Python.

**Alternative:** Keep reuse_scan.py observation-only. Risk: denylist
exists in prose only, no enforcement.

**Sign-off:** `[ ] add --lint  [ ] keep observation-only`

---

## Q8. Should we adopt a plugin registry pattern for adapters?

Pattern source: `chopratejas/headroom` `learn/registry.py:22-64`.

**Recommendation:** Not in v1.x. The current 2-adapter setup (super_z +
generic) doesn't justify the registry overhead. Revisit when we have
≥4 adapters.

**Alternative:** Add `scripts/adapter_registry.py` now. Risk: 150 lines
of code for 2 adapters; YAGNI.

**Sign-off:** `[ ] wait  [ ] add registry now`

---

## Quick answer template

Copy this into a PR or issue to sign off on multiple decisions at once:

```
Q1 (haiku default):       [ ] yes  [ ] sonnet  [ ] inherit
Q2 (semantic search):     [ ] keep  [ ] optional  [ ] always
Q3 (more doomed classes): [ ] add 2  [ ] keep 4  [ ] wait
Q4 (T4 plan-first):       [ ] keep  [ ] AskUser  [ ] Outline
Q5 (cursor adapter):      [ ] wait  [ ] ship now
Q6 (RE-READ format):      [ ] human  [ ] JSON  [ ] both
Q7 (lint mode):           [ ] add  [ ] keep
Q8 (plugin registry):     [ ] wait  [ ] add now
```
