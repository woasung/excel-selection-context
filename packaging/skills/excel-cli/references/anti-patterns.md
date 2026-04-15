# Anti-Patterns to Avoid

These patterns create data loss, wasted turns, poor performance, or confusing user experience. Avoid them.

## Redundant Formatting Anti-Pattern

Do not apply the same formatting payload to the same target multiple times when one command would do.

Prefer:

- one formatting payload per target
- one shared multi-range formatting call when the payload is identical

Avoid:

- repeating the same format command later in the workflow without an intentional change
- splitting one visual change into many tiny commands

## Wrong Style System Anti-Pattern

Do not use plain cell formatting to fight an object that has its own style system.

Examples:

- Tables should use table styles
- Charts should use chart configuration and chart styles
- PivotTables should not rely on ad-hoc cell formatting that disappears on refresh

Use the styling mechanism that belongs to the object type.

## Delete-and-Rebuild Anti-Pattern

Do not delete and recreate large workbook structures just to make a small change.

Prefer:

- direct cell updates
- targeted table, worksheet, or chart changes

Avoid rebuilds unless:

- the structure is fundamentally changing
- the user explicitly requested replacement

## Discovery Loop Anti-Pattern

Do not repeat discovery commands without acting on the results.

Examples of waste:

- repeatedly calling `session list`
- repeatedly listing sheets or tables after you already have the answer
- reopening discovery after every minor error instead of fixing the actual prerequisite

Rule:

- max 2 retries for a session or file operation
- do not run discovery commands more than twice in a row without taking an action

If a session expired, reopen once, capture the new session ID, and continue immediately.

## Confirmation Loop Anti-Pattern

Do not ask for confirmation on every routine step.

Bad pattern:

- ask to create the file
- ask where to place the file
- ask whether to add headers
- ask whether to format columns

Good pattern:

- execute reasonable defaults when the target is already clear
- report what you created or changed
- ask only when ambiguity affects the write target, destructive behavior, or user preference

You should still ask when:

- the workbook, sheet, or range target is unclear
- the operation is destructive
- the user explicitly wants options

## Wrong Cell Update Anti-Pattern

Do not read a huge range, modify one cell in memory, then write the whole block back.

Prefer:

- writing only the changed cell or range

This avoids:

- unnecessary transfer size
- accidental formula loss
- formatting loss
- broader corruption risk

## Background Session Leak Anti-Pattern

Do not leave hidden or background sessions open after their work is complete.

Bad pattern:

- open file A
- open file B
- open file C
- save none or leave them all open

Preferred behavior:

- background or batch workflows: `session close --save`
- interactive user-inspection workflows: `session save`, then keep the workbook open

Do not auto-close a workbook the user is actively watching unless they asked for that.

## Ignoring Error Context Anti-Pattern

Do not rerun a failing command without reading the error.

Instead:

1. read the error
2. fix the prerequisite or parameter
3. retry once with the corrected command

Examples:

- add table to Data Model before creating DAX measures
- evaluate Power Query code before persisting it
- reopen a session if the session ID expired

## Number Format Locale Anti-Pattern

Do not use locale-specific format codes in commands.

Use US-style format codes such as:

- `#,##0.00`
- `0.00%`
- `mm/dd/yyyy`

Excel will translate the display to the user's locale.

## Load Destination Mismatch Anti-Pattern

Do not load Power Query output to the wrong destination for the workflow.

Examples:

- DAX and PivotTable workflow -> load to `data-model` or `both`
- plain cell inspection workflow -> load to `worksheet`

Match destination to intended downstream use.

## Skipping Power Query Evaluate Anti-Pattern

Do not persist untested M code when a test-first flow is available.

Preferred flow:

1. evaluate M code first
2. fix syntax or source issues
3. create or update the query
4. refresh or load it

This keeps broken queries out of the workbook and gives better diagnostics earlier.
