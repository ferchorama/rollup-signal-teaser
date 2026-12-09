# rollup-signal-teaser setup for Windows (macOS / Linux: bash setup.sh).
#
#   powershell -ExecutionPolicy Bypass -File .\setup.ps1
#
# Two behaviours, in this order:
#
#   1. If some Python on this machine ALREADY has faster-whisper, nothing is
#      installed. The script just tells you which interpreter it found and how to
#      pin it. Installing a second copy because the skill could not be bothered to
#      look is the thing this script exists to avoid.
#
#   2. Either way it creates .venv IN THE FOLDER YOU ARE WORKING IN (not in
#      the skill folder) and installs requirements.txt there (OpenCV for
#      framing_scan.py, auto-editor for deadair.py), minus faster-whisper if step 1
#      found one. Then it runs doctor.py.
#
# Override at any time with:
#   $env:WHISPER_PYTHON = "C:\path\to\python.exe"
# or per call:
#   python scripts\transcribe.py ... --python "C:\path\to\python.exe"

$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$work = (Get-Location).Path

Write-Host '==> node / ffmpeg' -ForegroundColor Cyan
foreach ($c in @('node', 'npm', 'ffmpeg', 'ffprobe')) {
    $found = Get-Command $c -ErrorAction SilentlyContinue
    if ($found) { Write-Host "    $c : $($found.Source)" }
    else { Write-Warning "    $c : MISSING - install it and put it on PATH" }
}

Write-Host ''
Write-Host '==> looking for an existing Whisper' -ForegroundColor Cyan
$probe = & python "$here\scripts\whisper_env.py" 2>&1
$probe | ForEach-Object { Write-Host "    $_" }

$req = Join-Path $here 'requirements.txt'
if ($LASTEXITCODE -eq 0) {
    Write-Host '    found one - faster-whisper will not be installed again' -ForegroundColor Green
    $req = Join-Path $env:TEMP 'signal-teaser-req.txt'
    Get-Content (Join-Path $here 'requirements.txt') | Where-Object { $_ -notmatch '^faster-whisper' } | Set-Content $req
}

Write-Host ''
Write-Host "==> .venv in $work" -ForegroundColor Cyan
if (Get-Command uv -ErrorAction SilentlyContinue) {
    & uv venv --allow-existing "$work\.venv" | Out-Null
    $vpy = "$work\.venv\Scripts\python.exe"
    & uv pip install --python $vpy -r $req -q
} else {
    & python -m venv "$work\.venv"
    $vpy = "$work\.venv\Scripts\python.exe"
    if (-not (Test-Path $vpy)) { throw "venv python missing at $vpy" }
    & $vpy -m pip install --upgrade pip --quiet
    & $vpy -m pip install -r $req --quiet
}

Write-Host ''
& $vpy (Join-Path $here 'scripts\doctor.py')
Write-Host ''
Write-Host 'setup: use this interpreter for the skill''s scripts:' -ForegroundColor Green
Write-Host "    $vpy"
Write-Host '  (faster-whisper downloads its model on the first run: ~75 MB for small.en)'
