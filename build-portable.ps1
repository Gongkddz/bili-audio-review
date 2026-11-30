[CmdletBinding()]
param([switch]$Bootstrap)

$ErrorActionPreference = 'Stop'
$cache = Join-Path $PSScriptRoot '.cache'
$dist = Join-Path $PSScriptRoot 'dist'
New-Item -ItemType Directory -Force -Path $cache, $dist | Out-Null
$cache = (Resolve-Path -LiteralPath $cache).Path
$stage = Join-Path $cache ('package-' + [guid]::NewGuid().ToString('N'))
$variant = if ($Bootstrap) { 'bootstrap' } else { 'offline' }
$archive = Join-Path $dist "bili-audio-review-windows-x64-$variant.zip"
$temporary = Join-Path $dist ('.partial-' + [guid]::NewGuid().ToString('N') + '.zip')
$files = @(
    'AGENTS.md', 'README.md', 'LICENSE', 'THIRD_PARTY_NOTICES.md', 'dependencies.json',
    'setup.ps1', 'run.ps1', 'Start.cmd', 'review_audio.py', 'build-portable.ps1',
    'docs/cover.svg', 'licenses/BBDown.txt', 'licenses/FunASR-Model.txt', 'licenses/Silero-VAD.txt',
    'skills/bili-audio-review/SKILL.md', 'skills/bili-audio-review/agents/openai.yaml'
)
try {
    foreach ($file in $files) {
        $target = Join-Path $stage $file
        New-Item -ItemType Directory -Force -Path (Split-Path -Parent $target) | Out-Null
        Copy-Item -LiteralPath (Join-Path $PSScriptRoot $file) -Destination $target
    }
    if (!$Bootstrap) {
        $stagedDownloads = Join-Path $stage '.cache/downloads'
        New-Item -ItemType Directory -Force -Path $stagedDownloads | Out-Null
        foreach ($asset in (Get-Content (Join-Path $stage 'dependencies.json') -Raw | ConvertFrom-Json)) {
            $savedAsset = Join-Path $cache "downloads/$($asset.name)"
            if (Test-Path -LiteralPath $savedAsset -PathType Leaf) {
                Copy-Item -LiteralPath $savedAsset -Destination $stagedDownloads
            }
        }
        & (Join-Path $stage 'setup.ps1')
        $files += 'runtime'
    }
    & tar.exe -a -cf $temporary -C $stage @files
    if ($LASTEXITCODE -ne 0) { throw 'ZIP creation failed.' }
    Move-Item -LiteralPath $temporary -Destination $archive -Force
    $hash = (Get-FileHash -LiteralPath $archive).Hash.ToLowerInvariant()
    $name = [IO.Path]::GetFileName($archive)
    Set-Content -LiteralPath "$archive.sha256" -Value "$hash  $name" -Encoding ascii
    Write-Host "Built: $archive"
} finally {
    if ((Test-Path -LiteralPath $stage) -and
        (Split-Path -Parent (Resolve-Path -LiteralPath $stage).Path) -eq $cache) {
        Remove-Item -LiteralPath $stage -Recurse -Force
    }
    if (Test-Path -LiteralPath $temporary) { Remove-Item -LiteralPath $temporary -Force }
}
