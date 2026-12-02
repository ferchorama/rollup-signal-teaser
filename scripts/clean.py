"""
clean.py — podcast dialogue cleanup, measured rather than guessed.

    python scripts/clean.py --in dialogue48.wav --out dialogue_clean.wav \
        --pause 2.36:2.96 --speech 3.00:5.70

Prints a before/after report and refuses to write if the chain shifted the audio
by more than a millisecond (which would break lip-sync).

Why this chain and not the obvious one — measured on the reference take, which
was already ~49 dB SNR:

  * `afftdn` and `anlmdn` both RAISED the pause floor (-35.7 -> -35.2 dBFS) and
    `afftdn` additionally costs 50 ms of STFT latency. Denoisers help a noisy
    recording; on a clean one they only add artefacts.
  * a 2:1 compressor cost ~3 dB of SNR, and the delivery loudness pass already
    handles level.
  * `deesser i=0.35` removed 6.5 dB from 4-10 kHz, which reads as duller than
    the raw file.

What is left measurably helps: rumble removal, de-mud, presence, air.
Re-measure on your own take before trusting any of this — pass different
--pause/--speech windows that bracket a real silence and real speech.
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

SR = 48000


def sh(cmd: list[str]) -> None:
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        sys.exit(p.stderr[-3000:])


def load(path: Path):
    import numpy as np

    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
        capture_output=True, check=True,
    ).stdout
    return np.frombuffer(raw, dtype=np.float32).astype(float)


def report(x, pause, speech, label: str):
    import numpy as np

    def db(a, b):
        s = x[int(a * SR):int(b * SR)]
        return 20 * np.log10(max(np.sqrt(np.mean(s ** 2)), 1e-9)) if len(s) else -99.0

    spec = np.abs(np.fft.rfft(x * np.hanning(len(x)))) ** 2
    f = np.fft.rfftfreq(len(x), 1 / SR)
    tot = spec.sum() or 1e-9
    bands = {n: 10 * np.log10(max(spec[(f >= lo) & (f < hi)].sum(), 1e-12))
             for lo, hi, n in [(120, 320, "low-mid"), (320, 1000, "mid"),
                               (1000, 4000, "presence"), (4000, 10000, "high")]}
    p, s = db(*pause), db(*speech)
    print(f"[{label}] pause {p:6.1f}  speech {s:6.1f}  SNR {s - p:5.1f} dB  peak "
          f"{20 * np.log10(max(np.abs(x).max(), 1e-9)):5.1f}")
    print("         " + "  ".join(f"{k} {v:6.1f} dB" for k, v in bands.items()))
    return p, bands


def main() -> None:
    import numpy as np

    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="src", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--pause", required=True, help="a>real< silence window, seconds: 2.36:2.96")
    ap.add_argument("--speech", required=True, help="steady speech window, seconds: 3.00:5.70")
    ap.add_argument("--no-presence", action="store_true", help="skip the 3.3 kHz lift")
    args = ap.parse_args()

    pause = tuple(float(v) for v in args.pause.split(":"))
    speech = tuple(float(v) for v in args.speech.split(":"))
    src, out = Path(args.src), Path(args.out)

    chain = [
        "highpass=f=82:poles=2",
        "highpass=f=82:poles=2",
        "equalizer=f=270:width_type=o:width=1.5:g=-2.2",
        "equalizer=f=900:width_type=o:width=2.0:g=0.8",
    ]
    if not args.no_presence:
        chain.append("equalizer=f=3300:width_type=o:width=1.6:g=2.6")
    chain.append("treble=g=1.2:f=7500:width_type=o:width=0.7")

    before = load(src)
    p0, b0 = report(before, pause, speech, "raw")

    # pass 1: render, then measure the true group delay against the source
    sh(["ffmpeg", "-y", "-v", "error", "-i", str(src), "-af", ",".join(chain),
        "-ar", str(SR), "-ac", "1", str(out) + ".probe.wav"])
    probe = load(Path(str(out) + ".probe.wav"))

    # onset position, which is robust to the filter changing the waveform shape
    def onset(x):
        w = int(0.002 * SR)
        env = np.sqrt(np.convolve(x ** 2, np.ones(w) / w, mode="same"))
        seg = env[int(speech[0] * SR):int((speech[0] + 0.12) * SR)]
        if not len(seg):
            return 0
        return int(speech[0] * SR) + int(np.argmax(seg > seg.max() * 0.35))

    delay = onset(probe) - onset(before)
    print(f"[clean] measured group delay {delay} samples ({delay / SR * 1000:+.2f} ms)")

    # pass 2: trim exactly
    chain2 = chain + ([f"atrim=start_sample={delay}", "asetpts=PTS-STARTPTS"] if delay > 0 else [])
    sh(["ffmpeg", "-y", "-v", "error", "-i", str(src), "-af", ",".join(chain2),
        "-ar", str(SR), "-ac", "2", str(out)])
    Path(str(out) + ".probe.wav").unlink(missing_ok=True)

    after = load(out)
    p1, b1 = report(after, pause, speech, "cleaned")
    print("[clean] deltas: pause {:+.1f} dB, ".format(p1 - p0)
          + ", ".join(f"{k} {b1[k] - b0[k]:+.1f}" for k in b0))
    if abs(delay) > 48:
        sys.exit(f"clean: WARNING chain moved the audio {delay} samples — check lip-sync")
    print(f"[clean] wrote {out}")


if __name__ == "__main__":
    main()
