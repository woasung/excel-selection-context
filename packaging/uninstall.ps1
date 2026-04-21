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

function Get-ManagedAgentsBlockPattern {
    $startPattern = [regex]::Escape($ManagedAgentsBlockStart)
    $endPattern = [regex]::Escape($ManagedAgentsBlockEnd)
    return "(?ms)^$startPattern\r?\n.*?^$endPattern\r?\n?"
}

function Remove-ManagedAgentsBlock {
    param([string]$ExistingText)
    $pattern = Get-ManagedAgentsBlockPattern
    if (-not [regex]::IsMatch($ExistingText, $pattern)) {
        return $ExistingText
    }

    $withoutManagedBlock = [regex]::Replace($ExistingText, $pattern, "")
    $normalized = $withoutManagedBlock -replace "`r`n", "`n"
    $normalized = $normalized -replace "`r", "`n"
    $normalized = $normalized.Trim("`n")
    $normalized = [regex]::Replace($normalized, "\n{3,}", "`n`n")

    if (-not $normalized) {
        return ""
    }

    return ($normalized -replace "`n", "`r`n") + "`r`n"
}

function Get-PathScopeLabel {
    param([string]$Scope)
    if ($Scope -eq "Process") {
        return "process PATH"
    }
    return "user PATH"
}

function Remove-PathEntry {
    param(
        [string]$PathEntry,
        [string]$Scope
    )
    if ($Scope -eq "Process") {
        if (-not $env:PATH) {
            return $false
        }
        $parts = $env:PATH -split ";" | Where-Object { $_ -and $_ -ne $PathEntry }
        $changed = ($parts.Count -ne ($env:PATH -split ";" | Where-Object { $_ }).Count)
        if ($changed) {
            $env:PATH = $parts -join ";"
        }
        return $changed
    }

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
        $marker = Get-Content -LiteralPath $markerPath -Raw -Encoding utf8 | ConvertFrom-Json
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
    $backupPath = Backup-FileWithTimestamp -Path $configPath -Label "uninstall.bak"
    $config = Get-Content -LiteralPath $configPath -Raw -Encoding utf8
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

$agentsPath = if ($AgentsPath) { $AgentsPath } else { Get-CodexAgentsPath }
if (Test-Path $agentsPath) {
    $agentsBackupPath = Backup-FileWithTimestamp -Path $agentsPath -Label "uninstall.bak"
    $agentsContent = Get-Content -LiteralPath $agentsPath -Raw -Encoding utf8
    $agentsContent = Remove-ManagedAgentsBlock -ExistingText $agentsContent
    Set-Content -LiteralPath $agentsPath -Value $agentsContent -Encoding utf8
    Write-Host "Updated AGENTS: $agentsPath"
    Write-Host "Backup AGENTS: $agentsBackupPath"
}

$cliDir = Join-Path $InstallRoot "third_party\excel-cli"
$pathRemoved = Remove-PathEntry -PathEntry $cliDir -Scope $PathScope
if ($pathRemoved) {
    $pathScopeLabel = Get-PathScopeLabel -Scope $PathScope
    Write-Host "Removed $pathScopeLabel entry: $cliDir"
}

if (Test-Path $InstallRoot) {
    Remove-Item -LiteralPath $InstallRoot -Recurse -Force
    Write-Host "Removed: $InstallRoot"
} else {
    Write-Host "Install root not found: $InstallRoot"
}
