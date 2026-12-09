"""
doctor.py — is this machine able to build a SIGNAL teaser?

    python scripts/doctor.py

Prints one line per dependency and, where something is missing, the exact fix.
Exits non-zero if anything required is absent, so it can gate a pipeline.
"""
from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

OK, WARN, BAD = "ok  ", "warn", "FAIL"


def which(cmd: str) -> str | None:
    return shutil.which(cmd)


def version(cmd: list[str]) -> str:
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=20)
        out = (p.stdout or p.stderr).strip().splitlines()
        return out[0][:70] if out else "?"
    except Exception:
        return "?"


def main() -> None:
    rows: list[tuple[str, str, str, str]] = []  # state, name, found, fix

    node = which("node")
    rows.append((OK if node else BAD, "node", version(["node", "-v"]) if node else "missing",
                 "install Node >= 22 — https://nodejs.org"))
    npm = which("npm") or which("npm.cmd")
    rows.append((OK if npm else BAD, "npm", version(["npm", "-v"]) if npm else "missing",
                 "ships with Node"))

    ff = which("ffmpeg")
    rows.append((OK if ff else BAD, "ffmpeg", version(["ffmpeg", "-version"]) if ff else "missing",
                 "install ffmpeg and put it on PATH"))
    fp = which("ffprobe")
    rows.append((OK if fp else BAD, "ffprobe", version(["ffprobe", "-version"]) if fp else "missing",
                 "ships with ffmpeg"))

    py = sys.version_info
    rows.append((OK if py >= (3, 10) else BAD, "python", f"{py.major}.{py.minor}.{py.micro}",
                 "Python 3.10+ required"))

    try:
        __import__("numpy")
        rows.append((OK, "numpy", "importable", ""))
    except Exception:
        rows.append((BAD, "numpy", "not importable", "pip install numpy  (or run setup.ps1 / setup.sh)"))

    # on-request tools: missing ones only block the script that needs them
    try:
        import cv2
        rows.append((OK, "opencv", cv2.__version__, ""))
    except Exception:
        rows.append((WARN, "opencv", "not importable (framing_scan.py)", "pip install opencv-python-headless"))
    from deadair import find_auto_editor
    ae = find_auto_editor()
    rows.append((OK if ae else WARN, "auto-editor", ae or "missing (deadair.py)", "pip install auto-editor"))

    # Whisper does not have to live in *this* interpreter. Ask the resolver where
    # one actually is, and say so — "not importable" alone sends people installing
    # a second copy they did not need.
    from whisper_env import install_hint, resolve

    exe, how, tried = resolve()
    if exe:
        rows.append((OK, "faster-whisper", f"{exe}  [{how}]", ""))
    else:
        rows.append((BAD, "faster-whisper", "no interpreter found that has it",
                     "point at one with WHISPER_PYTHON, or install into the working folder:\n"
                     + "\n".join("       " + ln.strip() for ln in install_hint().splitlines())))

    skill = Path(__file__).resolve().parent.parent
    for rel in ["templates/remotion/src/Film.tsx", "assets/fonts/instrument-serif-400-normal.woff2",
                "assets/logo/rollup-logo.png", "assets/sfx/impact.wav"]:
        p = skill / rel
        rows.append((OK if p.exists() else BAD, rel, "present" if p.exists() else "missing",
                     "the skill folder is incomplete — reinstall it"))

    width = max(len(r[1]) for r in rows)
    hard = 0
    for state, name, found, fix in rows:
        print(f"[{state}] {name:<{width}}  {found}")
        if state in (BAD, WARN) and fix and state == WARN:
            print(f"       -> {fix}")
        if state == BAD:
            hard += 1
            if fix:
                print(f"       -> {fix}")

    print()
    if hard:
        print(f"doctor: {hard} blocking problem(s).")
        raise SystemExit(1)
    print("doctor: ready. next: python scripts/scaffold.py --help")


if __name__ == "__main__":
    main()
