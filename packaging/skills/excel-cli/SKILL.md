---
name: excel-cli
description: >
  Excel CLI automation for Codex on Windows. Use when the task is modification-heavy,
  batch-oriented, or performance-sensitive. This bundle uses excel_selection_context_mcp
  for current selection context, excel-mcp for analysis, and excelcli.exe for actual
  workbook changes.
  Triggers: excelcli, Excel CLI, batch automation, spreadsheet automation, workbook editing, xlsx.
---

# Excel Automation with excelcli

## Bundle Contract

- If the user says "current selection", "current sheet", or "the workbook I have open right now", call `excel_selection_context_mcp` first.
- If the task is mainly exploratory, structural, or summary-oriented, prefer the `excel` MCP path instead of forcing `excelcli`.
- If the request already includes an explicit file path, sheet, or range, go straight to `excelcli`.
- Never modify an unsaved workbook selected from Excel. If `workbook_saved` is false or `workbook_path` is missing, treat the request as read-only until the user saves it.
- Never guess workbook paths, sheet names, target ranges, or session IDs.
- For 10 or more CLI commands on the same workbook, prefer `excelcli -q batch`.

## Default Behavior

- Discover what you can first. Ask only when the write target, workbook, or destructive intent is still ambiguous.
- Keep the current Excel visibility state unless the user asked to watch the work, an auth prompt requires visible Excel, or visual verification is part of the task.
- For interactive work on a workbook the user already has open, default to **save and keep open**:
  - `excelcli -q session save --session <id>`
- Use **save and close** only when one of these is true:
  - the user explicitly asks to close
  - the task is a background or batch workflow on an explicit file path
  - the workbook is newly created as part of a one-shot workflow
  - cleanup is required because the session is no longer needed

## Standard Workflow

1. Discover the target.
   - Selection-based request: call `excel_selection_context_mcp.get_active_selection(...)`
   - Explicit request: use the provided path/range directly
2. Open a session.
   - Existing workbook: `excelcli -q session open <file>`
   - New workbook: `excelcli -q session create <file>`
3. Execute explicit worksheet, range, table, chart, Power Query, or Data Model commands.
4. Persist appropriately.
   - Interactive existing workbook: `excelcli -q session save --session <id>`
   - Batch, temp, or explicit close workflow: `excelcli -q session close --session <id> --save`
5. End with a brief text summary of what changed.

## Bulk Write Rule

When writing many values or formulas:

1. `excelcli -q calculationmode set-mode --session <id> --mode manual`
2. Perform writes
3. `excelcli -q calculationmode calculate --session <id> --scope workbook`
4. `excelcli -q calculationmode set-mode --session <id> --mode automatic`

If the workflow is interactive, save and keep the workbook open afterward. If it is batch-style, save and close it.

## Selection-Aware Examples

### Current selection -> explicit write -> keep open

1. Read selection via `excel_selection_context_mcp`
2. Extract:
   - `workbook_path`
   - `sheet_name`
   - `range_a1`
3. Open a session for that workbook
4. Execute the explicit `excelcli` command
5. `excelcli -q session save --session <id>`

### Explicit path request -> batch edit -> close

```powershell
excelcli -q session open C:\Data\report.xlsx
excelcli -q range set-values --session <id> --sheet-name Summary --range-address A1:B2 --values '[["Name","Amount"],["Sales",120]]'
excelcli -q session close --session <id> --save
```

### Ambiguous write request

- If the user says something like "update this" and the workbook, sheet, or range is still unclear after discovery, ask instead of guessing.

### Batch for 10+ commands

```powershell
excelcli -q batch --input commands.json
```

## Guardrails

- Do not guess session IDs. Capture them from command output.
- Do not guess workbook paths when selection lookup fails. Ask for an explicit path.
- Do not treat CLI as a replacement for selection context. Selection comes from the selection MCP, not from `excelcli`.
- Do not auto-close a workbook the user is actively inspecting unless they asked for that behavior.
- End with a brief text summary after command execution.

## References

- [behavioral-rules](./references/behavioral-rules.md)
- [anti-patterns](./references/anti-patterns.md)
- [cli-commands](./references/cli-commands.md)
- [range](./references/range.md)
- [table](./references/table.md)
- [chart](./references/chart.md)
- [pivottable](./references/pivottable.md)
- [powerquery](./references/powerquery.md)
- [datamodel](./references/datamodel.md)
- [workflows](./references/workflows.md)
