---
name: rollup-signal-teaser
description: Turn an interview (one take or a full episode) into a ~20-35 s cold-open teaser in the SIGNAL style — the payoff line ripped out and played once as a bone-paper title, then the guest's hook passage unbroken, a host segment, the guest's closer, one typographic plate per sentence in a copy column that never covers a person, and an end card announcing the full conversation. No line plays twice. Use when asked to make a teaser, trailer, cold open, clip or "viral cut" from a podcast/interview/conversation recording, or to restyle an existing cut into this look. Covers choosing the hook line, the do-not-chop-the-take rule, deriving every cue from the transcript, the paper/signal design system, dialogue cleanup, a ducked news-style music bed, verification gates and the delivery encode. Runs on Remotion (React, rendered frame by frame) and works in any agent harness.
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

Second build: Sergey Nazarov / Chainlink, 25.3 s, cut from a **30-minute
live-stream episode** (remote guest, split-screen/solo switching, burned-in lower
third and sponsor ticker). It is the reason for `selects.py`, the `frame` field,
speech level-matching, the music floor and `check_mix.py`. Config in
`examples/sergey-chainlink/`.

---

## Where your files go

Never inside this skill's folder. Pick the project folder in this order:
1. **A folder the user names** for this job: use it.
2. **Otherwise `teaser_root`** in `~/.rollup-local.json`, the one per-machine settings file every Rollup
   skill reads (also `ROLLUP_TEASER_ROOT` as an environment variable).
3. **Still unknown:** ask the user once where SIGNAL teasers should live, then save the answer so no
   later session asks again:
   `python -c "import json,os,sys;p=os.path.expanduser('~/.rollup-local.json');d=json.load(open(p)) if os.path.exists(p) else {};d['teaser_root']=sys.argv[1];json.dump(d,open(p,'w'),indent=2)" "<their folder>"`

Inside it, one folder per guest: `<teaser root>/<Guest> Signal Teaser/` holding `edit.json`,
`transcript.json`, `selects/`, `remotion/` and every delivered cut beside them, named
`<Guest> SIGNAL Teaser vN 1080p.mp4`. A new cut is always a new, higher `vN`; never overwrite or
delete an earlier one (the user prunes). Pass that folder as `scaffold.py --dest`.
Venvs, model caches and toolchains go in the project folder too, never in the skill or the user profile.
Say the folder you used in your reply.

## The one rule

**Do not chop a continuous take into pieces.**

A single dolly shot split into four segments with slightly different push-ins
produces jump cuts at near-identical framings, which read as a fault rather than
as an edit. The first build of the reference film did exactly this and had to be
rebuilt.

Instead: the first ~11 s play **unbroken**, and there is **exactly one cut** into
the conversation, landing on the answer — *within one shot*. What the rule
protects is "never cut a person to a near-identical framing of the same person",
so `edl.py` enforces exactly that: adjacent segments with the same `shot` must
differ ≥ 1.20× in scale (the reference cut is 1.22×); a cut to a **different person or layout** is free.

**No line plays twice.** "This is a teaser" — the user rejected v3 because the
cold-open line came back as the final answer *and* again on the pull-quote card.
The payoff is spent once, as the opening title; the room segments are all *new*
passages, and the pull-quote card is off (`cardFrames` defaults to 0). `edl.py`
refuses any two of {cold open, segments} that share source time. (The reference
film's double-hit predates this and opts back in with `"allowRepeat": true`.)
So the closer must be a second strong line — on the Sergey build, "a lot of
places in the TradFi world will look unreliable, consistently unreliable,
repeatedly unreliable" after the cold open's "the failure is much more likely on
the TradFi side".

**Put the host between two guest segments.** The user asks for a host segment in
these teasers ("you have to include a Robbie segment"). Placed between the guest's
hook and the guest's answer, it also removes the same-person cut, so the answer
can be framed comfortably instead of pushed to a 1.9× face crop (the v2 note:
"you zoom too much on Sergey's face"). Sergey build v4: cold-open thesis → guest
hypothetical → host's real-world proof → guest closer → end card. Shipped v10 swaps
the host beat for a framing-clean, sync-clean line: thesis → guest hypothetical →
host's verdict ("an overreaction… a misunderstanding in the long run") → guest
closer → end card.

**The take is a hook, never a greeting.** "We've got X here, the founder of Y" is
context, not a reason to stop scrolling (user note on the Sergey build). Rank the
episode's moments first — see `references/edit-playbook.md` § Step 1 — and take the
take from the most gripping guest passage: concrete, second-person, building.

**Graphics never cover a person.** The default `layout: column` puts the picture
in a box on the right and the copy in its own ink column; a plate cannot reach the
picture, by geometry (`edl.py` asserts it). `layout: full` (plates over the
picture) exists only to reproduce the reference film.

**The music is a bed, not a co-star.** It sits ~12 dB under the voice wherever
anyone talks (`score.py` enforces the floor; `check_mix.py` gates at 10 dB). The
first Sergey build sat 3-5 dB under and was "so loud you can barely hear them". Framing is coverage — wide → tight. A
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
python scripts/transcribe.py --src t.mp4 --out transcript.json --python path/to/python.exe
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

**Setup on any machine:** `setup.ps1` (Windows) or `bash setup.sh` (macOS, Linux,
Git Bash), run from the folder you are working in. Both check node/npm/ffmpeg,
**first** look for an existing Whisper and reuse it, then create `.venv` **in the
current working folder** (not in the skill folder) with `requirements.txt`: numpy,
faster-whisper (skipped if one was found), `opencv-python-headless` for
`framing_scan.py` and `auto-editor` for `deadair.py`. They finish by running
`doctor.py`. Run the skill's scripts with that venv's Python. Nothing in the skill
names a path on any particular computer.

Do not install a second copy of Whisper because you did not look. Do not ask the
user to activate a venv the skill can locate and invoke itself.

## Pipeline

**Long source (a full episode)?** Read the SRT as the reading copy, pick the take
and the answer, then cut only those windows — do not copy gigabytes into
`public/` or Whisper a whole hour:

```bash
python <skill>/scripts/selects.py --src "Episode.mp4" --out work/acme-teaser/selects \
    --window 0:02:0:17 --window 6:51:7:09      # ~1-2 s of air either side
# -> selects.mp4 (source resolution), selects.wav (lossless), selects.json (time map)
# scaffold with --source selects/selects.mp4; every time in edit.json is then SELECTS
# seconds; scaffold copies selects.wav to dialogue48.wav (skip the ffmpeg step 3a)
```

```bash
# before choosing the host (or guest) take: where can they be framed?
python <skill>/scripts/framing_scan.py --src "Episode.mp4" --range 589:714 \
    [--region 0 0.03 0.49 0.78]                 # a split-screen tile
```

```bash
# 1. scaffold a project for this film
python scripts/scaffold.py --dest work/acme-teaser \
    --edit examples/mustafa-celestia/edit.json --source raw.mp4

cd work/acme-teaser/remotion && npm install

# 2. word-level transcript  (cue frames are derived from this — not optional)
#    runs under whichever Python has faster-whisper; see "Where Whisper lives"
python <skill>/scripts/transcribe.py --src public/media/source.mp4 --out ../transcript.json

# 2b. (on request) remove dead air inside a segment with auto-editor — the user's
#     house settings; run on the DRY segment, never on the finished film
python <skill>/scripts/deadair.py --edit ../edit.json --segment quote \
    --video public/media/source.mp4 --wav ../dialogue48.wav \
    -- --frame-margin 4 --edit audio:threshold=4%

# 3. clean the dialogue  (pick windows from the transcript: a real pause, real speech)
ffmpeg -i public/media/source.mp4 -vn -ac 2 -ar 48000 ../dialogue48.wav
python <skill>/scripts/clean.py --in ../dialogue48.wav --out ../dialogue_clean.wav \
    --pause 2.36:2.96 --speech 3.00:5.70

# 4. derive the timeline — every frame number comes from here
python <skill>/scripts/edl.py --edit ../edit.json --transcript ../transcript.json \
    --out src/data/timeline.ts [--selects ../selects/selects.json]

# 5. RMS envelope for the bottom meter
python <skill>/scripts/envelope.py --wav ../dialogue_clean.wav --out src/data/audio.ts

# 6. score (base, then optionally with music)
python <skill>/scripts/score.py --resolved src/data/timeline.json \
    --dialogue ../dialogue_clean.wav --out public/media/score.wav
python <skill>/scripts/score.py --resolved src/data/timeline.json \
    --dialogue ../dialogue_clean.wav --out public/media/score.wav \
    --mode music --music ../cue.mp3

# 6b. gate the mix BEFORE rendering: voice-over-music per section + Whisper recall
python <skill>/scripts/check_mix.py --resolved src/data/timeline.json \
    --transcript ../transcript.json --score public/media/score.wav \
    --stem public/media/music-stem.wav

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
  "layout": { "mode": "column", "boxLeft": 800 },  // default; "full" = plates over picture
  "exclude": [[0, 0.72, 1, 1]],      // burned-in graphics [x0,y0,x1,y1] in source fractions;
                                     // edl refuses a crop whose visible area touches one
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
    "and": "and",                     // may be a phrase: "is much more likely on the"
    "power": "POWER",                 // this one gets the red treatment
    // all four are matched IN SPOKEN ORDER; every word of a phrase gets its own cue
    "meta": "Celestia Labs",
    "attribution": "Mustafa Al-Bassam — Celestia Labs",
    "leadInFrames": 2,                // silence before the borrowed line starts
    "holdFrames": 4                   // tail after it ends
  },
  "segments": [                       // starts "take", ends "quote"; any in between
    { "id": "take",  "src": [0.0, 10.93],
      "frame": { "scale": [1.46, 1.48], "cx": 0.48, "cy": 0.375 } },
    { "id": "robbie", "src": [50.30, 55.67], "shot": "robbie-split", // a host segment
      "speaker": { "name": "Robbie", "role": "Host, The Rollup" },  // column shows who talks
      "frame": { "scale": [1.74, 1.78], "cx": 0.26, "cy": 0.43,     // his tile of a two-up
                 "exclude": [[0.488, 0, 1, 1], [0, 0, 1, 0.035]] } }, // other tile + border
    { "id": "quote", "src": [66.10, 75.30],
      "frame": { "scale": [1.46, 1.50], "cx": 0.50, "cy": 0.35 },
      "keep": [[66.1, 68.8], [69.2333, 69.8667], [69.9333, 71.0333], [72.0333, 75.2]] }
  ],
  // frame: cx/cy = the subject's centre in SOURCE fractions; the picture is placed so
  // it sits mid-box, clamped so no edge ever shows. (Legacy x/y = pan as a fraction of
  // the overflow, +1 = left/top.) Take-end scale x ~1.28 = answer-start scale, or the
  // cut reads as a jump. edl prints the source rectangle each crop shows.
  // frame.exclude: extra burned-in rects for THIS segment only (added to the global list).
  // frame.boxHeight: picture window shorter than 1080 (ink strip below) so a face can sit
  //   high without zooming. Fallback only; a take that frames well is better (v8 → v9).
  // shot: same-shot neighbours need a >= 1.20x reframe; a new shot cuts freely.
  // keep: kept sub-ranges (deadair.py writes them; also stutter cuts); each piece
  //   inherits the segment's frame, plates and speech level.
  // No source range may play twice (allowRepeat: true opts out, reference film only).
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
  "cardFrames": 0,                    // the pull-quote card repeats a line: off by default
  "outroFrames": 79
}
```

`edl.py` **refuses** the file if plates overlap, fall outside a segment, run past
the film, if a cold-open word cannot be found in the transcript inside the
borrowed window (or the lede cues after the hero), if segments do not run
`take … quote`, if two adjacent segments of one `shot` differ < 1.20× in scale, if a scale is below 1.0, or — with `--selects` — if anything
straddles a join between two selects windows. Those are the errors that otherwise ship silently as a blank
frame.

See `examples/mustafa-celestia/` for the complete, working config — it
reproduces the reference film frame for frame.

## Design at a glance

Two grounds alternate: **PAPER** (bone `#EFE9DE`, ink type, Instrument Serif —
reads as print) and **SIGNAL** (ink, bone type, red `#E8330F`). One accent only.

Copy goes on **plates** — solid blocks that hug their own text, entered by a
left-to-right wipe, exited by a wipe to the right, one sentence at a time. In the
column layout they sit in the ~664 px copy column: break lines to ~18 characters
and set them 66-72 px. The guest's name + title stand at the top of the column for
the whole room section, so every plate is free to caption speech — including the
hook's first words, which sound-off viewers need most. The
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

1. **Every plate** — fits its column, large enough at phone scale. In `full`
   layout, check it covers no face, hand or body; in `column` it cannot.
2. **Two frames either side of every cut** — a jump cut is obvious here and
   invisible in a contact sheet.
3. **The end card** assembles inside its window. At 79 frames (~2.6 s) a slow
   stagger leaves about one second to read three lines.
4. **`check_mix.py` passes** — music ≥ 10 dB under the voice in every spoken
   section, and Whisper hears ≥ 90 % of the edit's words in order on the *mixed*
   score. Your ears are not the check: a mix that sounded fine came back as
   "much more like them to try and find" for "much more likely on the TradFi side".
5. **`deliver.py` prints `spec: PASS`** — `yuv420p`, bt709, loudness within
   0.5 LU, true peak under the ceiling, clean full decode. It exits non-zero
   otherwise.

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
* **A live-stream recording carries burned-in graphics.** Lower third, sponsor
  ticker, "ON AIR" bug, location chip. Plates sit where the lower third is, so
  frame them out with `frame.scale` + `frame.y` (top-anchored), measured from a
  full-res still — see `references/edit-playbook.md` § Streamed sources.
* **The producer's layout switch is your coverage.** Split-screen → guest-solo is
  a far stronger cut than any reframe of one picture. Take the take from one
  layout and the answer from the other. (ffmpeg's `scene` score missed these soft
  switches entirely — confirm layouts on a contact sheet.)
* **Name the host from the house kit, not a guess.** `rollup-cold-intro-remotion`
  labels hosts "ROBBIE" / "ANDY" + "HOST, THE ROLLUP"; use that, not a surname you
  have not verified.
* **Pick the host take by framing as well as words: run `framing_scan.py`.** On a
  live-stream feed a host who reads notes drops his head and his chin goes into the
  burned-in lower third, and no crop fixes that. In the Sergey film, the Principal,
  Bitcoin and CRE lines each looked right on 1 fps stills and failed at 10 fps in
  their back half (chin 0.72–0.78 over a 0.72 band). The user's note was "a different
  viral moment for Robbie that can be correctly framed". Scan every second the person
  is on camera, read the SRT only for the runs that pass, then check stills.
  **Check the split-screen two-up.** The host's tile is usually a head-and-shoulders
  medium shot with the chin well clear of the band (`--region` = the tile). Crop it
  with `frame.exclude` holding the other tile and the border, so edl refuses any
  crop that shows them. v10 (shipped): "It's an overreaction in the near term, and
  it's a misunderstanding in the long run" from the 9:24 two-up, scale 1.74,
  full-height box, no short window.
* **A/V mismatch is the user's call: replace the segment.** The user reviews sync and
  says when voice and video don't match (v9's "wartime mode" line sat on a live-stream
  freeze + audio dropout). Don't run automated lip-sync checks. When flagged, swap the
  take for another line, preferably from the same shot type, and keep the window length.
* **Swapping a selects window? Keep its length and merge the transcript.** A new
  window of the same length leaves every later selects time (and `keep` range)
  where it was. Re-running Whisper on the whole reel re-splits words in windows
  whose audio didn't change ("tradfi" became "trad fi", "How" moved 0.3 s), so keep
  the old words outside the swapped window and take only the new window's words.
* **Burned-in graphics cap how high a face can sit, so shorten the window.** With
  the lower third at y 0.72 and Robbie's eyes at y 0.40, any crop that fills the box
  tops out with his eyes at ~48 % of frame height. Zooming in crops the head before
  it lifts him. The user asked twice for him "more to the top" and dislikes zoom. Fix:
  set `frame.boxHeight` (e.g. 870). The picture window stops short of the bottom,
  the strip below is column ink edged with the red rule, and edl checks the burned-in
  band against the shorter window. v8: scale 1.30 (less zoom than v7's 1.58), eyes at
  ~40 %, head clear.
* **Back-time the music.** The cue's climax belongs on the last frame, ringing out
  ~50 ms before it (`score.py --align end`, the default). A cue started at frame 0
  climaxes after the film is over. The end card is where the bed swells; it never
  steps down there. The reference film needs `--align start`.
* **A longer film needs a longer cue.** 3 segments ran 34 s; `cue-30` stopped short
  and score.py refused to loop it — `dispatch` (37.7 s, LRA 3.8) is the flattest bed.
* **Dead air inside a segment: auto-editor, on the segment, into the edit.** The user's
  call is `auto-editor 'video.mp4' --frame-margin 4 --edit audio:threshold=4%`. Run it
  through `deadair.py`, never on the delivered mp4: the music bed defeats the
  threshold and the plates/score would drift off the picture. `deadair.py` refuses
  any removed range louder than −40 dBFS (a closure inside a word), writes `keep`,
  and `edl.py` expands it into pieces. Plate edges in a removed gap snap to the
  nearest kept frame, while speech level, the music floor and the speaker fade all
  apply per parent segment. Per-piece music trims measured −13.7/−19.4/−11.8/−14.3 dB
  inside 4 s — an audible pump — before that fix.
* **Stutters hide inside "clean" word timings.** Whisper smooths a false restart
  into the word list. Robbie's "security incident, *inci–*, and users" came back as
  "security incident and users". Look for a word that runs long or a gap that
  is too wide, then:
  1. Draw a spectrogram (`ffmpeg … showspectrumpic`). A complete word shows its whole
     structure; a restart is a vowel plus /s/ that just stops.
  2. Transcribe tight crops that end or start at each burst. Never seed `initial_prompt`
     with example disfluencies: large-v3 parrots the prompt back at probability 0.00.
  3. Render each candidate splice and confirm it with Whisper over the WHOLE segment.
     Tight crops misread soft endings ("instance" for "incident"). A splice that loses
     a word ("following *an* incident") means a cut landed on a closure inside a word.
  4. Write the kept ranges into the segment's `keep`, the same mechanism `deadair.py` uses.
* **Remote guests are on a different mic.** Here the guest was 4.6 dB under the
  host. `score.py` now level-matches each placement's speech to the take; check
  its `speech match` lines.
* **Caption/SRT spellings are not names.** The SRT and Whisper both wrote
  "Sergei"; Chainlink's own site says "Sergey". Plates take spelling from the
  company source, never from the transcript.
* **Whisper word starts are padded into the silence before them** (a word spoken
  at 23.14 s stamped 22.58 s). Pick cut points from the RMS envelope, not word
  ends; `edl.py` treats a word straddling the cold-open in-point as inside it.
* **Vertical is not wired up.** This template is 16:9 only, by design. A 9:16 cut
  needs the crop to follow the subject and the plates to reflow — treat it as a
  new layout, not a resize.

## Files

```
SKILL.md
setup.ps1 / setup.sh          Windows / macOS+Linux: reuse Whisper, .venv in the CWD from requirements.txt, doctor
requirements.txt              the Python dependencies, in one place
scripts/doctor.py             toolchain check with exact fixes
scripts/selects.py            cut a selects reel (+ lossless wav + time map) from a long episode
scripts/scaffold.py           create a project from templates/ + assets/
scripts/framing_scan.py       face/gaze/chin scan: where a person can be framed clear of burned-in graphics
scripts/deadair.py            auto-editor on one segment -> silence-checked "keep" ranges in edit.json
scripts/transcribe.py         word-level timings (finds its own Whisper)
scripts/whisper_env.py        locate an interpreter that has faster-whisper
scripts/edl.py                edit.json + transcript -> timeline.ts (+ .json)
scripts/clean.py              dialogue cleanup, measured, latency-trimmed
scripts/envelope.py           dialogue RMS -> data/audio.ts
scripts/score.py              one mastered track: level-matched dialogue + sfx + ducked, floored music
scripts/check_mix.py          gate: voice-over-music per section + Whisper recall on the mix
scripts/deliver.py            range conversion + linear loudness (+ true-peak limiter) + PASS/FAIL
references/design-system.md   palette, type, plate geometry, motion, rejects
references/edit-playbook.md   how to build the edit
references/audio.md           cleanup evidence, music, delivery
assets/fonts/                 Instrument Serif + Inter Tight (OFL)
assets/logo/                  rollup-logo.png (white) + rollup-logo-ink.png (derived)
assets/tex/grain.png          film grain tile
assets/sfx/                   synthesised impact / whoosh / riser / tick
templates/remotion/           the film: theme, atoms, scenes, Film
examples/mustafa-celestia/    the reference config + its transcript (single-room take)
examples/sergey-chainlink/    streamed episode: selects map, framing, phrase cold open
```
