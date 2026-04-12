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

function Ensure-ConfigFile {
    param([string]$Path)
    $dir = Split-Path -Parent $Path
    if (-not (Test-Path $dir)) {
        New-Item -ItemType Directory -Force -Path $dir | Out-Null
    }
    if (-not (Test-Path $Path)) {
        Set-Content -LiteralPath $Path -Value "" -Encoding utf8
    }
}

function Get-McpBlockPattern {
    param([string]$Name)
    return "(?ms)^\[mcp_servers\.$([regex]::Escape($Name))\][\r\n]+.*?(?=^\[|\z)"
}

function Upsert-McpBlock {
    param(
        [string]$ConfigText,
        [string]$Name,
        [string]$Block
    )
    $pattern = Get-McpBlockPattern -Name $Name
    if ($ConfigText -match $pattern) {
        return [regex]::Replace($ConfigText, $pattern, $Block + "`r`n")
    }
    if ($ConfigText -and -not $ConfigText.EndsWith("`n")) {
        $ConfigText += "`r`n"
    }
    return ($ConfigText + "`r`n" + $Block + "`r`n")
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

function Add-UserPathEntry {
    param([string]$PathEntry)
    $currentUserPath = [Environment]::GetEnvironmentVariable("PATH", "User")
    $parts = @()
    if ($currentUserPath) {
        $parts = $currentUserPath -split ";" | Where-Object { $_ }
    }
    if ($parts -contains $PathEntry) {
        if (($env:PATH -split ";") -notcontains $PathEntry) {
            $env:PATH = "$PathEntry;$env:PATH"
        }
        return $false
    }
    $newUserPath = if ($currentUserPath) { "$currentUserPath;$PathEntry" } else { $PathEntry }
    [Environment]::SetEnvironmentVariable("PATH", $newUserPath, "User")
    $env:PATH = "$PathEntry;$env:PATH"
    return $true
}

$sourceRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$mcpExeSource = Join-Path $sourceRoot "bin\excel-selection-context-mcp.exe"
$daemonExeSource = Join-Path $sourceRoot "bin\excel-selection-daemon.exe"
$excelCliSource = Join-Path $sourceRoot "third_party\excel-cli\excelcli.exe"
$excelCliSkillSource = Join-Path $sourceRoot "skills\excel-cli"

if (-not (Test-Path $mcpExeSource)) { throw "Missing bundle file: $mcpExeSource" }
if (-not (Test-Path $daemonExeSource)) { throw "Missing bundle file: $daemonExeSource" }
if (-not (Test-Path $excelCliSource)) { throw "Missing bundle file: $excelCliSource" }
if (-not (Test-Path $excelCliSkillSource)) { throw "Missing bundle skill: $excelCliSkillSource" }

New-Item -ItemType Directory -Force -Path $InstallRoot | Out-Null
Get-ChildItem -LiteralPath $sourceRoot -Force | ForEach-Object {
    $target = Join-Path $InstallRoot $_.Name
    if ($_.PSIsContainer) {
        if (Test-Path $target) {
            Remove-Item -LiteralPath $target -Recurse -Force
        }
        Copy-Item -LiteralPath $_.FullName -Destination $target -Recurse -Force
    } else {
        Copy-Item -LiteralPath $_.FullName -Destination $target -Force
    }
}

$configPath = if ($ConfigPath) { $ConfigPath } else { Get-CodexConfigPath }
Ensure-ConfigFile -Path $configPath
$backupPath = "$configPath.bak-$(Get-Date -Format 'yyyyMMddHHmmss')"
Copy-Item -LiteralPath $configPath -Destination $backupPath -Force

$installedSelectionMcp = Join-Path $InstallRoot "bin\excel-selection-context-mcp.exe"
$legacyExcelMcp = Join-Path $InstallRoot "third_party\excel-mcp\mcp-excel.exe"

$selectionBlock = @"
[mcp_servers.excel_selection_context_mcp]
command = '$installedSelectionMcp'
args = []
"@

$config = Get-Content -LiteralPath $configPath -Raw
$config = Remove-McpBlockIfMatches -ConfigText $config -Name "excel" -ExpectedCommand $legacyExcelMcp
$config = Upsert-McpBlock -ConfigText $config -Name "excel_selection_context_mcp" -Block $selectionBlock
Set-Content -LiteralPath $configPath -Value $config -Encoding utf8

$skillsRootPath = if ($SkillsRoot) { $SkillsRoot } else { Get-CodexSkillsRoot }
New-Item -ItemType Directory -Force -Path $skillsRootPath | Out-Null

$legacySkillRoot = Join-Path $skillsRootPath "excel-mcp"
$legacyMarkerPath = Join-Path $legacySkillRoot ".bundle-installed.json"
if (Test-Path $legacyMarkerPath) {
    try {
        $legacyMarker = Get-Content -LiteralPath $legacyMarkerPath -Raw | ConvertFrom-Json
        if ($legacyMarker.installRoot -eq $InstallRoot) {
            Remove-Item -LiteralPath $legacySkillRoot -Recurse -Force
        }
    } catch {
    }
}

$installedSkillRoot = Join-Path $skillsRootPath "excel-cli"
$skillMarkerPath = Join-Path $installedSkillRoot ".bundle-installed.json"
if (Test-Path $installedSkillRoot) {
    $shouldBackup = $true
    if (Test-Path $skillMarkerPath) {
        try {
            $existingMarker = Get-Content -LiteralPath $skillMarkerPath -Raw | ConvertFrom-Json
            if ($existingMarker.installRoot -eq $InstallRoot) {
                $shouldBackup = $false
            }
        } catch {
        }
    }
    if ($shouldBackup) {
        $backupSkillRoot = "$installedSkillRoot.backup-$(Get-Date -Format 'yyyyMMddHHmmss')"
        Move-Item -LiteralPath $installedSkillRoot -Destination $backupSkillRoot
    } else {
        Remove-Item -LiteralPath $installedSkillRoot -Recurse -Force
    }
}

Copy-Item -LiteralPath $excelCliSkillSource -Destination $installedSkillRoot -Recurse -Force
$skillMarker = @{
    installedBy = "excel-selection-context-bundle"
    installRoot = $InstallRoot
    installedAt = (Get-Date).ToString("o")
} | ConvertTo-Json
Set-Content -LiteralPath $skillMarkerPath -Value $skillMarker -Encoding utf8

$cliDir = Join-Path $InstallRoot "third_party\excel-cli"
$pathAdded = Add-UserPathEntry -PathEntry $cliDir

Write-Host "Installed to: $InstallRoot"
Write-Host "Updated config: $configPath"
Write-Host "Backup config: $backupPath"
Write-Host "Installed skill: $installedSkillRoot"
if ($pathAdded) {
    Write-Host "Added to user PATH: $cliDir"
} else {
    Write-Host "PATH already contained: $cliDir"
}
Write-Host "Restart Codex and open a new terminal before using excelcli."
