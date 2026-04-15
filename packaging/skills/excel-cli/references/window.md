# Window Management Reference

## Tools

- **`window`**: Control Excel window visibility, position, state, and status-bar text

## Actions

| Action | Purpose |
|--------|---------|
| `show` | Make Excel visible and bring it forward |
| `hide` | Hide the Excel window |
| `bring-to-front` | Bring Excel to the foreground |
| `get-info` | Read current visibility, position, and state |
| `set-state` | Switch to normal, minimized, or maximized |
| `set-position` | Set explicit position and size |
| `arrange` | Apply a preset layout |
| `set-status-bar` | Show progress text in Excel's status bar |
| `clear-status-bar` | Restore the default status bar |

## When to Use Window Management

Use window commands when:

- the user wants to watch the work
- a prompt or sign-in flow must be visible
- visual verification matters

Do not force visible Excel for ordinary background edits.

## Common Patterns

### Show Current Work

```powershell
excelcli -q window show
excelcli -q window arrange --preset right-half
```

### Keep Background Work Hidden

```powershell
excelcli -q window get-info
# If Excel is already hidden, leave it hidden
```

### Show Result Briefly

```powershell
excelcli -q window show
excelcli -q screenshot capture-sheet --session <id> --sheet-name Summary
```

Hide again only if the workflow specifically needs cleanup or the user wants background mode.

## Best Practices

1. Preserve the current visibility state unless the user asked for something different.
2. `arrange` and `set-state` may make Excel visible; use them intentionally.
3. Use `get-info` before changing the window if visibility state matters.
4. Use status-bar text only when Excel is visible.
5. Do not assume that hiding Excel is equivalent to closing the workbook.

## Workbook Close Interaction

Window commands and workbook lifecycle are separate concerns:

- `window hide` hides Excel
- `session save` persists changes and keeps the workbook open
- `session close --save` persists changes and closes the workbook session

For interactive user workflows, prefer `session save` over `session close --save`.
