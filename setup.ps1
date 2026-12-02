# Whisper for the SIGNAL teaser.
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
#   2. If none does, it creates .venv IN THE FOLDER YOU ARE WORKING IN (not in
#      the skill folder) and installs faster-whisper there.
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

if ($LASTEXITCODE -eq 0) {
    Write-Host ''
    Write-Host 'setup: an interpreter with faster-whisper already exists - nothing installed.' -ForegroundColor Green
    Write-Host '       pin it so every run finds it:'
    Write-Host '         $env:WHISPER_PYTHON = "<the path printed above>"'
    return
}

Write-Host ''
Write-Host "==> none found. Installing into the working folder:" -ForegroundColor Cyan
Write-Host "    $work\.venv"
if (Get-Command uv -ErrorAction SilentlyContinue) {
    Write-Host '    (using uv)'
    & uv venv "$work\.venv"
    & uv pip install --python "$work\.venv\Scripts\python.exe" faster-whisper numpy
} else {
    & python -m venv "$work\.venv"
    $vpy = "$work\.venv\Scripts\python.exe"
    if (-not (Test-Path $vpy)) { throw "venv python missing at $vpy" }
    & $vpy -m pip install --upgrade pip --quiet
    & $vpy -m pip install faster-whisper numpy --quiet
}

$vpy = "$work\.venv\Scripts\python.exe"
Write-Host ''
Write-Host 'setup: done' -ForegroundColor Green
Write-Host "  python: $vpy"
Write-Host '  pin it for this shell:'
Write-Host "    `$env:WHISPER_PYTHON = `"$vpy`""
Write-Host '  (faster-whisper downloads its model on the first run: ~75 MB for small.en)'
