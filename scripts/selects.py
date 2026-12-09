"""
selects.py — cut a short selects reel out of a full-length episode.

    python scripts/selects.py --src "Episode.mp4" --out work/selects \
        --window 0:20 --window 6:48:7:08

A teaser uses ~25 s of a 30-60 minute recording. Copying the whole episode into
`public/` (gigabytes) and Whisper-transcribing all of it (minutes) buys nothing,
so this script cuts only the windows you need:

  selects.mp4   frame-accurate re-encode of every window, back to back,
                at the source resolution (keep it: the take is cropped 1.3-1.9x)
  selects.wav   the same windows from the source audio, 48 kHz stereo PCM —
                never via a lossy round trip, this is what clean.py starts from
  selects.json  the map: window i = source [a, b] -> selects [at, at + (b - a)]

Pass `selects.mp4` to scaffold.py as --source. Every time in edit.json is then
in SELECTS seconds. Give `--selects selects.json` to edl.py and it refuses a
segment or plate that straddles a join between two windows (that join is a hard
jump in time the viewer would see as a glitch, not an edit).

Window syntax: `a:b` in seconds, or `m:ss:m:ss` / `h:mm:ss:h:mm:ss` timecodes,
e.g. `6:48:7:08`. Pick windows from the episode's SRT (the reading copy), with
~1-2 s of air either side of the words you want, then transcribe selects.mp4.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path


def parse_tc(parts: list[str]) -> float:
    v = 0.0
    for p in parts:
        v = v * 60 + float(p)
    return v


def parse_window(s: str) -> tuple[float, float]:
    bits = s.split(":")
    if len(bits) == 2:
        return float(bits[0]), float(bits[1])
    if len(bits) % 2:
        sys.exit(f"selects: cannot parse window {s!r} (use a:b seconds or m:ss:m:ss)")
    half = len(bits) // 2
    return parse_tc(bits[:half]), parse_tc(bits[half:])


def probe(src: Path) -> dict:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
         "stream=width,height,r_frame_rate:format=duration", "-of", "json", str(src)],
        capture_output=True, text=True, check=True).stdout
    d = json.loads(out)
    st = d["streams"][0]
    num, den = st["r_frame_rate"].split("/")
    return {"w": st["width"], "h": st["height"], "fps": float(num) / float(den),
            "duration": float(d["format"]["duration"])}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--out", required=True, help="directory for selects.mp4/.wav/.json")
    ap.add_argument("--window", action="append", required=True)
    ap.add_argument("--crf", type=int, default=12)
    args = ap.parse_args()

    src = Path(args.src).resolve()
    out = Path(args.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    info = probe(src)
    fps = info["fps"]

    wins = [parse_window(w) for w in args.window]
    for a, b in wins:
        if not (0 <= a < b <= info["duration"] + 1e-3):
            sys.exit(f"selects: window {a}-{b}s is outside the source (0-{info['duration']:.2f}s)")

    # snap each window to whole frames so selects time maps to source time exactly
    snapped = [(round(a * fps) / fps, round(b * fps) / fps) for a, b in wins]

    parts, mapping, at = [], [], 0.0
    for i, (a, b) in enumerate(snapped):
        part = out / f"_part{i}.mp4"
        subprocess.run(
            ["ffmpeg", "-v", "error", "-y", "-ss", f"{a:.6f}", "-i", str(src), "-t", f"{b - a:.6f}",
             "-map", "0:v:0", "-c:v", "libx264", "-preset", "medium", "-crf", str(args.crf),
             "-pix_fmt", "yuv420p", "-r", f"{fps:g}", "-an", str(part)], check=True)
        parts.append(part)
        mapping.append({"i": i, "src": [round(a, 4), round(b, 4)], "at": round(at, 4),
                        "end": round(at + (b - a), 4)})
        at += b - a

    lst = out / "_parts.txt"
    lst.write_text("".join(f"file '{p.as_posix()}'\n" for p in parts), encoding="utf-8")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst),
                    "-c", "copy", "-movflags", "+faststart", str(out / "selects.mp4")], check=True)

    # audio: one filter graph over the original stream, sample-exact, no lossy hop
    chains = "".join(f"[0:a]atrim=start={a:.6f}:end={b:.6f},asetpts=PTS-STARTPTS[a{i}];"
                     for i, (a, b) in enumerate(snapped))
    graph = chains + "".join(f"[a{i}]" for i in range(len(snapped))) + \
        f"concat=n={len(snapped)}:v=0:a=1,aresample=48000[out]"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-filter_complex", graph,
                    "-map", "[out]", "-ac", "2", "-c:a", "pcm_s16le", str(out / "selects.wav")],
                   check=True)

    for p in parts:
        p.unlink(missing_ok=True)
    lst.unlink(missing_ok=True)

    meta = {"source": str(src), "fps": fps, "width": info["w"], "height": info["h"],
            "windows": mapping,
            "joins": [m["at"] for m in mapping[1:]]}
    (out / "selects.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")

    print(f"selects: {len(mapping)} windows, {at:.2f}s total, {info['w']}x{info['h']} @ {fps:g}")
    for m in mapping:
        print(f"  source {m['src'][0]:9.3f}-{m['src'][1]:9.3f}  ->  selects {m['at']:7.3f}-{m['end']:7.3f}")
    print(f"selects: wrote {out / 'selects.mp4'}, selects.wav, selects.json")


if __name__ == "__main__":
    main()
