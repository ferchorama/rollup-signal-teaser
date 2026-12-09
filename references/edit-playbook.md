# The edit — how to turn a take into this format

This is the part that decides whether the film works. The graphics are the easy
half. Everything below was learned by getting it wrong first on a real 18 s take.

---

## What the format is

A **cold-open teaser from a longer conversation**. One guest, one line worth
clipping, delivered in ~20 seconds, ending on an announcement for the full piece.

The animating idea: *the best sentence in the take is almost never at the start.*
So it is pulled out, played first as a title, and then earned again later.

## Step 1 — find the payoff line (and the hook take)

Read the transcript and find the one sentence a stranger would repeat. It should:

* stand alone without the question that prompted it,
* be specific to the guest (a claim, a frame, a number),
* be short enough to typeset as 2–3 lines — roughly 6–14 words.

On a full episode, rank the candidates before choosing — read the SRT end to end
and score each moment on: stands alone, concrete/visual, second person ("imagine
*you* can't use your credit card"), a claim someone could disagree with, short.
The #1 moment becomes the **take**, the sharpest thesis becomes the **payoff**
(cold open + answer). The Sergey Nazarov build ranked:

| # | Moment | Used as |
|---|---|---|
| 1 | "Imagine you can't use your credit card… a week, two weeks, three weeks. How much will that do for stablecoin adoption?" | take |
| 2 | "The failure is much more likely on the TradFi side than … DeFi" | payoff |
| 3 | "18 layers of systems, at the center of which is a COBOL server" | needs 25 s of setup |
| — | the host's intro ("We've got Sergey Nazarov here…") | **rejected by the user: a greeting is not a hook** |

The two may come from anywhere in the episode, in any order — the take does not
have to precede the answer in the source.

On the reference take that line was *“a relationship between technology and
power”* — 7 words, no context needed, and it sounds like a thesis. The actual
first line of the take was *“What is your name and what is your company?”*,
which is a fine question and a terrible hook.

## Step 2 — build the cold open

Take the payoff line's **own audio** (not a re-record, not a paraphrase) and place
it at the head of the film, before anything else. It is the same voice you are
about to hear, so it does not feel like a trailer for a different film.

* Typeset it as a magazine cover on bone paper.
* Set the lead-in words small and italic; set the two or three heavy nouns large.
* Land each word on its real spoken cue — the cue frames are derived from the
  transcript by `edl.py`, so this is automatic.
* One word gets the red treatment (the last heavy noun). A red wash on that word,
  decaying over 4 frames, is the punctuation. Do **not** strobe.
* End the page by lifting it away (`translateY −H` over 9 frames) into the room.

The cold open runs *before* the take's timeline. **It is the only time the payoff
plays.** The reference film let it land twice (title at 0:00, in context at ~13 s,
then a pull-quote card) — on a real teaser the user called that repetition: "No
segment should repeat, this is a teaser." Every later second must be new material;
end on a *different* strong line, not the payoff again.

## Step 3 — keep the take continuous

**The single most important lesson: do not chop a continuous take into pieces.**

The first version split one dolly shot into four segments at 0, 6.2, 12.2 and
16.8 s, each with a slightly different push-in (1.10, 1.14, 1.18, 1.06). Every
join was a **jump cut with a near-identical framing**, which reads as a glitch,
not as an edit. It was uncomfortable to watch and had to be rebuilt.

Now:

* The **first ~11 s play unbroken** — the room, the guest's name, the question.
* There is **exactly one cut** into the conversation, and it lands on the answer.
* Framing is coverage: **wide → tight**. The take drifts 1.00 → 1.10 (imperceptible);
  the answer jumps to **1.34** and opens to 1.42. A ~28 % reframe reads as a
  deliberate cut. A 5 % reframe reads as a mistake.

A slow push that nobody notices is doing real work: it keeps a long hold from
looking like a paused video.

### Panning

Express pans as a fraction of the overflow the scale creates, not as a pixel
offset:

```ts
x = xAnchor * 1920 * (scale - 1) / 2   // xAnchor in [-1, 1]
```

A raw pixel offset silently opens a black strip the moment the zoom is not deep
enough for it. This bit the reference build: a `translateX(250)` against a
1.244× zoom left a 16 px black bar down the left edge for the whole segment.

## Step 4 — delete the dead air

Cut the silences *between* turns, not inside them. On the reference take:

* **1.25 s** of silence between the question and the answer → deleted
* **1.16 s** of silence after the payoff line → deleted

Both are inaudible as edits and worth 2.4 s of pace. Cut at word boundaries, and
give every dialogue edit a 4 ms fade so it cannot click.

Do **not** trim the guest's hesitation or their “um”. That is the performance.

## Step 5 — one sentence, one plate

Every caption-worthy sentence gets **its own time window**, sequentially. Not a
band that holds for four seconds while words light up — a plate that arrives,
holds, and leaves before the next exists.

Rules:

* A plate's `from`/`to` map to a **source-time range**, so re-timing the cut moves
  the plate with it.
* Plates may never overlap. `edl.py` refuses the file if they do.
* Nothing else is on screen at the same time — no caption under a plate, no band
  under a caption. If two elements are up, one of them is redundant.
* Prefer the speaker's own words. Where a question is long, break it at the
  natural breath into two plates rather than shrinking the type.
* The guest's name is a plate, not a caption. It carries the full name and title.

## Step 6 — identity and the close

* **Name plate**: full name + role, on the bone plate. Set the name large; the
  title small and tracked out below it. The reference build originally carried
  the first name only, which is not enough to identify a share.
* **Pull-quote card**: the cold-open line again, quiet, fully punctuated, centred
  on paper. This is where the film *lands* rather than shouts. Two lines, the two
  heavy nouns in red.
* **End card**: ink ground, lockup, a red rule, then the **announcement** as the
  headline (“Full conversation coming soon”), the name and title beneath it, and
  the handle. The announcement is the headline, not a caption — an announcement
  set at 30 px is a footnote.

Keep identity in **one** place in the data (`IDENTITY` in `timeline.ts`) so the
name and title cannot drift between plate, card and end card.

## Streamed sources (live-show recordings)

A remote interview recorded off the live programme feed is not a camera take:

* **Burned-in graphics.** Lower third + sponsor ticker (bottom ~28 %), an
  "ON AIR" bug, a location chip. Measure them on a full-res still and list them in
  `exclude`; edl refuses any crop that shows them.
* **Layouts switch.** Split-screen ↔ host-solo ↔ guest-solo. A take must stay in
  one layout (a producer's switch mid-take is still a cut). Confirm on a 1 fps
  contact sheet — ffmpeg's `scene` filter missed these soft switches completely.
* **Webcam resolution.** 2560×1440 survives ~1.9× in a 1120 px picture box; past
  that the face goes soft. Keep `selects.py` at source resolution.
* **Two mics.** Host and guest arrive at different levels (4.6 dB apart here);
  `score.py` level-matches each placement to the take.
* **Names.** The SRT and Whisper spelled "Sergei"; the company site says "Sergey".

## Step 7 — verify before you render

Preview stills are cheap; a render is not.

```bash
npx remotion still src/index.ts Signal out/check.png --frame=300
```

Check specifically:

1. **Every plate** — does the text fit, is the type large enough at phone scale,
   does the plate cover anything it should not?
2. **Every cut** — step 2 frames either side of each cut. A jump cut is obvious
   here and invisible in a contact sheet.
3. **The end card** — is the announcement readable in one glance, and does the
   whole card assemble inside its window? The reference end card is 79 frames
   (~2.6 s); text that finishes arriving 1.3 s in leaves about a second to read
   three lines. Pull the stagger forward.
4. **Plate vs meter** — plates sit at `bottom: 92`, the RMS meter occupies the
   bottom 40 px. They must not touch.

## Traps

* **A cut at a near-identical framing always reads as a fault.** Either commit to
  a real reframe or do not cut.
* **Cutting mid-word.** Check the word's end time against the segment end. A
  13 ms truncation is inaudible, a 150 ms one is not.
* **Plates that outlive their sentence.** A plate held two seconds after the line
  finishes feels stuck.
* **A cold open longer than ~2.5 s.** It is a title, not a scene.
* **Borrowing audio that is not in the take.** The hook must be the same voice,
  from the same recording, or the film promises something it does not deliver.
* **Guessing a job title.** A wrong title is the most visible defect a piece like
  this can carry. Verify against the company's own site or press release, and if
  the guest never states it on camera, check before printing.
