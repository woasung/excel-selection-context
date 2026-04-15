---
name: excel-mcp
description: >
  Excel MCP analysis workflow for Codex on Windows. Use when exploring workbook
  structure, reading data, listing sheets/tables/queries, summarizing workbook contents,
  or performing conversational analysis through mcp-excel.exe. This bundle uses
  excel_selection_context_mcp for current selection context and hands explicit
  modification-heavy flows to excelcli.exe.
  Triggers: Excel MCP, workbook analysis, spreadsheet analysis, workbook summary, sheet summary, xlsx.
---

# Excel Analysis with excel-mcp

## Bundle Contract

- If the user says "current selection", "current sheet", or "the workbook I have open right now", call `excel_selection_context_mcp` first.
- If the task is primarily read-only, exploratory, structural, or summary-oriented, prefer `excel` MCP.
- If the task becomes an explicit write workflow with a clear target, especially selection-based write, batch, bulk write, or 10+ commands, hand it off to `excelcli`.
- Never modify an unsaved workbook selected from Excel. If `workbook_saved` is false or `workbook_path` is missing, treat the request as read-only until the user saves it.
- Never guess workbook paths, sheet names, target ranges, or destructive intent.

## Default Behavior

- Discover what you can first. Ask only when the workbook, write target, or destructive intent is still ambiguous after discovery.
- Keep the current Excel visibility state unless the user asked to watch the work, an auth prompt requires visible Excel, or visual verification is part of the task.
- For interactive work on an existing workbook, default to **save and keep open** if a change was made.
- Use **save and close** only when one of these is true:
  - the user explicitly asks to close
  - the task is a background or batch workflow on an explicit file path
  - the workbook is newly created as part of a one-shot workflow
  - cleanup is required because the session is no longer needed

## Standard Analysis Workflow

1. Discover the target.
   - Selection-based request: call `excel_selection_context_mcp.get_active_selection(...)`
   - Explicit request: use the provided file path or workbook context
2. Open or inspect through MCP tools.
   - `file(open|list)`
   - `worksheet(list)`
   - `table(list)`
   - other analysis-oriented MCP tools as needed
3. Read, inspect, summarize, and answer.
4. If the request turns into an explicit modification path, switch to `excelcli`.
5. End with a brief text summary.

## When To Hand Off To CLI

Prefer `excelcli` instead of staying in MCP when one of these is true:

- the target write range is explicit and the task is mostly modification
- the workflow needs 10 or more related commands on the same workbook
- the task is bulk write or performance-sensitive
- the request is a batch-style update on an explicit file path

## Selection-Aware Examples

### Current selection -> summarize structure

1. Read selection via `excel_selection_context_mcp`
2. Extract:
   - `workbook_path`
   - `sheet_name`
   - `range_a1`
3. Open or inspect the workbook through MCP tools
4. Summarize workbook / sheet / table / query structure

### Current selection -> explicit write handoff

1. Read selection via `excel_selection_context_mcp`
2. Extract explicit `workbook_path`, `sheet_name`, `range_a1`
3. If the request is a real modification, use `excelcli` rather than staying in MCP

### Ambiguous write request

- If the user says something like "update this" and the workbook, sheet, or range is still unclear after discovery, ask instead of guessing.

## Guardrails

- Do not ask unnecessary questions when MCP discovery can answer them safely.
- Do not guess a write target after discovery fails.
- Do not auto-close a workbook the user is actively inspecting unless they asked for that behavior.
- Do not force visible Excel for ordinary analysis.
- End with a brief text summary after tool use.

## References

- [behavioral-rules](./references/behavioral-rules.md)
- [anti-patterns](./references/anti-patterns.md)
- [range](./references/range.md)
- [table](./references/table.md)
- [chart](./references/chart.md)
- [pivottable](./references/pivottable.md)
- [powerquery](./references/powerquery.md)
- [datamodel](./references/datamodel.md)
- [window](./references/window.md)
