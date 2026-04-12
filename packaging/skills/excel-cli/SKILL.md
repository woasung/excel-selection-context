---
name: excel-cli
description: >
  CLI-first Excel automation for Codex on Windows. Use when editing, analyzing, or generating
  Excel workbooks through excelcli.exe. This bundle assumes current-selection context comes from
  excel_selection_context_mcp and actual workbook changes are executed through excelcli commands.
  Triggers: excelcli, Excel CLI, batch automation, spreadsheet automation, workbook editing, xlsx.
---

# Excel Automation with excelcli

## Bundle Rules

- Use `excel_selection_context_mcp` first when the user says "current selection", "current sheet", or "the workbook I have open right now".
- If the request already includes an explicit file path, sheet, or range, go straight to `excelcli`.
- Never modify an unsaved workbook selected from Excel. If `workbook_saved` is false or `workbook_path` is missing, treat the request as read-only.
- For multi-step edits, always use a session lifecycle: `session open/create` -> work -> `session close --save`.
- For 10 or more CLI commands on the same workbook, prefer `excelcli -q batch`.

## Standard Workflow

1. Discover the target.
   - Selection-based request: call `excel_selection_context_mcp.get_active_selection(...)`
   - Explicit request: use the provided path/range directly
2. Open a session.
   - Existing workbook: `excelcli -q session open <file>`
   - New workbook: `excelcli -q session create <file>`
3. Execute explicit worksheet/range/table/chart commands.
4. Save and close.
   - `excelcli -q session close --session <id> --save`

## Bulk Write Rule

When writing many values or formulas:

1. `excelcli -q calculationmode set-mode --session <id> --mode manual`
2. Perform writes
3. `excelcli -q calculationmode calculate --session <id> --scope workbook`
4. `excelcli -q calculationmode set-mode --session <id> --mode automatic`

## Selection-Aware Examples

### Current selection -> explicit write

1. Read selection via `excel_selection_context_mcp`
2. Extract:
   - `workbook_path`
   - `sheet_name`
   - `range_a1`
3. Use those values in `excelcli`

### Explicit path request

```powershell
excelcli -q session open C:\Data\report.xlsx
excelcli -q range set-values --session <id> --sheet-name Summary --range-address A1:B2 --values '[["Name","Amount"],["Sales",120]]'
excelcli -q session close --session <id> --save
```

### Batch for 10+ commands

```powershell
excelcli -q batch --input commands.json
```

## Guardrails

- Do not guess session IDs. Capture them from command output.
- Do not guess workbook paths when selection lookup fails. Ask for an explicit path.
- Do not treat CLI as a replacement for selection context. Selection comes from the selection MCP, not from `excelcli`.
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
