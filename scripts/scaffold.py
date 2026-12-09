"""
scaffold.py — create a working Remotion project for one film.

    python scripts/scaffold.py --dest work/my-teaser --edit edit.json \
        --source raw.mp4

Copies the template, drops in the fonts / lockup / grain, brings the take into
`public/media/`, and writes `edit.json` at the project root. It does not render
anything and does not need node_modules — run `npm install` afterwards.
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent


def copy_tree(src: Path, dst: Path) -> None:
    dst.mkdir(parents=True, exist_ok=True)
    for item in src.iterdir():
        target = dst / item.name
        if item.is_dir():
            copy_tree(item, target)
        else:
            shutil.copy2(item, target)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dest", required=True, help="project directory to create")
    ap.add_argument("--edit", required=True, help="edit.json for this film")
    ap.add_argument("--source", required=True, help="the raw video")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    dest = Path(args.dest).resolve()
    if dest.exists() and any(dest.iterdir()) and not args.force:
        sys.exit(f"scaffold: {dest} already exists and is not empty (use --force)")

    edit = Path(args.edit).resolve()
    source = Path(args.source).resolve()
    if not source.exists():
        sys.exit(f"scaffold: source video not found: {source}")
    json.loads(edit.read_text(encoding="utf-8"))  # fail early on malformed edit

    proj = dest / "remotion"
    copy_tree(SKILL / "templates" / "remotion", proj)

    pub = proj / "public"
    (pub / "media").mkdir(parents=True, exist_ok=True)
    (pub / "fonts").mkdir(parents=True, exist_ok=True)

    for f in (SKILL / "assets" / "fonts").glob("*.woff2"):
        shutil.copy2(f, pub / "fonts" / f.name)
    shutil.copy2(SKILL / "assets" / "logo" / "rollup-logo.png", pub / "media" / "rollup-logo.png")
    shutil.copy2(SKILL / "assets" / "logo" / "rollup-logo-ink.png", pub / "media" / "rollup-logo-ink.png")
    shutil.copy2(SKILL / "assets" / "tex" / "grain.png", pub / "media" / "grain.png")
    shutil.copy2(source, pub / "media" / "source.mp4")
    if edit != (dest / "edit.json").resolve():  # edit.json may already live in the project
        shutil.copy2(edit, dest / "edit.json")
    # a selects reel (selects.py) carries its own lossless audio: use it as the dialogue source
    sel_wav = source.with_name("selects.wav")
    if sel_wav.exists():
        shutil.copy2(sel_wav, dest / "dialogue48.wav")
        print(f"scaffold: dialogue48.wav <- {sel_wav.name} (lossless, same windows)")

    # the template's data files are generated, never shipped
    data = proj / "src" / "data"
    data.mkdir(parents=True, exist_ok=True)
    for stale in ("timeline.ts", "audio.ts"):
        (data / stale).unlink(missing_ok=True)

    print(f"scaffold: {proj}")
    print("  next:")
    print(f"    cd {proj}")
    print("    npm install")
    print("    ffmpeg -i public/media/source.mp4 -vn -ac 2 -ar 48000 ../dialogue48.wav")
    print("    python ../<skill>/scripts/transcribe.py --src public/media/source.mp4 --out ../transcript.json")
    print("    python ../<skill>/scripts/edl.py --edit ../edit.json --transcript ../transcript.json --out src/data/timeline.ts")


if __name__ == "__main__":
    main()
