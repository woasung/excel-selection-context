$ErrorActionPreference = "Stop"

if (-not $env:PYTHON) {
    throw "Set PYTHON to a Python 3.12+ interpreter before running this script."
}

$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$env:PYTHONPATH = (Join-Path $repoRoot "src")
$env:EXCEL_SELECTION_IDLE_TIMEOUT_SECONDS = "30"

$bridgePath = Join-Path $env:LOCALAPPDATA "CodexExcelSelectionContext\\bridge.json"
if (Test-Path $bridgePath) {
    Remove-Item $bridgePath -Force
}

$process = Start-Process -FilePath $env:PYTHON -ArgumentList "-m", "excel_selection_context.daemon.app" -WindowStyle Hidden -PassThru

try {
    for ($i = 0; $i -lt 40; $i++) {
        if (Test-Path $bridgePath) {
            break
        }
        Start-Sleep -Milliseconds 250
    }

    if (-not (Test-Path $bridgePath)) {
        throw "bridge.json was not created by selection_daemon."
    }

    $bridge = Get-Content -Raw $bridgePath | ConvertFrom-Json
    $headers = @{
        Authorization = "Bearer $($bridge.token)"
        "Content-Type" = "application/json"
    }

    $health = Invoke-RestMethod -Uri ("http://127.0.0.1:{0}/health" -f $bridge.port) -Headers $headers -Method Get
    $selection = Invoke-RestMethod -Uri ("http://127.0.0.1:{0}/selection" -f $bridge.port) -Headers $headers -Method Post -Body (@{
        include_values = $false
        include_formulas = $false
        max_cells = 20
    } | ConvertTo-Json -Compress)

    Write-Host "Health:"
    $health | ConvertTo-Json -Depth 5
    Write-Host ""
    Write-Host "Selection:"
    $selection | ConvertTo-Json -Depth 5
}
finally {
    if ($process -and -not $process.HasExited) {
        Stop-Process -Id $process.Id -Force
    }
}
