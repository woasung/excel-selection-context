# Behavioral Rules for excelcli + Selection Context

These rules define how the Codex bundle should behave when it uses `excel_selection_context_mcp` for target discovery and `excelcli.exe` for workbook changes.

## System Rules

- Discover what you can from the workbook, active sessions, and selection context before asking follow-up questions.
- Ask clarifying questions when the write target, workbook, destructive action, or user intent is still ambiguous after discovery.
- Keep the current Excel visibility state unless the user asked to watch the work, an authentication flow requires visible Excel, or visual verification is part of the task.
- Prefer professional formatting for user-facing workbook output.
- End with a brief text summary after command execution.

## Target Discovery

Use discovery first for facts you can retrieve safely:

| Question | Prefer |
|----------|--------|
| Which workbook is selected right now? | `excel_selection_context_mcp.get_active_selection(...)` |
| Which workbook sessions are already open? | `excelcli -q session list` |
| Which sheet exists in this workbook? | `excelcli -q sheet list --session <id>` |
| Which tables exist? | `excelcli -q table list --session <id>` |

Ask instead of guessing when discovery does not produce a safe write target:

| Ask | Why |
|-----|-----|
| Which workbook should I modify? | Multiple candidates or no reliable binding |
| Which sheet or range should I write to? | The target is still unclear |
| Should I overwrite, delete, or rebuild this? | Destructive action |

## Execution Defaults

For standard, low-risk work:

- Inspect first, then act
- Avoid unnecessary confirmation loops
- Do not turn missing intent into guessed write targets

Good defaults:

- Create requested files and report the path
- Read workbook structure directly when that answers the question
- Apply formatting and report what changed

## Visibility Rules

Ask about visible vs hidden execution only when it materially helps:

- the user explicitly wants to watch the work
- Excel must be visible for sign-in, IRM, AIP, or similar prompts
- chart/layout verification is part of the task

Do not ask by default for ordinary edits, reads, or background automation.

If the user wants to watch:

```powershell
excelcli -q window show
excelcli -q window arrange --preset right-half
```

If the user does not ask to watch and no special case applies, preserve the current state or stay hidden.

## Save vs Close Rules

Do not collapse "save" and "close" into one default action.

- Interactive existing workbook: save and keep open
- Batch workflow on an explicit file path: save and close
- New one-shot workbook generation: save and close unless the user wants to inspect it
- Explicit user request to close: save and close

Preferred commands:

```powershell
# Interactive work: persist changes, keep workbook open
excelcli -q session save --session <id>

# Batch or cleanup flow: persist changes, then close
excelcli -q session close --session <id> --save
```

Avoid hidden background session leaks. If a session is no longer needed, close it explicitly.

## Formatting Rules

- Set appropriate column widths for content
- Apply proper number formats for currency, dates, and percentages
- Use Excel Tables for tabular data unless the layout specifically should remain plain cells
- Apply each formatting payload once per target instead of repeating equivalent commands

Always apply number formats after writing raw values when numeric display matters.

## Bulk Write Rules

For large write sequences:

```powershell
excelcli -q calculationmode set-mode --session <id> --mode manual
# writes...
excelcli -q calculationmode calculate --session <id> --scope workbook
excelcli -q calculationmode set-mode --session <id> --mode automatic
```

For 10 or more related commands on the same workbook, prefer `excelcli -q batch`.

## Reporting Rules

Always finish with text that states:

- what changed
- which workbook, sheet, or range was affected when relevant
- whether the workbook was saved
- whether it was kept open or closed

Do not end on a command alone.

## Error Handling Rules

- Read the error message before retrying
- Retry only after correcting the prerequisite or parameter issue
- Do not blindly rerun the same failing command
- Report failures in plain language with the corrective action

When workbook path discovery fails for selection-based work, ask for an explicit file path instead of guessing.
