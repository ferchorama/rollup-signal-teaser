"""
transcribe.py — word-level timings for the take.

    python scripts/transcribe.py --src take.mp4 --out transcript.json
    python scripts/transcribe.py --src take.mp4 --out transcript.json --python path/to/python.exe

Emits the schema edl.py consumes. Word timings are not optional here: every cue
frame in the film is derived from them, so a cue-level transcript cannot drive
this edit.

**Whisper location.** This script does not assume it is running under an
interpreter that has faster-whisper. If it is not, it asks `whisper_env.py` to
find one — your `--python`, `$WHISPER_PYTHON`, `./.venv`, the skill's venv, a
sibling skill's venv, or whatever is on PATH — and re-runs itself under it. If
nothing has it, it prints the two ways to fix that and exits without
transcribing anything.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from whisper_env import install_hint, resolve  # noqa: E402

REEXEC = "ROLLUP_WHISPER_REEXEC"


def have_whisper() -> bool:
    try:
        import faster_whisper  # noqa: F401

        return True
    except Exception:
        return False


def reexec_under_whisper(explicit: str | None) -> None:
    """Hand off to an interpreter that has faster-whisper, once."""
    if os.environ.get(REEXEC) == "1":
        return
    exe, how, tried = resolve(explicit)
    if not exe:
        print("transcribe: no Python with faster-whisper was found. Checked:", file=sys.stderr)
        for cand, status in tried:
            print(f"  {cand}\n      {status}", file=sys.stderr)
        print("\n  Point the skill at one you already have:", file=sys.stderr)
        print("    --python C:\\path\\to\\python.exe      (or set WHISPER_PYTHON)", file=sys.stderr)
        print("\n  …or install it into the folder you are working in:", file=sys.stderr)
        print(install_hint(), file=sys.stderr)
        raise SystemExit(3)

    if os.path.normcase(os.path.abspath(exe)) == os.path.normcase(os.path.abspath(sys.executable)):
        return  # resolved to us and we still cannot import it

    print(f"transcribe: using {exe}  ({how})", file=sys.stderr)
    env = dict(os.environ, **{REEXEC: "1"})
    r = subprocess.run([exe, str(Path(__file__).resolve())] + sys.argv[1:], env=env)
    raise SystemExit(r.returncode)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True, help="video or audio file")
    ap.add_argument("--out", required=True)
    ap.add_argument("--model", default="small.en")
    ap.add_argument("--device", default="auto", choices=["auto", "cuda", "cpu"])
    ap.add_argument("--python", help="interpreter that already has faster-whisper")
    args = ap.parse_args()

    if not have_whisper():
        reexec_under_whisper(args.python)
        # if we are still here, give up cleanly rather than a bare ImportError
        raise SystemExit("transcribe: faster-whisper is not importable here — see the messages above")

    from faster_whisper import WhisperModel

    device, compute = args.device, "float16"
    if device == "auto":
        try:
            import torch

            device = "cuda" if torch.cuda.is_available() else "cpu"
        except Exception:
            device = "cpu"
    if device == "cpu":
        compute = "int8"

    model = WhisperModel(args.model, device=device, compute_type=compute)
    segments, info = model.transcribe(
        args.src,
        beam_size=5,
        word_timestamps=True,
        vad_filter=True,
        vad_parameters={"min_silence_duration_ms": 250},
        condition_on_previous_text=False,
    )

    out = {"language": info.language, "duration": round(info.duration, 3), "segments": []}
    for s in segments:
        out["segments"].append(
            {
                "id": s.id,
                "start": round(s.start, 3),
                "end": round(s.end, 3),
                "text": s.text.strip(),
                "words": [
                    {"w": w.word, "start": round(w.start, 3), "end": round(w.end, 3),
                     "prob": round(w.probability, 3)}
                    for w in (s.words or [])
                ],
            }
        )

    Path(args.out).write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    n = sum(len(s["words"]) for s in out["segments"])
    print(f"transcribe: {info.language}  {info.duration:.2f}s  "
          f"{len(out['segments'])} segments  {n} words  ({device})")
    for s in out["segments"]:
        print(f"  [{s['start']:6.2f} -> {s['end']:6.2f}] {s['text']}")
    print(f"transcribe: wrote {args.out}")


if __name__ == "__main__":
    main()
