#!/usr/bin/env bash
# rollup-signal-teaser setup for macOS / Linux (and Git Bash on Windows).
#
#   bash setup.sh            # run from the folder you are working in
#
# Same contract as setup.ps1:
#   1. checks node / npm / ffmpeg / ffprobe and says how to get any that are missing;
#   2. if some Python on this machine ALREADY has faster-whisper, it is reused (not reinstalled);
#   3. creates .venv IN THE WORKING FOLDER and installs requirements.txt into it
#      (minus faster-whisper when step 2 found one);
#   4. runs doctor.py with that venv.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORK="$(pwd)"
# first interpreter that really runs (on Windows "python3" can be the Microsoft Store stub)
PY=""
for c in python3 python py; do
  if command -v "$c" >/dev/null 2>&1 && "$c" -c 'import sys; sys.exit(sys.version_info < (3, 10))' >/dev/null 2>&1; then
    PY="$(command -v "$c")"; break
  fi
done
[ -n "$PY" ] || { echo "setup: Python 3.10+ is required (none of python3/python/py runs)"; exit 1; }

echo "==> node / ffmpeg"
for c in node npm ffmpeg ffprobe; do
  if command -v "$c" >/dev/null 2>&1; then echo "    $c : $(command -v "$c")"
  else echo "    $c : MISSING  (macOS: brew install node ffmpeg | Debian/Ubuntu: sudo apt install nodejs npm ffmpeg)"; fi
done

echo; echo "==> looking for an existing Whisper"
REQ="$HERE/requirements.txt"
if "$PY" "$HERE/scripts/whisper_env.py" >/dev/null 2>&1; then
  echo "    found one - faster-whisper will not be installed again"
  REQ="$(mktemp)"; grep -v '^faster-whisper' "$HERE/requirements.txt" > "$REQ"
fi

echo; echo "==> .venv in $WORK"
if command -v uv >/dev/null 2>&1; then uv venv --allow-existing "$WORK/.venv" >/dev/null
else "$PY" -m venv "$WORK/.venv"; fi
VPY="$WORK/.venv/bin/python"; [ -x "$VPY" ] || VPY="$WORK/.venv/Scripts/python.exe"
if command -v uv >/dev/null 2>&1; then uv pip install --python "$VPY" -r "$REQ" -q
else "$VPY" -m pip install -q --upgrade pip && "$VPY" -m pip install -q -r "$REQ"; fi

echo; "$VPY" "$HERE/scripts/doctor.py" || true
echo; echo "setup: use this interpreter for the skill's scripts:"
echo "    $VPY        (or: source .venv/bin/activate)"
