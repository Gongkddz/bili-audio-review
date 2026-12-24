[CmdletBinding()]
param([switch]$InstallSkill, [string]$SkillDirectory)

$ErrorActionPreference = 'Stop'
$project = $PSScriptRoot
$runtime = Join-Path $project 'runtime'
$python = Join-Path $runtime 'python/python.exe'

if (!(Test-Path -LiteralPath $python -PathType Leaf)) {
    $manifest = Get-Content -LiteralPath (Join-Path $project 'dependencies.json') -Raw | ConvertFrom-Json
    $arch = if ($env:PROCESSOR_ARCHITECTURE -eq 'ARM64' -or $env:PROCESSOR_ARCHITEW6432 -eq 'ARM64') { 'windows-arm64' } else { 'windows-x64' }
    $asset = @($manifest.platforms.$arch.assets) | Where-Object { $_.name -like 'cpython-*' } | Select-Object -First 1
    if (!$asset) { throw "dependencies.json has no Python runtime for $arch." }
    $downloads = Join-Path $project '.cache/downloads'
    New-Item -ItemType Directory -Force -Path $downloads | Out-Null
    $file = Join-Path $downloads $asset.name
    if (!(Test-Path -LiteralPath $file) -or (Get-FileHash -LiteralPath $file).Hash.ToLowerInvariant() -ne $asset.sha256) {
        $partial = "$file.partial"
        Write-Host "Downloading $($asset.name)"
        & curl.exe --silent --show-error --fail --location --retry 2 --connect-timeout 15 --max-time 900 `
            --proto '=https' --proto-redir '=https' --output $partial $asset.url
        if ($LASTEXITCODE -ne 0) { throw "Download failed: $($asset.name)" }
        if ((Get-FileHash -LiteralPath $partial).Hash.ToLowerInvariant() -ne $asset.sha256) {
            throw "SHA-256 mismatch: $($asset.name)"
        }
        Move-Item -LiteralPath $partial -Destination $file -Force
    }
    $tempRoot = Join-Path $project ('.cache/pybootstrap-' + [guid]::NewGuid().ToString('N'))
    New-Item -ItemType Directory -Force -Path $tempRoot | Out-Null
    try {
        & tar.exe -xf $file -C $tempRoot
        if ($LASTEXITCODE -ne 0) { throw "Extraction failed: $($asset.name)" }
        $extracted = Join-Path $tempRoot 'python'
        if (!(Test-Path -LiteralPath (Join-Path $extracted 'python.exe'))) {
            throw 'Unexpected Python archive layout.'
        }
        New-Item -ItemType Directory -Force -Path $runtime | Out-Null
        $target = Join-Path $runtime 'python'
        if (Test-Path -LiteralPath $target) { Remove-Item -LiteralPath $target -Recurse -Force }
        Move-Item -LiteralPath $extracted -Destination $target
    } finally {
        if (Test-Path -LiteralPath $tempRoot) { Remove-Item -LiteralPath $tempRoot -Recurse -Force }
    }
}

$arguments = @('-I', '-B', (Join-Path $project 'setup.py'))
if ($InstallSkill) {
    $arguments += '--install-skill'
    if ($SkillDirectory) { $arguments += $SkillDirectory }
}
& $python @arguments
if ($LASTEXITCODE -ne 0) { throw 'Dependency setup failed.' }
