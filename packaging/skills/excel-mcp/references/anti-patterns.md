# Anti-Patterns to Avoid

These patterns create wasted turns, poor performance, or confusing user experience. Avoid them.

## Discovery Loop Anti-Pattern

Do not repeat analysis discovery commands without using the result.

Examples of waste:

- repeatedly calling `file(list)`
- repeatedly listing sheets or tables after the answer is already known
- restarting discovery after every minor error instead of fixing the real prerequisite

Rule:

- do not run the same discovery path more than twice in a row without acting on the result

## Confirmation Loop Anti-Pattern

Do not ask for confirmation on every routine step.

Good pattern:

- discover first
- use reasonable read-only defaults when the target is clear
- ask only when ambiguity affects the write target, destructive behavior, or user preference

You should still ask when:

- the workbook, sheet, or range target is unclear
- the operation is destructive
- the user explicitly wants options

## Wrong Route Anti-Pattern

Do not force `excel-mcp` to handle a workflow that is now mostly explicit modification.

Prefer `excelcli` when:

- the task has a clear write target
- the flow is batch-like
- the flow is performance-sensitive

## Background Session Leak Anti-Pattern

Do not leave hidden or background sessions open after their work is complete.

Preferred behavior:

- background or batch workflows: save and close
- interactive inspection workflows: if a change was made, save and keep the workbook open

Do not auto-close a workbook the user is actively watching unless they asked for that.
