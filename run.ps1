$ErrorActionPreference = 'Stop'
$interactive = $args.Count -eq 0
try {
    if ($interactive) {
        Write-Host 'B 站速览'
        $link = (Read-Host '粘贴 B 站链接或 BV/av 号').Trim()
        if (!$link) { return }
        $args = @('--url', $link)
    }
    & (Join-Path $PSScriptRoot 'setup.ps1')
    $python = Join-Path $PSScriptRoot 'runtime/python/python.exe'
    $runner = Join-Path $PSScriptRoot 'review_audio.py'
    if (!$interactive) {
        & $python -I -B -X utf8 $runner @args
        exit $LASTEXITCODE
    }
    $encoding = [Console]::OutputEncoding
    try {
        [Console]::OutputEncoding = [Text.Encoding]::UTF8
        $reply = & $python -I -B -X utf8 $runner @args
        $status = $LASTEXITCODE
    } finally {
        [Console]::OutputEncoding = $encoding
    }
    if ($status -eq 0) {
        $job = $reply | ConvertFrom-Json
        $transcript = Join-Path (Split-Path -Parent $job.manifest) $job.transcript
        Write-Host "`n转写完成。"
        Write-Host $transcript
        Write-Host '把这份 TXT 发给你的 AI 助手，就能继续总结和追问。'
    }
    exit $status
} finally {
    if ($interactive) { Read-Host '按回车关闭' | Out-Null }
}
