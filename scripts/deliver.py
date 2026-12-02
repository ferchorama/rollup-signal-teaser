"""
deliver.py — master the render to broadcast spec.

    python scripts/deliver.py --render out/master_raw.mp4 --score score.wav \
        --out "My Teaser 1080p.mp4" [--lufs -15 --tp -1.5]

Two things this exists to get right, both of which bit the reference build:

1. **Colour range.** Remotion renders full-range JPEG frames, so the H.264 comes
   out tagged `yuvj420p`. Streaming platforms and most NLEs expect limited-range
   `yuv420p` (bt709). Copying the video stream carries the wrong tag through, so
   the range is converted here — this is the one place a re-encode is correct.
2. **Loudness.** Measured on the score alone, then a single linear gain where the
   true peak allows it. Dynamic loudnorm is the fallback, not the default: it
   pumps a quiet end card.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path


def run(cmd: list[str]) -> str:
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        sys.exit(p.stderr[-3000:])
    return p.stdout + p.stderr


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--render", required=True, help="Remotion's master_raw.mp4")
    ap.add_argument("--score", required=True, help="the 48 kHz stereo score")
    ap.add_argument("--out", required=True)
    ap.add_argument("--lufs", type=float, default=-15.0)
    ap.add_argument("--tp", type=float, default=-1.5)
    ap.add_argument("--lra", type=float, default=11.0)
    ap.add_argument("--crf", type=int, default=15)
    args = ap.parse_args()

    for p in (args.render, args.score):
        if not Path(p).exists():
            sys.exit(f"deliver: missing {p}")

    # ---- pass 1: measure the score on its own
    m = run(["ffmpeg", "-hide_banner", "-i", args.score, "-af",
             f"loudnorm=I={args.lufs}:TP={args.tp}:LRA={args.lra}:print_format=json",
             "-f", "null", "-"])
    blob = json.loads(re.search(r"\{.*\}", m, re.S).group(0))
    i, tp, lra = float(blob["input_i"]), float(blob["input_tp"]), float(blob["input_lra"])
    print(f"measured: I={i} LUFS  TP={tp} dBTP  LRA={lra}")

    gain = args.lufs - i
    if tp + gain <= args.tp:
        af = f"volume={gain:.2f}dB"
        print(f"linear gain {gain:+.2f} dB -> I={i + gain:.2f}  TP={tp + gain:.2f}")
    else:
        af = (f"loudnorm=I={args.lufs}:TP={args.tp}:LRA={args.lra}"
              f":measured_I={i}:measured_TP={tp}:measured_LRA={lra}"
              f":measured_thresh={blob['input_thresh']}:offset={blob['target_offset']}:linear=true")
        print("dynamic loudnorm (a linear move would exceed the true-peak ceiling)")

    # ---- pass 2: range-convert the picture, re-encode the audio
    run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
         "-i", args.render, "-i", args.score,
         "-map", "0:v:0", "-map", "1:a:0",
         "-vf", "scale=in_range=full:out_range=limited:out_color_matrix=bt709,format=yuv420p",
         "-c:v", "libx264", "-preset", "slow", "-crf", str(args.crf), "-profile:v", "high",
         "-level", "4.1", "-pix_fmt", "yuv420p",
         "-x264-params", "colorprim=bt709:transfer=bt709:colormatrix=bt709",
         "-af", af, "-c:a", "aac", "-b:a", "320k", "-ar", "48000",
         "-movflags", "+faststart",
         "-color_range", "tv", "-color_primaries", "bt709", "-color_trc", "bt709",
         "-colorspace", "bt709",
         args.out])

    # ---- verify
    probe = json.loads(run(["ffprobe", "-v", "error", "-show_entries",
                            "format=duration,size:stream=codec_name,width,height,r_frame_rate,pix_fmt",
                            "-of", "json", args.out]))
    v = [s for s in probe["streams"] if s["codec_name"] == "h264"][0]
    chk = run(["ffmpeg", "-hide_banner", "-i", args.out, "-af",
               f"loudnorm=I={args.lufs}:TP={args.tp}:print_format=json", "-f", "null", "-"])
    b2 = json.loads(re.search(r"\{.*\}", chk, re.S).group(0))
    print(f"\n{Path(args.out).name}")
    print(f"  {v['width']}x{v['height']} {v['r_frame_rate']} {v['pix_fmt']}  "
          f"{float(probe['format']['duration']):.3f}s  {float(probe['format']['size']) / 1e6:.1f} MB")
    print(f"  delivered: I={b2['input_i']} LUFS  TP={b2['input_tp']} dBTP")


if __name__ == "__main__":
    main()
