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

function Remove-UserPathEntry {
    param([string]$PathEntry)
    $currentUserPath = [Environment]::GetEnvironmentVariable("PATH", "User")
    if (-not $currentUserPath) {
        return $false
    }
    $parts = $currentUserPath -split ";" | Where-Object { $_ -and $_ -ne $PathEntry }
    $changed = ($parts.Count -ne ($currentUserPath -split ";" | Where-Object { $_ }).Count)
    if ($changed) {
        [Environment]::SetEnvironmentVariable("PATH", ($parts -join ";"), "User")
        $env:PATH = (($env:PATH -split ";" | Where-Object { $_ -and $_ -ne $PathEntry }) -join ";")
    }
    return $changed
}

function Remove-BundledSkill {
    param(
        [string]$SkillsRootPath,
        [string]$SkillName,
        [string]$InstallRoot
    )
    $installedSkillRoot = Join-Path $SkillsRootPath $SkillName
    $markerPath = Join-Path $installedSkillRoot ".bundle-installed.json"
    if (-not (Test-Path $markerPath)) {
        return
    }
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

$configPath = if ($ConfigPath) { $ConfigPath } else { Get-CodexConfigPath }
if (Test-Path $configPath) {
    $backupPath = "$configPath.uninstall.bak-$(Get-Date -Format 'yyyyMMddHHmmss')"
    Copy-Item -LiteralPath $configPath -Destination $backupPath -Force
    $config = Get-Content -LiteralPath $configPath -Raw
    $selectionMcpPath = Join-Path $InstallRoot "bin\excel-selection-context-mcp.exe"
    $excelMcpPath = Join-Path $InstallRoot "third_party\excel-mcp\mcp-excel.exe"
    $config = Remove-McpBlockIfMatches -ConfigText $config -Name "excel_selection_context_mcp" -ExpectedCommand $selectionMcpPath
    $config = Remove-McpBlockIfMatches -ConfigText $config -Name "excel" -ExpectedCommand $excelMcpPath
    Set-Content -LiteralPath $configPath -Value $config -Encoding utf8
    Write-Host "Updated config: $configPath"
    Write-Host "Backup config: $backupPath"
}

$skillsRootPath = if ($SkillsRoot) { $SkillsRoot } else { Get-CodexSkillsRoot }
Remove-BundledSkill -SkillsRootPath $skillsRootPath -SkillName "excel-cli" -InstallRoot $InstallRoot
Remove-BundledSkill -SkillsRootPath $skillsRootPath -SkillName "excel-mcp" -InstallRoot $InstallRoot

$cliDir = Join-Path $InstallRoot "third_party\excel-cli"
$pathRemoved = Remove-UserPathEntry -PathEntry $cliDir
if ($pathRemoved) {
    Write-Host "Removed PATH entry: $cliDir"
}

if (Test-Path $InstallRoot) {
    Remove-Item -LiteralPath $InstallRoot -Recurse -Force
    Write-Host "Removed: $InstallRoot"
} else {
    Write-Host "Install root not found: $InstallRoot"
}
