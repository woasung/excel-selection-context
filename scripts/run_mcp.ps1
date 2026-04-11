$ErrorActionPreference = "Stop"

if (-not $env:PYTHON) {
    throw "Set PYTHON to a Python 3.12+ interpreter before running this script."
}

$env:PYTHONPATH = (Resolve-Path (Join-Path $PSScriptRoot "..\\src")).Path
& $env:PYTHON -m excel_selection_context.mcp.server @args
