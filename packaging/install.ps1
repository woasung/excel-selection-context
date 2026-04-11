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

$sourceRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$mcpExeSource = Join-Path $sourceRoot "bin\excel-selection-context-mcp.exe"
$daemonExeSource = Join-Path $sourceRoot "bin\excel-selection-daemon.exe"
$excelMcpSource = Join-Path $sourceRoot "third_party\excel-mcp\mcp-excel.exe"
$excelMcpSkillSource = Join-Path $sourceRoot "skills\excel-mcp"

if (-not (Test-Path $mcpExeSource)) { throw "Missing bundle file: $mcpExeSource" }
if (-not (Test-Path $daemonExeSource)) { throw "Missing bundle file: $daemonExeSource" }
if (-not (Test-Path $excelMcpSource)) { throw "Missing bundle file: $excelMcpSource" }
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

$installedExcel = Join-Path $InstallRoot "third_party\excel-mcp\mcp-excel.exe"
$installedSelectionMcp = Join-Path $InstallRoot "bin\excel-selection-context-mcp.exe"

$excelBlock = @"
[mcp_servers.excel]
command = '$installedExcel'
args = []
"@

$selectionBlock = @"
[mcp_servers.excel_selection_context_mcp]
command = '$installedSelectionMcp'
args = []
"@

$config = Get-Content -LiteralPath $configPath -Raw
$config = Upsert-McpBlock -ConfigText $config -Name "excel" -Block $excelBlock
$config = Upsert-McpBlock -ConfigText $config -Name "excel_selection_context_mcp" -Block $selectionBlock
Set-Content -LiteralPath $configPath -Value $config -Encoding utf8

$skillsRootPath = if ($SkillsRoot) { $SkillsRoot } else { Get-CodexSkillsRoot }
New-Item -ItemType Directory -Force -Path $skillsRootPath | Out-Null
$installedSkillRoot = Join-Path $skillsRootPath "excel-mcp"
if (Test-Path $installedSkillRoot) {
    Remove-Item -LiteralPath $installedSkillRoot -Recurse -Force
}
Copy-Item -LiteralPath $excelMcpSkillSource -Destination $installedSkillRoot -Recurse -Force
$skillMarker = @{
    installedBy = "excel-selection-context-bundle"
    installRoot = $InstallRoot
    installedAt = (Get-Date).ToString("o")
} | ConvertTo-Json
Set-Content -LiteralPath (Join-Path $installedSkillRoot ".bundle-installed.json") -Value $skillMarker -Encoding utf8

Write-Host "Installed to: $InstallRoot"
Write-Host "Updated config: $configPath"
Write-Host "Backup config: $backupPath"
Write-Host "Installed skill: $installedSkillRoot"
Write-Host "Restart Codex before using the new bundle."
