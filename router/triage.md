# Task Triage Decision Tree

Run this on every user message. Goal: classify in **one read**, no exploratory tool calls.

## The 5 triage types

| Type | Code | Deliverable | Primary skill |
| --- | --- | --- | --- |
| **T0** | Conversational | No file output, just an answer | none — answer directly |
| **T1** | Document | `.docx` / `.pdf` / `.xlsx` / `.pptx` | `docx` / `pdf` / `xlsx` / `pptx` |
| **T2** | Chart / Diagram | PNG / SVG / Mermaid / HTML chart | `charts` |
| **T3** | Web app | Interactive Next.js page / site | `fullstack-dev` |
| **T4** | Data / Script | Python script / data transform / analysis output | inline Python |

## Decision flowchart

```
USER MESSAGE
     │
     ▼
┌─────────────────────────────────────┐
│ Q1: Does the user want a FILE as    │
│     the final deliverable?          │
│     (report, deck, spreadsheet,     │
│      chart PNG, script)             │
└─────────────────────────────────────┘
     │ YES                        │ NO
     ▼                           ▼
┌──────────────────┐    ┌─────────────────────┐
│ Q2: Is it a      │    │ Q5: Is it an        │
│     chart /      │    │     interactive     │
│     diagram /    │    │     WEB PAGE the    │
│     visualization│    │     user will visit │
│     as the FINAL │    │     in a browser?   │
│     deliverable? │    └─────────────────────┘
└──────────────────┘      │ YES           │ NO
     │ YES        │ NO    ▼              ▼
     ▼            ▼    ┌────────┐  ┌──────────────┐
   T2 → charts   ┌──────────────┐  │ Q6: Is it a  │
                 │ Q3: Is it a  │  │  data        │
                 │  doc / PDF / │  │  processing  │
                 │  spreadsheet │  │  task        │
                 │  / slides    │  │  (CSV, JSON, │
                 │  file?       │  │  transform)? │
                 └──────────────┘  └──────────────┘
                       │ YES  │ NO    │ YES    │ NO
                       ▼      ▼       ▼        ▼
                      T1    T4       T4       T0
                                                               
                 ┌──────────────────────────┐
                 │ Q4 (T1 subtype):         │
                 │  - Word/.docx → docx     │
                 │  - PDF → pdf             │
                 │  - Excel/.xlsx → xlsx    │
                 │  - PPT/.pptx → pptx      │
                 └──────────────────────────┘
```

## Trigger keywords (memorize these)

### T1 — Document
- "report", "document", "proposal", "PRD", "requirements", "spec", "manuscript",
  "draft", "compose", "white paper", "brief", "memo"
- "Excel", "spreadsheet", "table data", "财务表", "数据表"
- "slides", "presentation", "PPT", "deck", "幻灯片"
- "PDF", "save as PDF"

### T2 — Chart / Diagram
- "chart", "graph", "plot", "diagram", "visualization"
- "bar chart", "line chart", "pie chart", "scatter", "heatmap"
- "flowchart", "mind map", "org chart", "architecture diagram", "ER diagram"
- "Mermaid", "deployment diagram", "knowledge graph"
- "思维导图", "流程图", "架构图"

### T3 — Interactive Web
- "website", "web app", "web page", "dashboard" (when interactive)
- "Next.js", "React", "frontend", "UI", "interactive"
- "build a page users can visit", "online tool"

### T4 — Data / Script
- "analyze this CSV", "process data", "transform", "calculate"
- "Python script", "automate", "scrape", "ETL"
- "clean the data", "merge these files"

### T0 — Conversational
- "what is...", "explain...", "why does...", "how do I..."
- "summarize this conversation", "what did we decide"
- "compare X and Y" (when no file needed)
- "hi", "thanks", "help"

## Edge cases that trip up agents

### "Dashboard" — ALWAYS ambiguous, ALWAYS ask
- "Build me a dashboard" → **ASK**: "Interactive web dashboard, or static report with charts?"
- "Make a data dashboard webpage" → T3 (interactive web)
- "Generate a dashboard chart" → T2 (single visualization)

### "Analysis" — depends on output
- "Analyze this and tell me" → T0 (conversational answer)
- "Analyze this CSV and output a report" → T1 (document)
- "Analyze this CSV and output charts" → T2 (visualization)
- "Analyze this CSV and output a new CSV" → T4 (data transform)

### "Based on this document, generate..."
- "...a summary" → T1 (document deliverable)
- "...a mind map" → T2 (chart deliverable)
- "...a presentation" → T1 (PPT)
- "...a web page" → T3

### Code requests
- "Write a Python function" → T4 (script, no fullstack setup)
- "Build a CLI tool" → T4
- "Build a website with this feature" → T3 (fullstack)
- "Add a feature to my existing Next.js app" → T3

### "Make it pretty" / "Polish this"
- If the source is a document → T1 (re-format)
- If the source is a chart → T2 (re-style)
- If the source is code → T4 (refactor)
- **ASK** if unclear

## The Refuse-To-Guess rule

If after running this tree you are STILL not sure whether the request is T1 / T2 / T3 / T4:

1. **STOP.** Do not start any work.
2. Ask ONE batched clarifying question (using `AskUserQuestion` in Super Z) with 2-4 concrete options.
3. Example: "Should this be (a) a PDF report, (b) an interactive web page, (c) an Excel workbook, (d) a chart PNG?"
4. Only proceed once the user picks.

This single rule prevents more rework than any other. One question now > five revision rounds later.
