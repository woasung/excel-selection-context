# Interactive Excel Visibility Patterns

This bundle supports visible Excel workflows for MCP analysis, but visible mode is optional. Use it when the user wants to watch the work, when authentication prompts require visible Excel, or when visual verification matters.

## When to Offer Visible Excel

Offer visible Excel only when at least one of these is true:

- the user explicitly says "show me", "let me watch", or similar
- the task involves chart placement, dashboard layout, or other visual verification
- IRM, AIP, or another prompt may require interactive sign-in

Do not ask about visible vs hidden execution for every multi-step task by default.

## Interactive Analysis Workflow

Use this when the user wants to watch workbook inspection or analysis live.

```text
1. file(open, path='analysis.xlsx')
2. window(show)
3. window(arrange, preset='right-half')
4. inspect workbook objects
5. summarize findings
6. if changes were made, save and keep open by default
```

## Presentation Workflow

Use this when the workbook already exists and the task is to walk through findings.

```text
1. file(open, path='analysis.xlsx')
2. window(show)
3. window(set-state, windowState='maximized')
4. activate sheets, inspect objects, optionally capture screenshots
5. summarize findings
```

Default ending:

- keep the workbook open for inspection unless the user asks to close it

## Close Behavior

Do not default to "save and close" at the end of a visible workflow.

Default close policy:

- visible interactive analysis: keep open
- background batch work: save and close
- explicit user request to close: save and close
