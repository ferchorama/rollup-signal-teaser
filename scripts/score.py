"""
score.py — one mastered audio track for the whole film.

    python scripts/score.py --resolved src/data/timeline.json \
        --dialogue dialogue_clean.wav --out remotion/public/media/score.wav

    # with a music bed
    python scripts/score.py ... --music cue.mp3 --mode music

Why one file rather than many Remotion <Audio> tracks: every sample position is
exact, every edit gets an edge fade (no clicks), the music can be ducked from
the dialogue envelope, and the result is a single loudness pass at delivery.

The music bed is normalised to a fixed RMS first, then placed at a flat level
and ducked under speech. Fading a bed in over the whole build is tempting and
wrong — it makes the music inaudible until the drop, which is exactly the note
this pipeline was built to avoid.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

SR = 48000
SKILL = Path(__file__).resolve().parent.parent
SFX = SKILL / "assets" / "sfx"

sys.path.insert(0, str(SKILL / "scripts"))
from music import resolve as resolve_music  # noqa: E402  (cue name -> path)

# mix constants — tuned on the reference film
MUSIC_REF_DB = -20.5   # dBFS RMS for the music body
DUCK = 0.30            # up to -3.1 dB under speech
PEAK_TARGET_DB = -1.6


def decode(path: str | Path, channels: int = 2):
    import numpy as np

    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le", "-ac", str(channels),
         "-ar", str(SR), "-"],
        capture_output=True, check=True,
    ).stdout
    x = np.frombuffer(raw, dtype=np.float32).astype(float)
    return x.reshape(-1, channels) if channels > 1 else x


def check_length(cue, need: int, cue_path: str | Path) -> list[str]:
    """Warn when the chosen cue cannot cover the film.

    The supplied cues are all *builds*: they start restrained, climb, and end on a hard
    cut at their peak. Looping one is therefore wrong, not merely imperfect - the repeat
    restarts at -13 dB and the film sags right where it should be loudest. Rather than
    "fix" that by crossfading, say so and let the caller pick a longer cue or supply one.
    The hull is used anyway so a score is still produced, but the note is loud.
    """
    if need <= len(cue):
        return []
    have, want = len(cue) / SR, need / SR
    return [
        f"cue is {have:.1f}s but the film is {want:.1f}s",
        "these cues build and then stop; repeating one restarts it quietly and will "
        "collapse the ending - pick a longer cue (see scripts/music.py --list) or pass "
        "your own file",
        "using the cue once and holding silence for the remainder",
    ]


def main() -> None:
    import numpy as np

    ap = argparse.ArgumentParser()
    ap.add_argument("--resolved", required=True, help="the JSON edl.py wrote next to timeline.ts")
    ap.add_argument("--dialogue", required=True, help="cleaned dialogue, 48 kHz stereo")
    ap.add_argument("--out", required=True)
    ap.add_argument("--music")
    ap.add_argument("--mode", default="base", choices=["base", "music"])
    ap.add_argument("--no-sfx", action="store_true")
    args = ap.parse_args()

    R = json.loads(Path(args.resolved).read_text(encoding="utf-8"))
    fps = R["fps"]
    N = int(round(R["total_frames"] / fps * SR))
    segs = R["segments"]
    hook = R["hook"]

    dlg_src = decode(args.dialogue)
    buf = np.zeros((N, 2))

    def place(src_sec: float, out_frame: int, dur_frames: int, fi_ms=4.0, fo_ms=4.0):
        a = int(round(src_sec * SR))
        ln = int(round(dur_frames / fps * SR))
        seg = dlg_src[a:a + ln].copy()
        if len(seg) < ln:
            seg = np.vstack([seg, np.zeros((ln - len(seg), 2))])
        fi = max(int(fi_ms / 1000 * SR), 1)
        fo = max(int(fo_ms / 1000 * SR), 1)
        seg[:fi] *= np.linspace(0, 1, fi)[:, None]
        seg[-fo:] *= np.linspace(1, 0, fo)[:, None]
        o = int(round(out_frame / fps * SR))
        end = min(o + ln, N)
        buf[o:end] += seg[:end - o]

    # ---- dialogue: the cold open borrows the payoff line, then the take runs
    place(hook["src"][0], hook["lead"], hook["cut"] - hook["lead"], 3.0, 75.0)
    for sid, s in segs.items():
        if "src" not in s:
            continue
        place(s["src"], s["from"], s["to"] - s["from"], 6.0, 5.0)

    dlg = buf.copy()
    print(f"dialogue bed rms {20 * np.log10(max(np.sqrt(np.mean(dlg ** 2)), 1e-9)):.1f} dBFS")

    # ---- sfx
    def hit(name: str, frame: float, gain_db: float):
        p = SFX / name
        if not p.exists():
            return
        s = decode(p)
        g = 10 ** (gain_db / 20)
        o = int(round(frame / fps * SR))
        if o < 0:
            s = s[-o:]; o = 0
        end = min(o + len(s), N)
        if end > o:
            buf[o:end] += s[:end - o] * g

    if not args.no_sfx:
        first_seg = min((s["from"] for s in segs.values() if "src" in s), default=None)
        hit("impact.wav", 0, -14.0)
        for w in hook["words"]:
            hit("tick.wav", w["at"], -26.0)
        hit("tick.wav", hook["power"], -20.0)
        hit("impact.wav", hook["power"], -20.5)
        hit("whoosh.wav", hook["power"] + 1, -18.0)
        if first_seg is not None:
            hit("whoosh.wav", hook["cut"] - 10, -20.0)
        hit("whoosh.wav", segs["quote"]["from"] - 8, -22.0)
        hit("riser.wav", segs["quote"]["from"] - int(1.55 * fps), -20.0)
        hit("impact.wav", segs["quote"]["from"], -17.0)
        hit("whoosh.wav", segs["card"]["from"] - 8, -18.0)
        hit("impact.wav", segs["card"]["from"], -12.5)
        hit("tick.wav", segs["card"]["from"] + 3, -25.0)
        hit("whoosh.wav", segs["outro"]["from"] - 8, -20.0)
        hit("impact.wav", segs["outro"]["from"], -16.0)

    # ---- music
    if args.mode == "music":
        if not args.music:
            raise SystemExit("score: --mode music needs --music")
        cue = decode(resolve_music(args.music))
        for note in check_length(cue, N, args.music):
            print(f"music: {note}")
        music = np.zeros((N, 2))
        ln = min(len(cue), N)
        # reference level = the cue's body, skipping any fade-in. Capped at 18 s so a long
        # cue is matched on its steady state rather than on a late build.
        body = cue[int(1.0 * SR):int(min(18.0, ln / SR) * SR)]
        rms = float(np.sqrt(np.mean(body ** 2))) or 1e-9
        cue = cue[:ln] * (10 ** (MUSIC_REF_DB / 20) / rms)

        t = np.arange(ln) / SR
        drop = segs["quote"]["from"] / fps
        card = segs["card"]["from"] / fps
        outro = segs["outro"]["from"] / fps
        g = np.zeros(ln)
        g += np.where(t >= drop, 1.8, 0.0)
        g -= np.where(t >= card, 2.5, 0.0)
        g -= np.where(t >= outro, 2.0, 0.0)
        cue *= (10 ** (g / 20))[:, None]
        fi = int(0.15 * SR)
        cue[:fi] *= np.linspace(0, 1, fi)[:, None]
        music[:ln] = cue

        # sidechain, on the music bus only — never on the voice
        win = int(0.005 * SR)
        nb = len(dlg) // win
        env = np.array([np.sqrt(np.mean(dlg[i * win:(i + 1) * win] ** 2)) for i in range(nb)])
        env = np.concatenate([env, np.zeros(len(buf) // win - nb)])
        sm = np.zeros_like(env); prev = 0.0
        for i, v in enumerate(env):
            prev = prev + (v - prev) * (0.30 if v > prev else 0.02)
            sm[i] = prev
        duck = np.clip(sm / (np.percentile(sm, 97) or 1e-9), 0, 1) ** 0.85
        full = np.repeat(duck, win)[:len(buf)]
        if len(full) < len(buf):
            full = np.pad(full, (0, len(buf) - len(full)))
        music *= (1.0 - DUCK * full)[:, None]
        print(f"music: ref {MUSIC_REF_DB} dBFS rms, duck max {20 * np.log10(1 - DUCK):.1f} dB")
        buf += music

        stem = Path(args.out).with_name("music-stem.wav")
        write(stem, music)
        print(f"music stem -> {stem}")

    # ---- master: transparent knee below -3 dB, then a fixed peak
    a = np.abs(buf)
    knee = 10 ** (-3.0 / 20)
    buf = np.sign(buf) * np.where(a < knee, a, knee + (1 - knee) * np.tanh((a - knee) / (1 - knee)))
    buf *= (10 ** (PEAK_TARGET_DB / 20)) / max(np.abs(buf).max(), 1e-9)
    write(Path(args.out), np.clip(buf, -1, 1))
    print(f"wrote {args.out}  {N / SR:.4f}s  peak {PEAK_TARGET_DB} dBFS")


def write(path: Path, x) -> None:
    import wave

    import numpy as np

    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())


if __name__ == "__main__":
    main()
