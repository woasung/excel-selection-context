# Interactive Excel Visibility Patterns

This bundle supports visible Excel workflows, but visible mode is optional. Use it when the user wants to watch the work, when authentication prompts require visible Excel, or when visual verification matters.

## When to Offer Visible Excel

Offer visible Excel only when at least one of these is true:

- the user explicitly says "show me", "let me watch", or similar
- the task involves chart placement, dashboard layout, or other visual verification
- IRM, AIP, or another prompt may require interactive sign-in

Do not ask about visible vs hidden execution for every multi-step task by default.

## Interactive Side-by-Side Workflow

Use this when the user wants to watch the workbook change live.

```powershell
excelcli -q session open report.xlsx --show
excelcli -q window arrange --preset right-half
excelcli -q window set-status-bar --text "Creating headers..."
# ... write data and build workbook objects ...
excelcli -q window clear-status-bar
excelcli -q session save --session <id>
```

Default ending for this workflow:

- save changes
- keep the workbook open unless the user asked to close it

## Presentation Workflow

Use this when the workbook already exists and the task is to walk through findings.

```powershell
excelcli -q session open analysis.xlsx --show
excelcli -q window set-state --window-state maximized
excelcli -q window set-status-bar --text "Reviewing workbook..."
# ... activate sheets, inspect objects, optionally capture screenshots ...
excelcli -q window clear-status-bar
excelcli -q session save --session <id>
```

Default ending:

- keep the workbook open for inspection

## Debug Workflow

Use this when the user wants step-by-step inspection of a failing workbook, query, or chart/layout issue.

```powershell
excelcli -q session open broken.xlsx --show
excelcli -q window arrange --preset right-half
excelcli -q window set-status-bar --text "Inspecting Power Query..."
# ... inspect, refresh, verify, summarize ...
excelcli -q window clear-status-bar
```

Default ending:

- keep the workbook open unless cleanup was explicitly requested

## Status Bar Rules

Use status bar text only when Excel is visible.

Good examples:

- `Writing 500 rows to Summary...`
- `Refreshing Power Query 'Sales'...`
- `Building chart on Analysis sheet...`

Always clear the status bar when the visible workflow ends.

## Close Behavior

Do not default to "save and close" at the end of a visible workflow.

Default close policy:

- visible interactive work: save and keep open
- background batch work: save and close
- explicit user request to close: save and close
