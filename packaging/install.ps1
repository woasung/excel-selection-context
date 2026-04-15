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

function Install-BundledSkill {
    param(
        [string]$SkillsRootPath,
        [string]$SkillName,
        [string]$SourcePath,
        [string]$InstallRoot
    )

    $installedSkillRoot = Join-Path $SkillsRootPath $SkillName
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

    Copy-Item -LiteralPath $SourcePath -Destination $installedSkillRoot -Recurse -Force
    $skillMarker = @{
        installedBy = "excel-selection-context-bundle"
        installRoot = $InstallRoot
        installedAt = (Get-Date).ToString("o")
    } | ConvertTo-Json
    Set-Content -LiteralPath $skillMarkerPath -Value $skillMarker -Encoding utf8
    return $installedSkillRoot
}

$sourceRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$selectionMcpSource = Join-Path $sourceRoot "bin\excel-selection-context-mcp.exe"
$daemonExeSource = Join-Path $sourceRoot "bin\excel-selection-daemon.exe"
$excelCliSource = Join-Path $sourceRoot "third_party\excel-cli\excelcli.exe"
$excelMcpSource = Join-Path $sourceRoot "third_party\excel-mcp\mcp-excel.exe"
$excelCliSkillSource = Join-Path $sourceRoot "skills\excel-cli"
$excelMcpSkillSource = Join-Path $sourceRoot "skills\excel-mcp"

if (-not (Test-Path $selectionMcpSource)) { throw "Missing bundle file: $selectionMcpSource" }
if (-not (Test-Path $daemonExeSource)) { throw "Missing bundle file: $daemonExeSource" }
if (-not (Test-Path $excelCliSource)) { throw "Missing bundle file: $excelCliSource" }
if (-not (Test-Path $excelMcpSource)) { throw "Missing bundle file: $excelMcpSource" }
if (-not (Test-Path $excelCliSkillSource)) { throw "Missing bundle skill: $excelCliSkillSource" }
if (-not (Test-Path $excelMcpSkillSource)) { throw "Missing bundle skill: $excelMcpSkillSource" }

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
$installedExcelMcp = Join-Path $InstallRoot "third_party\excel-mcp\mcp-excel.exe"

$selectionBlock = @"
[mcp_servers.excel_selection_context_mcp]
command = '$installedSelectionMcp'
args = []
"@

$excelBlock = @"
[mcp_servers.excel]
command = '$installedExcelMcp'
args = []
"@

$config = Get-Content -LiteralPath $configPath -Raw
$config = Upsert-McpBlock -ConfigText $config -Name "excel_selection_context_mcp" -Block $selectionBlock
$config = Upsert-McpBlock -ConfigText $config -Name "excel" -Block $excelBlock
Set-Content -LiteralPath $configPath -Value $config -Encoding utf8

$skillsRootPath = if ($SkillsRoot) { $SkillsRoot } else { Get-CodexSkillsRoot }
New-Item -ItemType Directory -Force -Path $skillsRootPath | Out-Null

$installedCliSkill = Install-BundledSkill -SkillsRootPath $skillsRootPath -SkillName "excel-cli" -SourcePath $excelCliSkillSource -InstallRoot $InstallRoot
$installedMcpSkill = Install-BundledSkill -SkillsRootPath $skillsRootPath -SkillName "excel-mcp" -SourcePath $excelMcpSkillSource -InstallRoot $InstallRoot

$cliDir = Join-Path $InstallRoot "third_party\excel-cli"
$pathAdded = Add-UserPathEntry -PathEntry $cliDir

Write-Host "Installed to: $InstallRoot"
Write-Host "Updated config: $configPath"
Write-Host "Backup config: $backupPath"
Write-Host "Installed skill: $installedCliSkill"
Write-Host "Installed skill: $installedMcpSkill"
if ($pathAdded) {
    Write-Host "Added to user PATH: $cliDir"
} else {
    Write-Host "PATH already contained: $cliDir"
}
Write-Host "Restart Codex and open a new terminal before using the hybrid Excel runtime."
