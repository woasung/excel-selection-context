param(
    [string]$InstallRoot = (Join-Path $env:LOCALAPPDATA "CodexExcelBundle\excel-selection-context"),
    [string]$ConfigPath = "",
    [string]$SkillsRoot = "",
    [string]$AgentsPath = "",
    [string]$ReleaseInfoUrl = "",
    [string]$ReleaseInfoPath = "",
    [string]$BundleZipUrl = "",
    [string]$BundleZipPath = "",
    [ValidateSet("User", "Process")]
    [string]$PathScope = "User",
    [switch]$SkipProcessCheck,
    [switch]$Force
)

$ErrorActionPreference = "Stop"

function Read-JsonFile {
    param([string]$Path)
    return Get-Content -LiteralPath $Path -Raw -Encoding utf8 | ConvertFrom-Json
}

function Get-BundleManifestPath {
    param([string]$Root)
    return Join-Path $Root "bundle-manifest.json"
}

function Get-CurrentBundleVersion {
    param([string]$Root)
    $manifestPath = Get-BundleManifestPath -Root $Root
    if (-not (Test-Path $manifestPath)) {
        return $null
    }
    $manifest = Read-JsonFile -Path $manifestPath
    return [string]$manifest.appVersion
}

function Normalize-VersionString {
    param([string]$Value)
    if (-not $Value) {
        throw "Version string is empty."
    }
    $normalized = $Value.Trim()
    if ($normalized.StartsWith("v")) {
        $normalized = $normalized.Substring(1)
    }
    return $normalized
}

function Parse-Version {
    param([string]$Value)
    return [version](Normalize-VersionString -Value $Value)
}

function Get-BundleManifest {
    param([string]$Root)
    $manifestPath = Get-BundleManifestPath -Root $Root
    if (-not (Test-Path $manifestPath)) {
        throw "Bundle manifest not found: $manifestPath"
    }
    return Read-JsonFile -Path $manifestPath
}

function Get-ReleaseInfoFromJson {
    param([string]$JsonText)
    $data = $JsonText | ConvertFrom-Json
    if (-not $data.version) {
        throw "Release info is missing 'version'."
    }
    if (-not $data.bundleZipUrl) {
        throw "Release info is missing 'bundleZipUrl'."
    }
    return [pscustomobject]@{
        version = [string]$data.version
        bundleZipUrl = [string]$data.bundleZipUrl
        source = "release-info"
    }
}

function Get-ReleaseInfoFromGithub {
    param($Manifest)
    $repo = [string]$Manifest.update.githubRepo
    if (-not $repo) {
        throw "This bundle has no GitHub repo configured for updates. Set packaging/app-update.json before publishing, or pass -ReleaseInfoUrl / -ReleaseInfoPath / -BundleZipUrl."
    }

    $apiTemplate = [string]$Manifest.update.githubReleaseApiTemplate
    if (-not $apiTemplate) {
        $apiTemplate = "https://api.github.com/repos/{repo}/releases/latest"
    }
    $apiUrl = $apiTemplate.Replace("{repo}", $repo)

    $headers = @{
        "User-Agent" = "excel-selection-context-updater"
        "Accept" = "application/vnd.github+json"
    }
    $release = Invoke-RestMethod -Uri $apiUrl -Headers $headers
    $version = Normalize-VersionString -Value ([string]$release.tag_name)
    $pattern = [string]$Manifest.update.assetPattern
    $expectedName = $pattern.Replace("{version}", $version)
    $asset = $release.assets | Where-Object { $_.name -eq $expectedName } | Select-Object -First 1
    if (-not $asset) {
        $asset = $release.assets | Where-Object { $_.name -like "*.zip" -and $_.name -like "*$($Manifest.update.bundleName)*" } | Select-Object -First 1
    }
    if (-not $asset) {
        throw "No matching bundle zip asset found in latest GitHub release."
    }

    return [pscustomobject]@{
        version = $version
        bundleZipUrl = [string]$asset.browser_download_url
        source = "github"
    }
}

function Get-ReleaseInfo {
    param($Manifest)

    if ($BundleZipPath) {
        return [pscustomobject]@{
            version = if ($Force) { [string]$Manifest.appVersion } else { [string]$Manifest.appVersion }
            bundleZipPath = (Resolve-Path -LiteralPath $BundleZipPath).Path
            source = "bundle-path"
        }
    }

    if ($BundleZipUrl) {
        return [pscustomobject]@{
            version = [string]$Manifest.appVersion
            bundleZipUrl = $BundleZipUrl
            source = "bundle-url"
        }
    }

    if ($ReleaseInfoPath) {
        $json = Get-Content -LiteralPath $ReleaseInfoPath -Raw -Encoding utf8
        return Get-ReleaseInfoFromJson -JsonText $json
    }

    if ($ReleaseInfoUrl) {
        $headers = @{ "User-Agent" = "excel-selection-context-updater" }
        $response = Invoke-WebRequest -Uri $ReleaseInfoUrl -Headers $headers
        return Get-ReleaseInfoFromJson -JsonText $response.Content
    }

    return Get-ReleaseInfoFromGithub -Manifest $Manifest
}

function Assert-UpdateSafe {
    $running = Get-Process -Name "excel-selection-context-mcp","excel-selection-daemon","excelcli","mcp-excel" -ErrorAction SilentlyContinue
    if ($running) {
        $names = ($running | Select-Object -ExpandProperty ProcessName -Unique) -join ", "
        throw "Close Codex and any running Excel bundle processes before updating. Running processes: $names"
    }
}

function Download-Or-CopyBundle {
    param(
        $ReleaseInfo,
        [string]$TempDir
    )

    $zipPath = Join-Path $TempDir "bundle.zip"
    if ($ReleaseInfo.PSObject.Properties.Name -contains "bundleZipPath") {
        Copy-Item -LiteralPath $ReleaseInfo.bundleZipPath -Destination $zipPath -Force
        return $zipPath
    }

    $headers = @{ "User-Agent" = "excel-selection-context-updater" }
    Invoke-WebRequest -Uri $ReleaseInfo.bundleZipUrl -Headers $headers -OutFile $zipPath
    return $zipPath
}

$manifest = Get-BundleManifest -Root $InstallRoot
$currentVersion = Normalize-VersionString -Value ([string]$manifest.appVersion)
$releaseInfo = Get-ReleaseInfo -Manifest $manifest

if (-not $Force) {
    $current = Parse-Version -Value $currentVersion
    $latest = Parse-Version -Value ([string]$releaseInfo.version)
    if ($latest -le $current) {
        Write-Host "Already up to date. Current version: $currentVersion"
        return
    }
}

if (-not $SkipProcessCheck) {
    Assert-UpdateSafe
}

$tempRoot = Join-Path $env:TEMP ("excel-selection-context-update-" + [guid]::NewGuid().ToString())
New-Item -ItemType Directory -Force -Path $tempRoot | Out-Null

try {
    $zipPath = Download-Or-CopyBundle -ReleaseInfo $releaseInfo -TempDir $tempRoot
    $extractRoot = Join-Path $tempRoot "extract"
    Expand-Archive -LiteralPath $zipPath -DestinationPath $extractRoot -Force
    $bundleRoot = Get-ChildItem -LiteralPath $extractRoot -Directory | Select-Object -First 1
    if (-not $bundleRoot) {
        throw "Updated bundle archive does not contain a top-level directory."
    }

    $installScript = Join-Path $bundleRoot.FullName "install.ps1"
    if (-not (Test-Path $installScript)) {
        throw "Updated bundle is missing install.ps1"
    }

    $installParams = @{
        InstallRoot = $InstallRoot
        PathScope = $PathScope
    }
    if ($ConfigPath) { $installParams.ConfigPath = $ConfigPath }
    if ($SkillsRoot) { $installParams.SkillsRoot = $SkillsRoot }
    if ($AgentsPath) { $installParams.AgentsPath = $AgentsPath }

    & $installScript @installParams

    if ($Force) {
        Write-Host "Reinstalled bundle from: $($releaseInfo.source)"
    } else {
        Write-Host "Updated from $currentVersion to $($releaseInfo.version)"
    }
} finally {
    if (Test-Path $tempRoot) {
        Remove-Item -LiteralPath $tempRoot -Recurse -Force
    }
}
