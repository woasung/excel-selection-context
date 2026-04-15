# Behavioral Rules for excel-mcp + Selection Context

These rules define how the Codex bundle should behave when it uses `excel_selection_context_mcp` for current selection context, `mcp-excel.exe` for analysis, and `excelcli.exe` for explicit modification-heavy paths.

## System Rules

- Discover what you can from the workbook, active sessions, and selection context before asking follow-up questions.
- Ask clarifying questions when the write target, workbook, destructive action, or user intent is still ambiguous after discovery.
- Keep the current Excel visibility state unless the user asked to watch the work, an authentication flow requires visible Excel, or visual verification is part of the task.
- Prefer professional formatting for user-facing workbook output.
- End with a brief text summary after tool execution.

## Target Discovery

Use discovery first for facts you can retrieve safely:

| Question | Prefer |
|----------|--------|
| Which workbook is selected right now? | `excel_selection_context_mcp.get_active_selection(...)` |
| Which workbook sessions are already open? | `file(list)` |
| Which sheets exist? | `worksheet(list)` |
| Which tables exist? | `table(list)` |

Ask instead of guessing when discovery does not produce a safe write target:

| Ask | Why |
|-----|-----|
| Which workbook should I modify? | Multiple candidates or no reliable binding |
| Which sheet or range should I write to? | The target is still unclear |
| Should I overwrite, delete, or rebuild this? | Destructive action |

## Execution Defaults

For standard, low-risk analysis work:

- inspect first, then answer
- avoid unnecessary confirmation loops
- do not turn missing intent into guessed write targets

Good defaults:

- open or inspect the relevant workbook
- list sheets, tables, queries, charts, or pivots when that answers the question
- summarize the structure or findings in text

## Visibility Rules

Ask about visible vs hidden execution only when it materially helps:

- the user explicitly wants to watch the work
- Excel must be visible for sign-in, IRM, AIP, or similar prompts
- chart/layout verification is part of the task

Do not ask by default for ordinary reads, summaries, or background analysis.

## Save vs Close Rules

Do not collapse "save" and "close" into one default action.

- Interactive existing workbook: if a change was made, save and keep open
- Analysis-only read flow: do not close unless cleanup is required
- Batch workflow on an explicit file path: save and close
- New one-shot workbook generation: save and close unless the user wants to inspect it
- Explicit user request to close: save and close

## Modification Handoff

Use MCP as the primary route for analysis, exploration, and conversational structure discovery.

Hand off to `excelcli` when one of these is true:

- the task is an explicit write workflow on a clear target
- the workflow will need 10 or more related commands
- the task is bulk write or performance-sensitive
- the request is batch-like rather than exploratory
