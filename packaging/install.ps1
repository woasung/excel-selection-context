param(
    [string]$InstallRoot = (Join-Path $env:LOCALAPPDATA "CodexExcelBundle\excel-selection-context"),
    [string]$ConfigPath = "",
    [string]$SkillsRoot = "",
    [string]$AgentsPath = "",
    [ValidateSet("User", "Process")]
    [string]$PathScope = "User"
)

$ErrorActionPreference = "Stop"

$ManagedAgentsBlockStart = "<!-- BEGIN excel-selection-context-bundle -->"
$ManagedAgentsBlockEnd = "<!-- END excel-selection-context-bundle -->"

function Get-CodexHome {
    if ($env:CODEX_HOME) {
        return $env:CODEX_HOME
    }
    return Join-Path $env:USERPROFILE ".codex"
}

function Get-CodexConfigPath {
    return Join-Path (Get-CodexHome) "config.toml"
}

function Get-CodexSkillsRoot {
    return Join-Path (Get-CodexHome) "skills"
}

function Get-CodexAgentsPath {
    return Join-Path (Get-CodexHome) "AGENTS.md"
}

function Ensure-TextFile {
    param([string]$Path)
    $dir = Split-Path -Parent $Path
    if ($dir -and -not (Test-Path $dir)) {
        New-Item -ItemType Directory -Force -Path $dir | Out-Null
    }
    if (-not (Test-Path $Path)) {
        Set-Content -LiteralPath $Path -Value "" -Encoding utf8
    }
}

function Backup-FileWithTimestamp {
    param(
        [string]$Path,
        [string]$Label
    )
    $backupPath = "$Path.$Label-$(Get-Date -Format 'yyyyMMddHHmmss')"
    Copy-Item -LiteralPath $Path -Destination $backupPath -Force
    return $backupPath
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

function Get-ManagedAgentsBlockPattern {
    $startPattern = [regex]::Escape($ManagedAgentsBlockStart)
    $endPattern = [regex]::Escape($ManagedAgentsBlockEnd)
    return "(?ms)^$startPattern\r?\n.*?^$endPattern\r?\n?"
}

function Get-ManagedAgentsBlock {
    param([string]$TemplateText)
    $body = $TemplateText -replace "`r`n", "`n"
    $body = $body -replace "`r", "`n"
    $body = $body.Trim("`n")
    if ($body) {
        $body = $body -replace "`n", "`r`n"
        return $ManagedAgentsBlockStart + "`r`n" + $body + "`r`n" + $ManagedAgentsBlockEnd + "`r`n"
    }
    return $ManagedAgentsBlockStart + "`r`n" + $ManagedAgentsBlockEnd + "`r`n"
}

function Upsert-ManagedAgentsBlock {
    param(
        [string]$ExistingText,
        [string]$ManagedBlock
    )
    $pattern = Get-ManagedAgentsBlockPattern
    if ([regex]::IsMatch($ExistingText, $pattern)) {
        return [regex]::Replace($ExistingText, $pattern, $ManagedBlock)
    }
    if (-not $ExistingText.Trim()) {
        return $ManagedBlock
    }
    $trimmed = $ExistingText.TrimEnd("`r", "`n")
    return $trimmed + "`r`n`r`n" + $ManagedBlock
}

function Get-PathScopeLabel {
    param([string]$Scope)
    if ($Scope -eq "Process") {
        return "process PATH"
    }
    return "user PATH"
}

function Add-PathEntry {
    param(
        [string]$PathEntry,
        [string]$Scope
    )
    if ($Scope -eq "Process") {
        $parts = @()
        if ($env:PATH) {
            $parts = $env:PATH -split ";" | Where-Object { $_ }
        }
        if ($parts -contains $PathEntry) {
            return $false
        }
        $env:PATH = if ($env:PATH) { "$PathEntry;$env:PATH" } else { $PathEntry }
        return $true
    }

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
                $existingMarker = Get-Content -LiteralPath $skillMarkerPath -Raw -Encoding utf8 | ConvertFrom-Json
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
$agentsTemplateSource = Join-Path $sourceRoot "AGENTS.bundle.md"

if (-not (Test-Path $selectionMcpSource)) { throw "Missing bundle file: $selectionMcpSource" }
if (-not (Test-Path $daemonExeSource)) { throw "Missing bundle file: $daemonExeSource" }
if (-not (Test-Path $excelCliSource)) { throw "Missing bundle file: $excelCliSource" }
if (-not (Test-Path $excelMcpSource)) { throw "Missing bundle file: $excelMcpSource" }
if (-not (Test-Path $excelCliSkillSource)) { throw "Missing bundle skill: $excelCliSkillSource" }
if (-not (Test-Path $excelMcpSkillSource)) { throw "Missing bundle skill: $excelMcpSkillSource" }
if (-not (Test-Path $agentsTemplateSource)) { throw "Missing bundle file: $agentsTemplateSource" }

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
Ensure-TextFile -Path $configPath
$backupPath = Backup-FileWithTimestamp -Path $configPath -Label "bak"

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

$config = Get-Content -LiteralPath $configPath -Raw -Encoding utf8
$config = Upsert-McpBlock -ConfigText $config -Name "excel_selection_context_mcp" -Block $selectionBlock
$config = Upsert-McpBlock -ConfigText $config -Name "excel" -Block $excelBlock
Set-Content -LiteralPath $configPath -Value $config -Encoding utf8

$skillsRootPath = if ($SkillsRoot) { $SkillsRoot } else { Get-CodexSkillsRoot }
New-Item -ItemType Directory -Force -Path $skillsRootPath | Out-Null

$installedCliSkill = Install-BundledSkill -SkillsRootPath $skillsRootPath -SkillName "excel-cli" -SourcePath $excelCliSkillSource -InstallRoot $InstallRoot
$installedMcpSkill = Install-BundledSkill -SkillsRootPath $skillsRootPath -SkillName "excel-mcp" -SourcePath $excelMcpSkillSource -InstallRoot $InstallRoot

$agentsPath = if ($AgentsPath) { $AgentsPath } else { Get-CodexAgentsPath }
Ensure-TextFile -Path $agentsPath
$agentsBackupPath = Backup-FileWithTimestamp -Path $agentsPath -Label "bak"
$agentsTemplate = Get-Content -LiteralPath $agentsTemplateSource -Raw -Encoding utf8
$managedAgentsBlock = Get-ManagedAgentsBlock -TemplateText $agentsTemplate
$agentsContent = Get-Content -LiteralPath $agentsPath -Raw -Encoding utf8
$agentsContent = Upsert-ManagedAgentsBlock -ExistingText $agentsContent -ManagedBlock $managedAgentsBlock
Set-Content -LiteralPath $agentsPath -Value $agentsContent -Encoding utf8

$cliDir = Join-Path $InstallRoot "third_party\excel-cli"
$pathAdded = Add-PathEntry -PathEntry $cliDir -Scope $PathScope
$pathScopeLabel = Get-PathScopeLabel -Scope $PathScope

Write-Host "Installed to: $InstallRoot"
Write-Host "Updated config: $configPath"
Write-Host "Backup config: $backupPath"
Write-Host "Installed skill: $installedCliSkill"
Write-Host "Installed skill: $installedMcpSkill"
Write-Host "Updated AGENTS: $agentsPath"
Write-Host "Backup AGENTS: $agentsBackupPath"
if ($pathAdded) {
    Write-Host "Added to ${pathScopeLabel}: $cliDir"
} else {
    Write-Host "$pathScopeLabel already contained: $cliDir"
}
Write-Host "Restart Codex and open a new terminal before using the hybrid Excel runtime."
