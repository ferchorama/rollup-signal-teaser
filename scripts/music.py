#!/usr/bin/env python3
"""music -- choose the soundtrack for a teaser.

The skill ships eight SIGNAL cues in `assets/music/cues/`. They are all 148-158 BPM
news-builds, so the choice is editorial (which one fits the story), not technical. This
module is the one place that knows where they are and what they measure.

    python scripts/music.py --list              # what is available, with measured facts
    python scripts/music.py --pick pressure     # print the absolute path

`score.py --music` takes the same names, so all of these mean the same cue:

    --music pressure
    --music "SIGNAL - build 01 Pressure.wav"
    --music assets/music/cues/SIGNAL - build 01 Pressure.wav
    --music path/to/cue.mp3                       (any audio file of your own)
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
CUES = SKILL / "assets" / "music" / "cues"
MANIFEST = CUES / "manifest.json"


def load_manifest() -> list[dict]:
    if not MANIFEST.is_file():
        return []
    return json.loads(MANIFEST.read_text(encoding="utf-8")).get("cues", [])


def _norm(s: str) -> str:
    """Fold a name to letters+digits so 'build 01 Pressure' == 'Pressure' == 'pressure'."""
    return "".join(ch for ch in s.lower() if ch.isalnum())


def resolve(name: str) -> Path:
    """Name -> path. Raises SystemExit with the available keys when nothing matches."""
    cues = load_manifest()

    # 1. exact key
    for c in cues:
        if c["key"] == name.lower():
            return CUES / c["file"]

    # 2. a file that exists as given (relative to cwd, then to the skill)
    for cand in (Path(name).expanduser(), SKILL / name):
        if cand.is_file():
            return cand.resolve()

    # 3. fuzzy: 'pressure', 'build 01', 'SIGNAL - build 01 Pressure.wav', 'cue 30'
    want = _norm(name)
    scored = []
    for c in cues:
        for h in (_norm(c["key"]), _norm(c["file"]), _norm(c.get("label", ""))):
            if h and (want == h or want in h or h in want):
                scored.append((abs(len(h) - len(want)), c))
                break
    if scored:
        scored.sort(key=lambda t: t[0])
        if len(scored) > 1 and scored[0][0] == scored[1][0]:
            print(f"music: '{name}' is ambiguous between {scored[0][1]['key']} and "
                  f"{scored[1][1]['key']}; pick one by key", file=sys.stderr)
            raise SystemExit(2)
        best = scored[0][1]
        print(f"music: '{name}' -> {best['key']}", file=sys.stderr)
        return CUES / best["file"]

    keys = ", ".join(c["key"] for c in cues) or "(no manifest)"
    raise SystemExit(f"music: no cue matches '{name}'. Available: {keys}\n"
                     f"       (or pass a path to an audio file)")


def describe() -> str:
    cues = load_manifest()
    if not cues:
        return f"no cue manifest at {MANIFEST}"
    rows = [("KEY", "LEN", "BPM", "KEY SIG", "LRA", "ENERGY", "FILE")]
    for c in cues:
        rows.append((
            c["key"],
            f"{c['seconds']:.1f}s",
            f"{c['bpm']:.0f}" if c.get("bpm") else "?",
            c.get("key_sig") or "?",
            f"{c['lra_lu']:.1f} LU" if c.get("lra_lu") is not None else "?",
            c.get("shape", ""),
            c["label"],
        ))
    widths = [max(len(r[i]) for r in rows) for i in range(len(rows[0]))]
    out = ["Soundtracks (all news-builds; pick by how urgent the story is, not by tempo)"]
    for k, r in enumerate(rows):
        out.append("  " + "  ".join(v.ljust(w) for v, w in zip(r, widths)).rstrip())
        if k == 0:
            out.append("  " + "  ".join("-" * w for w in widths))
    out.append("")
    out.append("  A cue shorter than the film is loop-extended on a beat boundary by")
    out.append("  score.py; a longer one is cut at the end card (see references/audio.md).")
    return "\n".join(out)


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="choose the teaser soundtrack")
    ap.add_argument("--list", action="store_true", help="show the available cues and their measurements")
    ap.add_argument("--pick", metavar="NAME", help="print the absolute path of a cue")
    a = ap.parse_args(argv)
    if a.pick:
        print(str(resolve(a.pick)))
        return
    print(describe())


if __name__ == "__main__":
    main()
