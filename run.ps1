$ErrorActionPreference = 'Stop'
$interactive = $args.Count -eq 0
try {
    if ($interactive) {
        Write-Host 'Bili Audio Review'
        $link = (Read-Host 'Paste a Bilibili URL or BV/av ID').Trim()
        if (!$link) { return }
        $args = @('--url', $link)
    }
    & (Join-Path $PSScriptRoot 'setup.ps1')
    $python = Join-Path $PSScriptRoot 'runtime/python/python.exe'
    & $python -I -B -X utf8 (Join-Path $PSScriptRoot 'review_audio.py') @args
    $status = $LASTEXITCODE
    if ($interactive -and $status -eq 0) {
        Write-Host "Transcript: find transcript.txt under $PSScriptRoot\output"
        Write-Host 'Ask your AI assistant to summarize and critique that transcript.'
    }
    exit $status
} finally {
    if ($interactive) { Read-Host 'Press Enter to close' | Out-Null }
}
