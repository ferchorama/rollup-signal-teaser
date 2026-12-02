# SIGNAL — the design system, measured

Every number here was built and iterated against a real film (Mustafa Al-Bassam /
Celestia Labs, 20.6 s, 1920×1080). If you change one, change it here too.

---

## Two worlds

The film alternates between two grounds. That alternation *is* the identity — it
is not decoration.

| | PAPER | SIGNAL |
|---|---|---|
| Ground | bone `#EFE9DE` | ink `#0B0B0C` |
| Type | ink `#0B0B0C` | bone `#EFE9DE` |
| Used for | cold open, pull-quote card | the room, plates, end card |
| Feels like | magazine print | broadcast |

One accent only: signal red `#E8330F`. It marks the thing you must not miss — the
red square, the rule, the word that lands. Never used for body text.

Full tokens live in `templates/remotion/src/theme.ts`.

## Type

| Role | Face | Size (1080p) |
|---|---|---|
| Cold-open hero | Instrument Serif 400 | **200 px**, tracking −0.025 em |
| Cold-open lede | Instrument Serif 400 *italic* | 78 px |
| Plate headline | Instrument Serif 400 | 70–88 px |
| Identity name | Instrument Serif 400 | 88–104 px |
| Pull-quote card | Instrument Serif 400 | 104 px |
| End-card announcement | Instrument Serif 400 | 104 px |
| Labels / credits / captions | Inter Tight 500–600 | **28–30 px**, caps, tracking 0.16–0.30 em |

Two faces, both self-hosted in `assets/fonts/` (OFL). Instrument Serif is the
reason the film reads as editorial rather than as another broadcast graphic —
it is the single biggest departure from the channel's usual heavy sans.

**Legibility floor: 28 px.** Nothing on screen is set smaller. At 1080p that is
roughly 12 pt on a phone; plates run 70–104 px (30–45 pt). This is a hard rule —
a 19 px label is invisible once the frame is scaled to a phone, and the first
build of this film shipped labels at 17–26 px and had to be redone.

## Plates — the core device

An earlier version put the copy on **full-width bands**. They were rejected:
a band is mostly empty area, it reads as a bar rather than as designed type, and
the wide bone strip competes with the picture.

A plate hugs its own text:

| Property | Value |
|---|---|
| Background | bone (question) or ink (answer) |
| Left edge | 6 px red rule, full plate height |
| Padding | 26 top / 30 bottom / 44 x, plus the 6 px rule |
| Position | `left: 96`, `bottom: 92` (above the 40 px RMS meter) |
| Max width | 1560 px |
| Label | 28 px caps + 11 px red square, 16 px below |
| Corner radius | none |

Because the plate is sized by its content there is no dead area. Because plates
are strictly sequential — one `from`/`to` window each, never overlapping — two
plates are never on screen together.

## Motion language

Things **arrive**; they do not fade. Entrances are hard cuts or short wipes.

| Element | Motion | Frames |
|---|---|---|
| Cold-open words | rise 30 px + fade, per word, on the spoken cue | 4 |
| Cold-open hero | mask reveal (clip + slide up from behind its own box) | 16 |
| Plate | **wipe in from the left** (clip-path) | 10 |
| Plate lines | mask up, 3 frames apart | 12 |
| Plate exit | wipe out to the right | 8 |
| Plate drift | −10 px lateral over the hold | — |
| Cold-open exit | whole page lifts (`translateY −H`) | 9 |
| Red sweep | rule tears across the page before the lift | 9 |
| Identity/card lines | mask up | 15 |
| Chrome ticks | continuous drift, 0.4 px/frame | — |

Easings: `outExpo` (0.16,1,0.3,1) for arrivals, `inOutExpo` for exits. No springs,
no bounce, no scale-in-from-90 %.

**The frame is never allowed to sit still.** A running tick strip drifts under
the top rule at all times, and the bottom RMS meter is driven by the real dialogue
envelope. Both are cheap and neither is readable enough to distract.

## Chrome

| Element | Value |
|---|---|
| Lockup | white, **54 px tall**, left 96, top 54 — height-driven so the 3.662:1 ratio never distorts |
| Credit line | `NAME — COMPANY`, 30 px caps, tracking 0.24, bone @ 0.8, with a shadow |
| Hairline | 1 px bone @ 0.22, 16 px under the lockup |
| Tick strip | 7 px tall, 38 px pitch, bone @ 0.28 |
| Top vignette | 150 px, 0.58 → 0 |
| Crop marks | 13 px, inset 34, bone @ 0.18 |
| RMS meter | 40 px tall, 120 bars, bone @ 0.26 |

The vignette is deliberately **short (150 px)**. A 210 px scrim was tried and it
left a visible horizontal band across flat wall — on a light backdrop a tall
gradient has an edge you can see. Keep it tight enough to sit behind the lockup
only.

## Logo

`assets/logo/rollup-logo.png` is the show's artwork, white on transparent with a
baked soft glow. `rollup-logo-ink.png` is derived from it for use on paper.

The source alpha is **bimodal**: ~25 % solid glyph (α 230–255) and ~27 % soft glow
(α 10–60), with almost nothing in between. So a ramp across α 120–200 keeps the
glyph edge and drops the glow entirely, then fills with ink. That is how the ink
cut was made — re-derive it if the artwork changes.

Always size by **height** and let width follow. Anchoring the canvas instead of
the ink adds ~20 % of dead space to both rims.

## What was tried and rejected

* **Full-width bone/ink bands** for the copy — mostly empty area, reads as a bar.
* **Full-frame scrim behind the quote** — covered ~60 % of the picture and made
  the podcast disappear. Replaced by plates.
* **Side panels** (a bone page over the right 46 %) — same problem, plus the
  footage had to be panned to keep the subject clear.
* **A 2-frame full-frame red strobe** on the hero word — photosensitivity risk.
  Replaced by a red wash decaying over 4 frames at 0.62.
* **Heavy uppercasing everywhere** — dropped for sentence case in plates; caps
  are for labels only.
