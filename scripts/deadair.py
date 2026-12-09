"""
deadair.py — remove dead air inside ONE segment with auto-editor, safely.

    python scripts/deadair.py --edit edit.json --segment quote \
        --video selects/selects.mp4 --wav selects/selects.wav \
        -- --frame-margin 4 --edit audio:threshold=4%

Everything after `--` goes to auto-editor verbatim (the user's house settings are
`--frame-margin 4 --edit audio:threshold=4%`). The script:

1. cuts the segment out of the video + lossless wav (so auto-editor hears the dry
   dialogue — never run it on the finished film: the music bed defeats the
   threshold, and the plates/score would drift off the picture),
2. runs `auto-editor <clip> <args> --export v3` and reads the kept ranges,
3. checks every REMOVED range is really silent (RMS of each frame <= --max-db on
   the dialogue) — an envelope dip can be a /p/ /t/ /k/ closure inside a word,
4. writes `"keep": [[a, b], ...]` (selects seconds, frame-exact) into that
   segment of edit.json. edl.py expands it into back-to-back pieces; plates, score
   and framing follow, and the jump-cut guard allows those joins (the user asked).

Removing pauses inside a single shot IS a jump cut. Do it only when asked; the
user asked for it on the Sergey build's closer.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SR = 48000



def find_auto_editor():
    """auto-editor on PATH, else next to this Python (a venv that is not activated)."""
    exe = shutil.which("auto-editor")
    if exe:
        return exe
    bindir = Path(sys.executable).parent
    for name in ("auto-editor", "auto-editor.exe"):
        if (bindir / name).exists():
            return str(bindir / name)
    return None

def main() -> None:
    import numpy as np

    argv = sys.argv[1:]
    passthru = []
    if "--" in argv:
        i = argv.index("--")
        argv, passthru = argv[:i], argv[i + 1:]
    ap = argparse.ArgumentParser()
    ap.add_argument("--edit", required=True)
    ap.add_argument("--segment", required=True)
    ap.add_argument("--video", required=True)
    ap.add_argument("--wav", required=True)
    ap.add_argument("--max-db", type=float, default=-40.0, help="loudest frame allowed in a removed range")
    args = ap.parse_args(argv)
    if not passthru:
        passthru = ["--frame-margin", "4", "--edit", "audio:threshold=4%"]
    ae = find_auto_editor()
    if not ae:
        sys.exit("deadair: auto-editor not found (pip install auto-editor, or run setup.ps1 / setup.sh)")

    edit_p = Path(args.edit)
    edit = json.loads(edit_p.read_text(encoding="utf-8"))
    fps = int(edit.get("fps", 30))
    seg = next((s for s in edit["segments"] if s["id"] == args.segment), None)
    if seg is None:
        sys.exit(f"deadair: no segment {args.segment!r}")
    a, b = seg["src"]
    a_f = round(a * fps)  # work in whole frames from here on

    tmp = Path(tempfile.mkdtemp(prefix="deadair_"))
    clip = tmp / "segment.mov"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{a:.6f}", "-i", args.video,
                    "-ss", f"{a:.6f}", "-i", args.wav, "-t", f"{b - a:.6f}", "-map", "0:v", "-map", "1:a",
                    "-c:v", "libx264", "-crf", "16", "-c:a", "pcm_s16le", str(clip)], check=True)
    out = tmp / "segment.v3"
    r = subprocess.run([ae, str(clip), *passthru, "--export", "v3", "-o", str(out), "--no-open"],
                       capture_output=True, text=True)
    produced = out if out.exists() else next(tmp.glob("segment*.v3*"), None)  # it may append .v3
    if r.returncode != 0 or produced is None:
        sys.exit("deadair: auto-editor failed\n" + (r.stderr or r.stdout)[-2000:])
    tl = json.loads(produced.read_text(encoding="utf-8"))
    num, den = (int(v) for v in str(tl["timebase"]).split("/"))
    if num / den != fps:
        sys.exit(f"deadair: auto-editor timebase {tl['timebase']} != film fps {fps}")
    kept = sorted((c["offset"], c["offset"] + c["dur"]) for c in tl["v"][0])

    # removed ranges must be silent on the dry dialogue
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", args.wav, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
    x = np.frombuffer(raw, np.float32).astype(float)
    total = round((b - a) * fps)
    gaps, prev = [], 0
    for k0, k1 in kept:
        if k0 > prev:
            gaps.append((prev, k0))
        prev = k1
    if prev < total:
        gaps.append((prev, total))
    bad = []
    for g0, g1 in gaps:
        loud = max(20 * np.log10(np.sqrt(np.mean(x[int((a_f + f) / fps * SR):int((a_f + f + 1) / fps * SR)] ** 2)) + 1e-9)
                   for f in range(g0, g1))
        t0, t1 = (a_f + g0) / fps, (a_f + g1) / fps
        flag = "" if loud <= args.max_db else "  <- NOT silent"
        print(f"deadair: remove {t0:8.3f}-{t1:8.3f}s ({g1 - g0:3d} f)  loudest frame {loud:6.1f} dBFS{flag}")
        if flag:
            bad.append((t0, t1, loud))
    if bad:
        sys.exit(f"deadair: {len(bad)} removed range(s) contain speech — raise the threshold or margin")

    keep = [[round((a_f + k0) / fps, 4), round((a_f + k1) / fps, 4)] for k0, k1 in kept]
    seg["keep"] = keep
    seg["_keep_from"] = "auto-editor " + " ".join(passthru)
    edit_p.write_text(json.dumps(edit, indent=2, ensure_ascii=False), encoding="utf-8")
    cut = (total - sum(k1 - k0 for k0, k1 in kept)) / fps
    print(f"deadair: {args.segment}: kept {len(keep)} pieces, removed {cut:.2f}s -> {edit_p}")
    shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
