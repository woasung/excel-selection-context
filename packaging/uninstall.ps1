param(
    [string]$InstallRoot = (Join-Path $env:LOCALAPPDATA "CodexExcelBundle\excel-selection-context"),
    [string]$ConfigPath = "",
    [string]$SkillsRoot = ""
)

$ErrorActionPreference = "Stop"

function Get-CodexConfigPath {
    return Join-Path $env:USERPROFILE ".codex\config.toml"
}

function Get-CodexSkillsRoot {
    return Join-Path $env:USERPROFILE ".codex\skills"
}

function Get-McpBlockPattern {
    param([string]$Name)
    return "(?ms)^\[mcp_servers\.$([regex]::Escape($Name))\][\r\n]+.*?(?=^\[|\z)"
}

function Remove-McpBlockIfMatches {
    param(
        [string]$ConfigText,
        [string]$Name,
        [string]$ExpectedCommand
    )
    $pattern = Get-McpBlockPattern -Name $Name
    $match = [regex]::Match($ConfigText, $pattern)
    if (-not $match.Success) {
        return $ConfigText
    }
    $block = $match.Value
    $expectedLine = "command = '$ExpectedCommand'"
    if ($block -notmatch [regex]::Escape($expectedLine)) {
        return $ConfigText
    }
    return $ConfigText.Remove($match.Index, $match.Length).TrimEnd() + "`r`n"
}

$configPath = if ($ConfigPath) { $ConfigPath } else { Get-CodexConfigPath }
if (Test-Path $configPath) {
    $backupPath = "$configPath.uninstall.bak-$(Get-Date -Format 'yyyyMMddHHmmss')"
    Copy-Item -LiteralPath $configPath -Destination $backupPath -Force
    $config = Get-Content -LiteralPath $configPath -Raw
    $excelPath = Join-Path $InstallRoot "third_party\excel-mcp\mcp-excel.exe"
    $selectionMcpPath = Join-Path $InstallRoot "bin\excel-selection-context-mcp.exe"
    $config = Remove-McpBlockIfMatches -ConfigText $config -Name "excel" -ExpectedCommand $excelPath
    $config = Remove-McpBlockIfMatches -ConfigText $config -Name "excel_selection_context_mcp" -ExpectedCommand $selectionMcpPath
    Set-Content -LiteralPath $configPath -Value $config -Encoding utf8
    Write-Host "Updated config: $configPath"
    Write-Host "Backup config: $backupPath"
}

$skillsRootPath = if ($SkillsRoot) { $SkillsRoot } else { Get-CodexSkillsRoot }
$installedSkillRoot = Join-Path $skillsRootPath "excel-mcp"
$markerPath = Join-Path $installedSkillRoot ".bundle-installed.json"
if (Test-Path $markerPath) {
    try {
        $marker = Get-Content -LiteralPath $markerPath -Raw | ConvertFrom-Json
        if ($marker.installRoot -eq $InstallRoot) {
            Remove-Item -LiteralPath $installedSkillRoot -Recurse -Force
            Write-Host "Removed skill: $installedSkillRoot"
        }
    } catch {
        Write-Host "Skipped skill removal due to unreadable marker: $markerPath"
    }
}

if (Test-Path $InstallRoot) {
    Remove-Item -LiteralPath $InstallRoot -Recurse -Force
    Write-Host "Removed: $InstallRoot"
} else {
    Write-Host "Install root not found: $InstallRoot"
}
