$ErrorActionPreference = "Stop"

if (-not $env:PYTHON) {
    $pythonCommand = Get-Command python -ErrorAction SilentlyContinue
    if (-not $pythonCommand) {
        throw "Set PYTHON or activate a Python 3.12+ environment before building the bundle."
    }
    $env:PYTHON = $pythonCommand.Source
}

& $env:PYTHON (Join-Path $PSScriptRoot "build_bundle.py")
