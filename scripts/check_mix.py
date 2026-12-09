"""
check_mix.py — prove the dialogue survives the mix, with numbers and a second listener.

    python scripts/check_mix.py --resolved src/data/timeline.json \
        --transcript ../transcript.json --score public/media/score.wav \
        --stem public/media/music-stem.wav

Two gates, run on the SCORE (cheap) before muxing, and again on the delivered file
if you like (pass the .mp4 as --score; the balance table then needs --stem off):

1. Balance per section — voice vs music RMS. Voice is score minus the music stem.
   The music should sit UNDER the voice wherever someone is talking. Fails when the
   gap is under --min-gap dB in a section that has dialogue.
2. ASR recall — Whisper re-transcribes the mixed score, and every word the edit
   should contain (taken from the source transcript inside each placement's window)
   is looked for, in order. Fails under --min-recall. This is the listener who is not
   you or me: on the Sergey Nazarov build a mix that "sounded fine" came back as
   "much more like them to try and find" for "much more likely on the TradFi side".

   Whisper hallucinates on music-only tails ("thanks for watching" over the end card).
   Extra heard words do not lower recall; read the `missed:` line, not the `heard:` tail.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

SR = 48000
HERE = Path(__file__).resolve().parent


def decode(p: str):
    import numpy as np

    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-f", "f32le", "-ac", "1",
                          "-ar", str(SR), "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).astype(float)


def norm(w: str) -> str:
    return "".join(c for c in w.lower() if c.isalnum())


def main() -> None:
    import numpy as np

    ap = argparse.ArgumentParser()
    ap.add_argument("--resolved", required=True)
    ap.add_argument("--transcript", required=True, help="the source transcript edl.py used")
    ap.add_argument("--score", required=True, help="score.wav, or the delivered .mp4")
    ap.add_argument("--stem", help="music-stem.wav from score.py (enables the balance table)")
    ap.add_argument("--min-gap", type=float, default=10.0)
    ap.add_argument("--min-recall", type=float, default=0.9)
    ap.add_argument("--model", default="medium.en")
    args = ap.parse_args()

    R = json.loads(Path(args.resolved).read_text(encoding="utf-8"))
    fps = R["fps"]
    segs = R["segments"]
    hook = R["hook"]
    bad = []

    # ---------------- 1. balance
    if args.stem:
        full = decode(args.score)
        m = decode(args.stem)[:len(full)]
        voice = full - m
        sections = {"cold open": (0, hook["cut"]), "card": (segs["card"]["from"], segs["card"]["to"]),
                    "outro": (segs["outro"]["from"], segs["outro"]["to"])}
        for sid, s in segs.items():
            if "src" in s:
                sections[sid] = (s["from"], s["to"])
        print(f"{'section':10s} {'voice':>7s} {'music':>7s} {'gap':>6s}")
        for name, (a, b) in sorted(sections.items(), key=lambda kv: kv[1][0]):
            if b <= a:
                continue   # e.g. no pull-quote card
            sl = slice(int(a / fps * SR), int(b / fps * SR))
            rv = 20 * np.log10(np.sqrt(np.mean(voice[sl] ** 2)) + 1e-9)
            rm = 20 * np.log10(np.sqrt(np.mean(m[sl] ** 2)) + 1e-9)
            talking = name not in ("card", "outro")
            flag = ""
            if talking and rv - rm < args.min_gap:
                flag = f"  <- music within {args.min_gap} dB of the voice"
                bad.append(f"{name}: voice only {rv - rm:+.1f} dB over music")
            print(f"{name:10s} {rv:7.1f} {rm:7.1f} {rv - rm:+6.1f}{flag}")

    # ---------------- 2. ASR recall
    src = json.loads(Path(args.transcript).read_text(encoding="utf-8"))
    words = [(float(w["start"]), float(w.get("end", w["start"])), w.get("w") or w.get("word"))
             for s in src["segments"] for w in s["words"]]
    windows = [tuple(hook["src"])]
    for s in segs.values():
        if "src" in s:
            windows.append((s["src"], s["src"] + (s["to"] - s["from"]) / fps))
    expected = []
    for a, b in windows:
        # a word counts if most of it is inside the window (Whisper pads starts)
        expected += [norm(w) for t, e, w in words if min(e, b) - max(t, a) > 0.5 * min(e - t, 0.4)
                     and norm(w)]

    out = Path(args.score).with_suffix(".asr.json")
    r = subprocess.run([sys.executable, str(HERE / "transcribe.py"), "--src", args.score,
                        "--out", str(out), "--model", args.model], capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit("check_mix: transcribe failed\n" + r.stderr[-2000:])
    got = [norm(w["w"]) for s in json.loads(out.read_text(encoding="utf-8"))["segments"]
           for w in s["words"] if norm(w["w"])]

    # in-order recall: walk the expected words through the heard words (LCS)
    n, k = len(expected), len(got)
    L = [[0] * (k + 1) for _ in range(n + 1)]
    for i in range(n - 1, -1, -1):
        for j in range(k - 1, -1, -1):
            L[i][j] = L[i + 1][j + 1] + 1 if expected[i] == got[j] else max(L[i + 1][j], L[i][j + 1])
    i = j = 0
    missing = []
    while i < n and j < k:
        if expected[i] == got[j]:
            i += 1; j += 1
        elif L[i + 1][j] >= L[i][j + 1]:
            missing.append(expected[i]); i += 1
        else:
            j += 1
    missing += expected[i:]
    recall = L[0][0] / max(n, 1)
    print(f"\nASR recall {recall:.0%}  ({L[0][0]}/{n} expected words heard in order)")
    print("heard: " + " ".join(got))
    if missing:
        print("missed: " + " ".join(missing))
    if recall < args.min_recall:
        bad.append(f"ASR recall {recall:.0%} under {args.min_recall:.0%}")

    if bad:
        print("\ncheck_mix: FAIL\n  - " + "\n  - ".join(bad))
        raise SystemExit(2)
    print("\ncheck_mix: PASS")


if __name__ == "__main__":
    main()
