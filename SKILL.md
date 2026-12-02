---
name: rollup-signal-teaser
description: Turn one long interview take into a ~20 s cold-open teaser in the SIGNAL style — the payoff line ripped out and played first as a bone-paper title, then the take playing unbroken, then one decisive cut onto the answer, one typographic plate per sentence, a pull-quote card and an end card announcing the full conversation. Use when asked to make a teaser, trailer, cold open, clip or "viral cut" from a podcast/interview/conversation recording, or to restyle an existing cut into this look. Covers choosing the hook line, the do-not-chop-the-take rule, deriving every cue from the transcript, the paper/signal design system, dialogue cleanup, a ducked news-style music bed, verification gates and the delivery encode. Runs on Remotion (React, rendered frame by frame) and works in any agent harness.
---

# The Rollup — SIGNAL teaser

Turn one interview take into a **~20 second cold-open teaser**: the guest's best
sentence pulled out of context and played first as a title on bone paper, then
the take playing unbroken, one decisive cut onto the answer, one typographic
plate per sentence, a pull-quote card, and an end card announcing the full
conversation.

Built for **Remotion** (React + TypeScript, rendered frame by frame; template in
`templates/remotion/`) and driven by one `edit.json` plus the transcript. It is
harness-agnostic: every step is a shell command or a file.

Reference build: Mustafa Al-Bassam / Celestia Labs, 20.6 s, 1920×1080, 30 fps,
−15 LUFS. That film is the reason every number in `references/` exists.

---

## The one rule

**Do not chop a continuous take into pieces.**

A single dolly shot split into four segments with slightly different push-ins
produces jump cuts at near-identical framings, which read as a fault rather than
as an edit. The first build of the reference film did exactly this and had to be
rebuilt.

Instead: the first ~11 s play **unbroken**, and there is **exactly one cut** into
the conversation, landing on the answer. Framing is coverage — wide → tight. A
~28 % reframe is a cut; a 5 % reframe is a mistake.

Everything else in this skill is downstream of that.

## Setup

Check the toolchain before anything else:

```bash
python scripts/doctor.py
```

Needs: Node ≥ 22 and npm, ffmpeg + ffprobe, and Python 3.10+ with `numpy`.
Whisper is the one dependency the skill refuses to assume — see below.

## Where Whisper lives

`transcribe.py` needs **faster-whisper**, but it does not have to be installed in
this skill, or in the interpreter you happen to be running. The skill looks for a
Python that already has it, in this order:

1. `--python <exe>` on the call
2. `$WHISPER_PYTHON`
3. `./.venv` — **the folder you are working in** (the recommended place)
4. `<this skill>/.venv`
5. `../<sibling skill>/.venv` — other Rollup skills, if one has it
6. `python` / `python3` / `py` on PATH
7. the interpreter running the script

The first one that can `import faster_whisper` wins, and the script says which it
used. If the current interpreter lacks it, `transcribe.py` **re-runs itself under
the resolved one** — you do not have to activate anything.

```bash
python scripts/whisper_env.py                 # what does this machine have?
python scripts/transcribe.py --src t.mp4 --out transcript.json --python C:/py/python.exe
```

If nothing on the machine has it, the script stops and prints the two options
rather than a bare ImportError:

```bash
# point the skill at a Python you already use
set WHISPER_PYTHON=C:\path\to\python.exe          # PowerShell: $env:WHISPER_PYTHON = "..."

# ...or install it into the folder you are working in
cd <your project>
python -m venv .venv
.venv\Scripts\python.exe -m pip install -U faster-whisper
set WHISPER_PYTHON=%CD%\.venv\Scripts\python.exe
```

`setup.ps1` does exactly this and nothing else: it **first** looks for an existing
interpreter and, if it finds one, installs nothing; only if none exists does it
create `.venv` **in the current working folder** (not in the skill folder) and
install into it. On macOS/Linux the equivalent is
`python3 -m venv .venv && .venv/bin/python -m pip install -U faster-whisper`.

Do not install a second copy of Whisper because you did not look. Do not ask the
user to activate a venv the skill can locate and invoke itself.

## Pipeline

```bash
# 1. scaffold a project for this film
python scripts/scaffold.py --dest H:/work/acme-teaser \
    --edit examples/mustafa-celestia/edit.json --source H:/work/raw.mp4

cd H:/work/acme-teaser/remotion && npm install

# 2. word-level transcript  (cue frames are derived from this — not optional)
#    runs under whichever Python has faster-whisper; see "Where Whisper lives"
python <skill>/scripts/transcribe.py --src public/media/source.mp4 --out ../transcript.json

# 3. clean the dialogue  (pick windows from the transcript: a real pause, real speech)
ffmpeg -i public/media/source.mp4 -vn -ac 2 -ar 48000 ../dialogue48.wav
python <skill>/scripts/clean.py --in ../dialogue48.wav --out ../dialogue_clean.wav \
    --pause 2.36:2.96 --speech 3.00:5.70

# 4. derive the timeline — every frame number comes from here
python <skill>/scripts/edl.py --edit ../edit.json --transcript ../transcript.json \
    --out src/data/timeline.ts

# 5. RMS envelope for the bottom meter
python <skill>/scripts/envelope.py --wav ../dialogue_clean.wav --out src/data/audio.ts

# 6. score (base, then optionally with music)
python <skill>/scripts/score.py --resolved src/data/timeline.json \
    --dialogue ../dialogue_clean.wav --out public/media/score.wav
python <skill>/scripts/score.py --resolved src/data/timeline.json \
    --dialogue ../dialogue_clean.wav --out public/media/score.wav \
    --mode music --music ../cue.mp3

# 7. render, then master
npx remotion render src/index.ts Signal out/master_raw.mp4 --crf=15
python <skill>/scripts/deliver.py --render out/master_raw.mp4 \
    --score public/media/score.wav --out "Acme Teaser 1080p.mp4"
```

**Nobody types a frame number.** Segment boundaries are given in *source* seconds
in `edit.json`; every cue, plate window, card landing and end card is derived from
them plus the word timings. Re-time a cut and the whole graphic layer moves with
it. `edl.py` writes `timeline.json` next to the generated TS so the audio scripts
never have to parse TypeScript.

## edit.json

```jsonc
{
  "fps": 30,
  "source": "media/source.mp4",
  "handle": "@therollupco",
  "identity": {
    "name": "Mustafa Al-Bassam",
    "role": "Co-founder & CEO, Celestia Labs",   // verify this — see Traps
    "company": "Celestia Labs",
    "announcement": "Full conversation coming soon"
  },
  "coldOpen": {
    "src": [12.98, 15.06],          // the borrowed line, in SOURCE seconds
    "lede": "a relationship between", // set small, italic, on its own cues
    "hero": "TECHNOLOGY",             // the large type
    "and": "and",
    "power": "POWER",                 // this one gets the red treatment
    "meta": "Celestia Labs",
    "attribution": "Mustafa Al-Bassam — Celestia Labs",
    "leadInFrames": 2,                // silence before the borrowed line starts
    "holdFrames": 4                   // tail after it ends
  },
  "segments": [                       // the take, in order. Keep it to ONE.
    { "id": "take",  "src": [0.0, 10.93] },
    { "id": "quote", "src": [12.16, 15.66] }
  ],
  "plates": [                         // one per sentence, source-time windows
    { "src": [0.0, 2.3], "label": "The Question",
      "lines": ["What is your name", "and what is your company?"],
      "tone": "bone", "size": 74 },
    { "src": [3.4, 5.9], "identity": true },
    { "src": [12.16, 15.06], "label": "The Answer",
      "lines": ["Probably like a relationship", "between technology", "and power."],
      "tone": "ink", "size": 88 }
  ],
  "card": {                           // the pull-quote card
    "lines": ["a relationship between", "technology and power."],
    "accent": ["technology", "power"],  // printed red
    "size": 104,
    "attributionTop": 726
  },
  "cardFrames": 39,
  "outroFrames": 79
}
```

`edl.py` **refuses** the file if plates overlap, fall outside a segment, run past
the film, or if a cold-open word cannot be found in the transcript inside the
borrowed window. Those are the errors that otherwise ship silently as a blank
frame.

See `examples/mustafa-celestia/` for the complete, working config — it
reproduces the reference film frame for frame.

## Design at a glance

Two grounds alternate: **PAPER** (bone `#EFE9DE`, ink type, Instrument Serif —
reads as print) and **SIGNAL** (ink, bone type, red `#E8330F`). One accent only.

Copy goes on **plates** — solid blocks that hug their own text, entered by a
left-to-right wipe, exited by a wipe to the right, one sentence at a time. The
earlier full-width bands were rejected: mostly empty area, and they read as bars.

**Legibility floor 28 px.** Nothing on screen is smaller. Plates run 70–104 px.

Full tokens, type scale, motion timings and the rejected ideas:
`references/design-system.md`.

## The edit

Choosing the hook line, the cold-open construction, why the take stays
continuous, dead-air deletion, one-plate-per-sentence, and what to check in
preview stills: `references/edit-playbook.md`.

## Audio

Dialogue cleanup is **measured, not assumed** — on the reference take a denoiser
and a compressor both made it worse. The music bed is played **flat** at a fixed
reference and ducked under speech; fading a bed in over the build makes it
inaudible until the drop. Delivery converts colour range and applies a single
linear loudness move.

Full measurements and the mistakes behind them: `references/audio.md`.

## Verification

Do this before delivering, and do not eyeball the result instead.

```bash
# stills are cheap; a render is not
npx remotion still src/index.ts Signal out/check.png --frame=300
```

1. **Every plate** — fits, large enough at phone scale, covers nothing it must not.
2. **Two frames either side of every cut** — a jump cut is obvious here and
   invisible in a contact sheet.
3. **The end card** assembles inside its window. At 79 frames (~2.6 s) a slow
   stagger leaves about one second to read three lines.
4. **`deliver.py`'s printed spec** — `yuv420p`, bt709, the loudness target, and a
   clean full decode.

## Traps

* **A jump cut at a near-identical framing always reads as a fault.** Commit to a
  real reframe or do not cut.
* **`translateX` in pixels opens a black edge.** Express pans as a fraction of the
  scale's overflow (`xAnchor`), or the picture parts company with the frame the
  moment the zoom is shallow.
* **A tall top scrim shows as a band** on flat wall. Keep it ~150 px, behind the
  lockup only.
* **Never let the sidechain touch the mix.** Duck the music bus; ducking the whole
  buffer quietly attenuates the voice and does nothing for the music.
* **A music bed faded in over the build is inaudible.** Play it flat.
* **Remotion renders full-range frames.** Copying the stream ships `yuvj420p`;
  convert to `yuv420p` bt709 at delivery.
* **Verify a job title before printing it.** A wrong title is the most visible
  defect this deliverable can carry. Check the company's own site or press
  release — not a guess, and not the model's memory. (The reference build needed
  exactly this check: the name and title were confirmed against Celestia's own
  author bio before going on screen.)
* **Vertical is not wired up.** This template is 16:9 only, by design. A 9:16 cut
  needs the crop to follow the subject and the plates to reflow — treat it as a
  new layout, not a resize.

## Files

```
SKILL.md
setup.ps1                     find existing Whisper, else install into the CWD (Windows)
scripts/doctor.py             toolchain check with exact fixes
scripts/scaffold.py           create a project from templates/ + assets/
scripts/transcribe.py         word-level timings (finds its own Whisper)
scripts/whisper_env.py        locate an interpreter that has faster-whisper
scripts/edl.py                edit.json + transcript -> timeline.ts (+ .json)
scripts/clean.py              dialogue cleanup, measured, latency-trimmed
scripts/envelope.py           dialogue RMS -> data/audio.ts
scripts/score.py              one mastered track: dialogue + sfx + ducked music
scripts/deliver.py            range conversion + loudness + verify
references/design-system.md   palette, type, plate geometry, motion, rejects
references/edit-playbook.md   how to build the edit
references/audio.md           cleanup evidence, music, delivery
assets/fonts/                 Instrument Serif + Inter Tight (OFL)
assets/logo/                  rollup-logo.png (white) + rollup-logo-ink.png (derived)
assets/tex/grain.png          film grain tile
assets/sfx/                   synthesised impact / whoosh / riser / tick
templates/remotion/           the film: theme, atoms, scenes, Film
examples/mustafa-celestia/    the reference config + its transcript
```
