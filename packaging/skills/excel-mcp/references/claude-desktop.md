# Claude Desktop Configuration

Excel MCP Server works with Claude Desktop on Windows, but this reference should be read through the bundle policy used in this project.

## Configuration Location

Claude Desktop config file:

```text
%APPDATA%\Claude\claude_desktop_config.json
```

## Basic Configuration

```json
{
  "mcpServers": {
    "excel-mcp": {
      "command": "excel-mcp-server.exe",
      "args": []
    }
  }
}
```

Or using the .NET tool:

```json
{
  "mcpServers": {
    "excel-mcp": {
      "command": "dotnet",
      "args": ["excel-mcp-server"]
    }
  }
}
```

## Windows Container Considerations

Claude Desktop runs in a Windows container with specific constraints.

### File System Access

The container has limited file system access. Excel files should be in accessible locations:

- `C:\Users\<username>\Documents\`
- `C:\Users\<username>\Desktop\`
- `%TEMP%` or `C:\Users\<username>\AppData\Local\Temp\`

Working in Documents is usually the safest default.

### Excel Instance

- Excel MCP Server manages its own Excel instance via COM automation
- The Excel window may be visible or hidden depending on the operation
- Long-running operations may show Excel progress indicators

### Session Persistence

Sessions are tied to the Claude Desktop session:

- Closing Claude Desktop terminates active Excel sessions
- Unsaved changes may be lost
- Save explicitly when you need persistence
- Do not assume that persistence requires closing the workbook

## Recommended Workflow

```text
1. Create or open a file in an accessible location
2. Perform analysis or workbook operations through MCP tools
3. Persist appropriately:
   - interactive existing workbook -> save and keep open
   - batch / cleanup workflow -> save and close
```

## Troubleshooting

### "Excel not found" Error

- Ensure Microsoft Excel is installed
- Excel 2016, 2019, 2021, or Microsoft 365 is required

### "Access denied" Error

- Check that the file path is in an accessible directory
- Ensure the file is not open in another Excel instance
- Try the Documents folder

### "COM timeout" Error

- Excel may be showing a dialog, so visible Excel may help diagnose it
- The operation may simply be long-running
- Restart Claude Desktop if Excel becomes unresponsive

### VBA Operations Fail

VBA requires explicit trust settings in Excel:

1. Open Excel Options -> Trust Center -> Trust Center Settings
2. Enable "Trust access to the VBA project object model"
3. Restart Excel MCP Server

## MCPB Bundle Alternative

For simplified installation, use the MCPB bundle if the upstream project provides it:

1. Download the `.mcpb` bundle from releases
2. Install it
3. Restart Claude Desktop
