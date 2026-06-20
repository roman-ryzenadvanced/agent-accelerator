# Reuse Scan Protocol

Before generating ANY new asset, scan `/home/z/my-project/download/` (and
related project directories) for prior outputs that could be reused or extended.

**Why this matters**: agents regenerate assets that already exist — logos,
charts, code modules, research summaries — wasting tokens and creating
inconsistency. A 2-second scan saves minutes of redundant generation.

## When to scan

Scan BEFORE generating any of:

- Images (logos, icons, illustrations, diagrams)
- Charts (PNG / SVG / Mermaid)
- Code modules (utility functions, components)
- Research summaries (if the topic was researched before)
- Data files (CSV / JSON outputs)
- Templates (PRD, design doc, README)

Do NOT scan for:
- Conversational answers (T0)
- Trivial fixes (typo, single number)
- Live data that changes between calls (stock prices, news)

## How to scan

### Option A: use the helper script (recommended)

```bash
python3 /home/z/my-project/skills/agent-accelerator/scripts/reuse_scan.py \
  --query "logo branding" \
  --dir /home/z/my-project/download \
  --limit 10
```

Output (JSON):
```json
{
  "matches": [
    {
      "path": "/home/z/my-project/download/branding/logo.png",
      "type": "image",
      "size_kb": 24.3,
      "modified": "2025-11-15T10:30:00Z",
      "score": 0.85,
      "reason": "filename contains 'logo'"
    }
  ],
  "scanned": 47,
  "elapsed_ms": 12
}
```

### Option B: manual Glob + Grep

If the script is unavailable, run these in **one batched message**:

```
Glob(pattern="**/*logo*", path="/home/z/my-project/download")
Glob(pattern="**/*brand*", path="/home/z/my-project/download")
Grep(pattern="logo", path="/home/z/my-project/download", output_mode="files_with_matches")
```

### Option C: library API from Python

```python
from reuse_scan import scan_for_reuse

results = scan_for_reuse(
    query="sales forecast chart",
    search_dir="/home/z/my-project/download",
    limit=5,
)
for r in results:
    print(r['path'], r['score'], r['reason'])
```

## Scoring heuristic

The script scores each candidate on a 0-1 scale:

| Signal | Weight |
| --- | --- |
| Filename contains query term | 0.40 |
| File type matches expected type (image/chart/code) | 0.20 |
| Modified recently (within 7 days) | 0.15 |
| Path contains query term | 0.15 |
| File size in expected range (not 0 bytes, not absurdly large) | 0.10 |

Score ≥ 0.60 → strong match, reuse unless user says otherwise.
Score 0.30-0.60 → weak match, mention to user, ask whether to reuse.
Score < 0.30 → no match, generate new asset.

## What to do with matches

### Strong match (score ≥ 0.60)

EMBED the existing asset. Do not regenerate.

Example:
```python
# User asks: "Create a report with our company logo"
# Scan finds: download/branding/logo.png (score: 0.85)

# CORRECT: embed the existing logo
doc.add_picture("/home/z/my-project/download/branding/logo.png", width=Inches(2))

# WRONG: regenerate a new logo
# generate_image("company logo")  # ← DON'T do this
```

### Weak match (score 0.30-0.60)

MENTION the match to the user, ask whether to reuse or regenerate:

> I found `download/charts/sales_q3.png` from a prior session. Should I reuse it,
> or generate a fresh chart with the latest data?

### Partial match (extension candidate)

If the existing asset covers 70%+ of what's needed, EXTEND it rather than restart:

- Chart with right styling but old data → re-render with new data using same style
- Code module with right API but missing one function → add the function, don't rewrite
- Document with right structure but outdated section → update the section, don't redo

## Common reuse targets

| Asset type | Typical path | How to detect |
| --- | --- | --- |
| Logos / branding | `download/branding/` | glob `**/*logo*`, `**/*brand*` |
| Charts | `download/charts/`, `download/*.png` | glob `**/*.png`, `**/*.svg` |
| Code modules | `scripts/`, `src/` | grep for function/class names |
| Research | `download/research/`, `download/*summary*` | grep for topic keywords |
| Data | `download/*.csv`, `download/*.json` | glob `**/*.{csv,json}` |
| Templates | `skills/*/templates/` | glob `**/templates/**` |

## Anti-patterns

### ❌ "Generate fresh to be safe"
If a reusable asset exists, USE IT. "Safe" doesn't mean "new" — it means "consistent."

### ❌ "Scan only when I remember"
Always scan. The cost of scanning is ~12ms. The cost of regenerating a chart you
already have is ~30 seconds + token cost + inconsistency risk.

### ❌ "Trust the first match blindly"
Read the score. A 0.35 match is NOT a reuse candidate — it's a coincidence.

### ❌ "Scan only `download/`"
Also scan `scripts/`, `src/`, `skills/*/templates/`, and any project-specific
asset directories. The script accepts `--dir` for this reason.

## Integration with plan-first

The reuse scan runs BEFORE the plan-first gate. Why? Because scan results may
change the plan:

- If a chart already exists, the plan doesn't need a "generate chart" step
- If research already exists, the plan doesn't need a "research X" step
- If a template exists, the plan references it instead of creating one

**Order of operations**:
1. Triage (T1/T2/T3/T4)
2. **Reuse scan** ← runs here
3. Plan-first gate (TODO + AskUser + Outline)
4. Cost-aware model pick
5. Dispatch (parallel tools + subagents)
