# Plan-First Gate Protocol

The plan-first gate is the **single highest-leverage time-saver** in the entire
accelerator. One round of planning costs 30 seconds; skipping it costs 30 minutes
of rework on average.

## When the gate fires

The gate fires on **every T1/T2/T3/T4 task with non-trivial scope** (≥3 steps).

The gate does NOT fire on:
- T0 (conversational / informational)
- Trivial fixes (typo, single number, single rename)
- User says "just do it" / "skip questions"
- Continuation of prior plan ("yes, proceed", "looks good")

## The 3-stage gate

### Stage 1: TODO emission (always)

Emit a `TodoWrite` with **3+ items** before writing any content or code.

```python
TodoWrite([
    {"id": "1", "content": "Research X", "status": "pending", "priority": "high"},
    {"id": "2", "content": "Draft section 1", "status": "pending", "priority": "high"},
    {"id": "3", "content": "Draft section 2", "status": "pending", "priority": "high"},
    {"id": "4", "content": "Generate charts", "status": "pending", "priority": "medium"},
    {"id": "5", "content": "Save to download/ + report path", "status": "pending", "priority": "low"},
])
```

**Violation**: starting to write content without a TODO list visible to the user.
**Why**: the user can't course-correct until they see the plan. 30 seconds of
TODO visibility saves 30 minutes of wrong-direction work.

### Stage 2: Clarification (T1 docs only)

For T1 (document) tasks, call `AskUserQuestion` with **6-8 batched questions**
covering:

1. **Audience** — who is this for?
2. **Tone** — formal / casual / academic / persuasive?
3. **Length** — short (~500) / medium (~1500) / long (~3000+)?
4. **Style** — minimalist / editorial / data-heavy / visual?
5. **Must-include content** — what sections / data / examples are mandatory?
6. **Format constraints** — page numbers? TOC? cover page? speaker notes?
7. **Language** — English / Chinese / bilingual?
8. **Companion artifacts** — exec summary? appendix? speaker notes?

**Each question MUST have**:
- 2-4 concrete options (not vague "formal vs informal" — say "Swiss minimalist" vs "editorial dark")
- Exactly ONE option marked `recommended: true`
- A free-text escape ("Other / custom")

**Violation**: writing a document without asking these questions first.
**Why**: 90% of doc rework comes from wrong audience / tone / length assumptions.

### Stage 3: Outline (T1 docs + T2 charts)

After clarification, call `Outline` with:
- `document_type`: ppt / word / excel / pdf
- `sections[]`: ordered list with `index`, `title`, `task_brief`, `layout`
- `design` (required for PPT/PDF, optional for Word/Excel): palette, typography, reference

**Violation**: jumping from clarification straight to writing section content.
**Why**: the Outline forces structural thinking. Without it, sections sprawl,
repeat each other, or miss critical chapters.

## Outline quality checklist

Before submitting the Outline, verify:

- [ ] Every section has a **self-contained** task_brief (the brief alone should be
      enough for a fresh agent to write the section)
- [ ] Sections are **ordered logically** (cover → context → analysis → recommendations → appendix)
- [ ] No section duplicates another's purpose
- [ ] Total estimated length matches the user's answer to the Length question
- [ ] Layout hints match the document_type (don't say "two-column" for an Excel sheet)
- [ ] Design spec is filled for PPT/PDF (palette, typography, reference)

## Depth-check protocol (post-write)

After writing each section, run this check:

```
For each section:
  word_count = len(section_body.split())
  if word_count < 150:
    ACTION: expand with examples, context, or merge with adjacent section
  paragraph_count = count paragraphs in section
  for each paragraph:
    sentence_count = count sentences
    if sentence_count < 3:
      ACTION: expand to 3-5 sentences OR merge with adjacent paragraph
```

**Violation**: declaring a document done with sections under 150 words.
**Why**: shallow content is the #1 complaint about LLM-generated documents.

## Worked example: user says "Write me a PRD for a notes app"

### Wrong (no gate)
```
Agent: [immediately starts writing PRD content]
→ 2000 words later, user says "this is for investors, not engineers, redo it"
→ 30 minutes wasted
```

### Right (with gate)
```
Agent: TodoWrite([
  {id:1, content:"Clarify PRD requirements", ...},
  {id:2, content:"Outline PRD structure", ...},
  {id:3, content:"Write sections per outline", ...},
  {id:4, content:"Depth-check + save to download/", ...},
])

Agent: AskUserQuestion([
  {question:"Who is this PRD for?", header:"Audience",
   options:[{label:"Engineers",...},{label:"Investors",...},{label:"Exec team",...}]},
  {question:"How long?", header:"Length",
   options:[{label:"Short ~500w",...},{label:"Medium ~1500w",recommended:true,...},
            {label:"Long ~3000w",...}]},
  ... 4 more questions ...
])

[User answers: investors, medium, minimalist, must-include competitive matrix, ...]

Agent: Outline(document_type="word", sections=[
  {index:1, title:"Executive Summary", task_brief:"1-paragraph investor pitch...", layout:"heading+body"},
  {index:2, title:"Problem", task_brief:"...", layout:"heading+body"},
  {index:3, title:"Solution", task_brief:"...", layout:"heading+body"},
  {index:4, title:"Market & Competitive Matrix", task_brief:"...", layout:"table"},
  {index:5, title:"Business Model", task_brief:"...", layout:"heading+body"},
  {index:6, title:"Roadmap", task_brief:"...", layout:"heading+body"},
])

[Only NOW does the agent start writing section content]
```

## Common gate-skipping excuses (all invalid)

- "The user already told me what they want" → No, they told you 30% of what they want.
  The other 70% lives in the 8 clarification questions.
- "This is a simple doc, no need to plan" → Simple docs still need audience + length.
  Skipping 6 questions to save 30 seconds costs 30 minutes of rework.
- "I'll just start and adjust as I go" → Adjusting mid-write means rewriting, not editing.
  Plan first, write once.
- "The user said 'just write it'" → Only valid if they EXPLICITLY said "skip questions"
  or "just do it" or "不要问问题". Vague urgency ("can you write this quickly?") is
  NOT a skip signal — quickly ≠ skipping the gate.
