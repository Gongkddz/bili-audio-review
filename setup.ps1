[CmdletBinding()]
param([switch]$InstallSkill, [string]$SkillDirectory)

$ErrorActionPreference = 'Stop'
if ($env:PROCESSOR_ARCHITECTURE -ne 'AMD64' -and $env:PROCESSOR_ARCHITEW6432 -ne 'AMD64') {
    throw 'This release requires x64 Windows.'
}

$project = $PSScriptRoot
$runtime = Join-Path $project 'runtime'
$manifest = Join-Path $project 'dependencies.json'
$manifestHash = (Get-FileHash -LiteralPath $manifest).Hash
$cache = Join-Path $project '.cache'
$downloads = Join-Path $cache 'downloads'

function Test-Runtime {
    param([string]$Directory)
    $stamp = Join-Path $Directory 'manifest.sha256'
    if (!(Test-Path -LiteralPath $stamp) -or (Get-Content -LiteralPath $stamp -Raw).Trim() -ne $manifestHash) {
        return $false
    }
    $required = @(
        'python/python.exe', 'python/Lib/site-packages/sherpa_onnx/__init__.py',
        'tools/bbdown/BBDown.exe', 'tools/ffmpeg/bin/ffmpeg.exe', 'tools/ffmpeg/bin/ffprobe.exe',
        'models/silero_vad.onnx',
        'models/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2024-07-17/model.int8.onnx',
        'models/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2024-07-17/tokens.txt'
    )
    foreach ($file in $required) {
        if (!(Test-Path -LiteralPath (Join-Path $Directory $file) -PathType Leaf)) {
            return $false
        }
    }
    return $true
}

function Get-Asset {
    param($Asset)
    $file = Join-Path $downloads $Asset.name
    if ((Test-Path -LiteralPath $file) -and (Get-FileHash -LiteralPath $file).Hash -eq $Asset.sha256) {
        return $file
    }
    $partial = "$file.partial"
    Write-Host "Downloading $($Asset.name)"
    & curl.exe --silent --show-error --fail --location --retry 2 --connect-timeout 15 --max-time 600 `
        --proto '=https' --proto-redir '=https' --output $partial $Asset.url
    if ($LASTEXITCODE -ne 0) {
        throw "Download failed: $($Asset.name). Run setup again to retry."
    }
    if ((Get-FileHash -LiteralPath $partial).Hash -ne $Asset.sha256) {
        throw "SHA-256 mismatch: $($Asset.name)"
    }
    Move-Item -LiteralPath $partial -Destination $file -Force
    return $file
}

if (!(Test-Runtime $runtime)) {
    New-Item -ItemType Directory -Force -Path $downloads | Out-Null
    try {
        $lock = [IO.File]::Open((Join-Path $cache 'setup.lock'), 'OpenOrCreate', 'ReadWrite', 'None')
    } catch [IO.IOException] {
        throw 'Another setup is running or the installation directory is unavailable.'
    }
    $stage = $null
    try {
        if (!(Test-Runtime $runtime)) {
            $stageName = 'stage-' + [guid]::NewGuid().ToString('N')
            $cachePath = (Resolve-Path -LiteralPath $cache).Path
            $stage = Join-Path $cachePath $stageName
            New-Item -ItemType Directory -Path $stage | Out-Null
            foreach ($asset in (Get-Content -LiteralPath $manifest -Raw | ConvertFrom-Json)) {
                $file = Get-Asset $asset
                $target = Join-Path $stage $asset.target
                if ($asset.archive) {
                    New-Item -ItemType Directory -Force -Path $target | Out-Null
                    $entries = @($asset.entries)
                    & tar.exe -xf $file -C $target "--strip-components=$($asset.strip)" @entries
                    if ($LASTEXITCODE -ne 0) { throw "Extraction failed: $($asset.name)" }
                } else {
                    New-Item -ItemType Directory -Force -Path (Split-Path -Parent $target) | Out-Null
                    Copy-Item -LiteralPath $file -Destination $target
                }
            }
            Copy-Item -LiteralPath (Join-Path $project 'licenses/BBDown.txt') -Destination (Join-Path $stage 'tools/bbdown/LICENSE')
            Copy-Item -LiteralPath (Join-Path $project 'licenses/Silero-VAD.txt') -Destination (Join-Path $stage 'models/Silero-VAD-LICENSE')
            Copy-Item -LiteralPath (Join-Path $project 'licenses/FunASR-Model.txt') -Destination (Join-Path $stage 'models/FunASR-MODEL_LICENSE')
            & (Join-Path $stage 'python/python.exe') -I -B -c "import sherpa_onnx; assert sherpa_onnx.__version__ == '2.0.3'"
            if ($LASTEXITCODE -ne 0) { throw 'The bundled Python could not load sherpa-onnx.' }
            Set-Content -LiteralPath (Join-Path $stage 'manifest.sha256') -Value $manifestHash -Encoding ascii
            if (!(Test-Runtime $stage)) { throw 'The staged runtime is incomplete.' }

            # Preserve the existing installation until the replacement is ready.
            $backup = $null
            if (Test-Path -LiteralPath $runtime) {
                $backup = Join-Path $cachePath ('runtime-backup-' + [guid]::NewGuid().ToString('N'))
                [IO.Directory]::Move($runtime, $backup)
            }
            try {
                [IO.Directory]::Move($stage, $runtime)
                $stage = $null
            } catch {
                if ($backup) { [IO.Directory]::Move($backup, $runtime) }
                throw
            }
            Write-Host "Ready: $runtime"
        }
    } finally {
        if ($stage -and (Test-Path -LiteralPath $stage) -and
            (Split-Path -Parent (Resolve-Path -LiteralPath $stage).Path) -eq $cachePath) {
            Remove-Item -LiteralPath $stage -Recurse -Force
        }
        $lock.Dispose()
    }
}

if ($InstallSkill) {
    if (!$SkillDirectory) {
        $codexDir = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $env:USERPROFILE '.codex' }
        $SkillDirectory = Join-Path $codexDir 'skills'
    }
    $destination = [IO.Path]::GetFullPath((Join-Path $SkillDirectory 'bili-audio-review'))
    $source = Join-Path $project 'skills/bili-audio-review'
    if (Test-Path -LiteralPath $destination) {
        $existing = Join-Path $destination 'SKILL.md'
        if (!(Test-Path -LiteralPath $existing) -or
            (Get-FileHash -LiteralPath $existing).Hash -ne (Get-FileHash -LiteralPath (Join-Path $source 'SKILL.md')).Hash) {
            throw "A different skill already exists at $destination. Keep it or choose -SkillDirectory."
        }
    } else {
        New-Item -ItemType Directory -Force -Path (Split-Path -Parent $destination) | Out-Null
        Copy-Item -LiteralPath $source -Destination $destination -Recurse
    }
    Set-Content -LiteralPath (Join-Path $destination 'install-root.txt') -Value $project -Encoding utf8
    Write-Host "Skill installed: $destination"
}
