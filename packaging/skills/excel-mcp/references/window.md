# Window Management Reference

## Tools

- **`window`**: Control Excel window visibility, position, and state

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

Do not force visible Excel for ordinary background analysis.

## Best Practices

1. Preserve the current visibility state unless the user asked for something different.
2. `arrange` and `set-state` may make Excel visible; use them intentionally.
3. Use `get-info` before changing the window if visibility state matters.
4. Use status-bar text only when Excel is visible.
5. Do not assume that visibility changes imply workbook close.

## Save vs Close

Window commands and workbook lifecycle are separate concerns:

- `window(show)` or `window(hide)` changes visibility
- save persists changes
- close ends the workbook session

For interactive analysis workflows, prefer save + keep open over close.
