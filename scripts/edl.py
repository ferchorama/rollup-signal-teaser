"""
edl.py — turn edit.json + transcript.json into src/data/timeline.ts.

The point of this script is that nobody ever types a frame number. Segment
boundaries are given in SOURCE seconds, and every cue, plate window and card
landing is derived from them plus the word timings. Re-time a cut and the whole
graphic layer moves with it.

    python scripts/edl.py --edit edit.json --transcript transcript.json \
        --out remotion/src/data/timeline.ts

Validation is strict on purpose: plates that overlap, fall outside a segment, or
run past the film are refused rather than silently clamped.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


# ---------------------------------------------------------------- helpers
def die(msg: str) -> None:
    print(f"edl: {msg}", file=sys.stderr)
    raise SystemExit(1)


def load_transcript(path: Path) -> list[dict]:
    data = json.loads(path.read_text(encoding="utf-8"))
    words = []
    for seg in data.get("segments", []):
        for w in seg.get("words", []):
            text = (w.get("w") or w.get("word") or "").strip()
            if not text:
                continue
            t = float(w.get("start", 0.0))
            words.append({"w": text, "t": t, "e": float(w.get("end", t))})
    if not words:
        die("transcript has no word timings — re-run transcribe.py with word timestamps")
    return words


def norm(s: str) -> str:
    return "".join(ch for ch in s.lower() if ch.isalnum())


def find_cue(words: list[dict], token: str, lo: float, hi: float, after: float) -> float | None:
    """First word matching `token` that overlaps [lo, hi], starting at or after `after`.

    Whisper pads a word's START back into the silence before it (a word spoken at
    23.14 s can be stamped 22.58 s). A word that straddles the window's in-point is
    therefore matched, and cued at the in-point — otherwise the search skips it and
    silently lands on a later repeat of the same word ("on THE TradFi side").
    """
    want = norm(token)
    for w in words:
        t = max(w["t"], lo)
        if t < after - 1e-6 or w["e"] <= lo:
            continue
        if w["t"] > hi:
            break
        if norm(w["w"]) == want:
            return t
    return None


# ---------------------------------------------------------------- main
def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--edit", required=True)
    ap.add_argument("--transcript", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--selects", help="selects.json from selects.py — refuse anything straddling a join")
    args = ap.parse_args()

    edit = json.loads(Path(args.edit).read_text(encoding="utf-8"))
    words = load_transcript(Path(args.transcript))
    fps = int(edit.get("fps", 30))

    ident = edit["identity"]
    co = edit["coldOpen"]
    co_in, co_out = co["src"]
    lead = int(co.get("leadInFrames", 2))
    hold = int(co.get("holdFrames", 4))

    f = lambda src: int(round(src * fps))

    # ---------------- cold open drives the head of the film
    hook_frames = int(round((co_out - co_in) * fps)) + hold
    cue = lambda t: max(lead, lead + int(round((t - co_in) * fps)))

    def cue_of(token: str, after: float) -> int:
        t = find_cue(words, token, co_in, co_out, after)
        if t is None:
            die(f"cold open word {token!r} not found in the transcript between {co_in}s and {co_out}s")
        return cue(t)

    # Every part is looked up IN SPOKEN ORDER: lede, hero, and, power. Each part
    # may be several words ("is much more likely on the"); each word gets its own
    # cue so a long joint phrase types on with the voice instead of popping in.
    prev = co_in
    lede_tokens = co["lede"].split()
    hook_words = []
    for tok in lede_tokens:
        t = find_cue(words, tok, co_in, co_out, prev)
        hook_words.append({"w": tok, "at": cue(t) if t is not None else (hook_words[-1]["at"] if hook_words else lead)})
        if t is not None:
            prev = t

    def part(key: str) -> list[dict]:
        nonlocal prev
        out = []
        for i, tok in enumerate(co[key].split()):
            t = find_cue(words, tok, co_in, co_out, prev)
            if t is None:
                if i == 0:
                    die(f"cold open word {tok!r} ({key}) not found in the transcript between "
                        f"{co_in}s and {co_out}s after {prev:.2f}s — wording or order is off")
                t = prev
            out.append({"w": tok, "at": cue(t)})
            prev = t
        return out

    hero_words = part("hero")
    and_words = part("and")
    power_words = part("power")
    hero_at, and_at, power_at = hero_words[0]["at"], and_words[0]["at"], power_words[0]["at"]
    if any(w["at"] > hero_at for w in hook_words):
        die("a lede word cues after the hero word — check the lede against the transcript")

    # ---------------- segments
    joins = []
    if args.selects:
        joins = json.loads(Path(args.selects).read_text(encoding="utf-8")).get("joins", [])

    def check_join(a: float, b: float, what: str) -> None:
        for j in joins:
            if a < j - 1e-3 and b > j + 1e-3:
                die(f"{what} {a}s..{b}s straddles the selects join at {j}s — that is a jump in "
                    f"time, not a cut. Split it at the join or move it.")

    if co_in < 0 or co_out <= co_in:
        die("coldOpen.src must be [in, out] with out > in")
    check_join(co_in, co_out, "the cold open")

    # Framing lives in the data, not in Film.tsx: {"scale": [from, to], "x": -1..1, "y": -1..1}.
    # x/y are pans as a fraction of the overflow the scale creates (+1 = show the
    # left/top edge), so no value can ever open a black edge.
    default_frames = [{"scale": [1.0, 1.1], "x": 0, "y": 0}, {"scale": [1.34, 1.42], "x": 1, "y": -1}]

    # ---- layout. 'column' (default): picture in a box on the right, copy in its own
    # ink column on the left — a plate can never cover a person. 'full': full bleed,
    # plates over the picture (the original reference film).
    lay = edit.get("layout", {})
    mode = lay.get("mode", "column")
    W, H = 1920, 1080
    box_left = int(lay.get("boxLeft", 800)) if mode == "column" else 0
    col_pad, col_gap = int(lay.get("colPad", 80)), int(lay.get("colGap", 56))
    plate_bottom = int(lay.get("plateBottom", 150))
    if mode == "column":
        if not (560 <= box_left <= 1100):
            die(f"layout.boxLeft {box_left} leaves a copy column that is too narrow or too wide")
        # the geometric guarantee: the plate's right edge stops colGap short of the box
        if col_pad + (box_left - col_pad - col_gap) > box_left - col_gap:
            die("plates would reach into the picture box")
    box_w = W - box_left
    exclude = edit.get("exclude", [])  # burned-in graphics, [x0, y0, x1, y1] in source fractions

    def visible(fr: dict, scale: float) -> tuple[float, float, float, float]:
        """The source rectangle the box shows at this scale (mirrors Film.tsx's Cut)."""
        # boxHeight: the picture window may stop short of the bottom (ink below), so a
        # face can sit high without zooming past the burned-in lower third
        bh = fr.get("boxHeight", H)
        vw, vh = W * scale, H * scale
        if fr.get("cx") is not None:
            left = box_w / 2 - fr["cx"] * vw
            top = bh / 2 - fr["cy"] * vh
        else:
            left = (box_w - vw) / 2 + fr.get("x", 0) * (vw - box_w) / 2
            top = (bh - vh) / 2 + fr.get("y", 0) * (vh - bh) / 2
        left = min(0.0, max(box_w - vw, left))
        top = min(0.0, max(bh - vh, top))
        return (-left / vw, -top / vh, (-left + box_w) / vw, (-top + bh) / vh)
    # `keep` (written by deadair.py from auto-editor) splits one segment into pieces
    # played back to back. The first piece keeps the segment's id; the scale ramps
    # continuously across the pieces so the joins differ only by the removed time.
    expanded = []
    for i, spec in enumerate(edit["segments"]):
        keep = spec.get("keep")
        if not keep:
            expanded.append((i, spec, None))
            continue
        a, b = spec["src"]
        if any(k0 < a - 1e-3 or k1 > b + 1e-3 or k1 <= k0 for k0, k1 in keep):
            die(f"segment {spec['id']!r}: keep ranges must lie inside its src {spec['src']}")
        fr0 = spec.get("frame") or default_frames[min(i, 1)]
        s0_, s1_ = fr0.get("scale", [1.0, 1.05])
        total_k = sum(k1 - k0 for k0, k1 in keep)
        done = 0.0
        for n, (k0, k1) in enumerate(keep):
            p0, p1 = done / total_k, (done + k1 - k0) / total_k
            done += k1 - k0
            sub = dict(spec, src=[k0, k1], id=spec["id"] if n == 0 else f"{spec['id']}.{n + 1}",
                       frame=dict(fr0, scale=[s0_ + (s1_ - s0_) * p0, s0_ + (s1_ - s0_) * p1]))
            sub.pop("keep", None)
            expanded.append((i, sub, {"parent": spec["id"], "parent_src": [a, b]}))

    segs, cursor = {}, hook_frames
    for i, spec, piece in expanded:
        sid = spec["id"]
        a, b = spec["src"]
        check_join(a, b, f"segment {sid!r}")
        fr = spec.get("frame") or default_frames[min(i, 1)]
        s0, s1 = fr.get("scale", [1.0, 1.05])
        if min(s0, s1) < 1.0:
            die(f"segment {sid!r}: scale below 1.0 exposes the ground behind the picture")
        for sc in (s0, s1):
            v = visible(fr, sc)
            # frame.exclude: extra rects for THIS segment only — e.g. the other guest's
            # tile when the host is taken from a split-screen two-up
            for ex in exclude + fr.get("exclude", []):
                if v[0] < ex[2] and ex[0] < v[2] and v[1] < ex[3] and ex[1] < v[3]:
                    die(f"segment {sid!r} at scale {sc} shows source {tuple(round(q, 3) for q in v)}, "
                        f"which reaches the burned-in graphic {ex} — raise the scale or move cx/cy")
            print(f"[edl]   {sid} @ {sc}: shows source x {v[0]:.3f}-{v[2]:.3f}  y {v[1]:.3f}-{v[3]:.3f}")
        if sid in segs:
            die(f"segment id {sid!r} is used twice")
        spk = spec.get("speaker") or {"name": ident["name"], "role": ident["role"]}
        segs[sid] = {"from": cursor, "to": cursor + int(round((b - a) * fps)), "src": a,
                     "s0": s0, "s1": s1, "x": fr.get("x", 0), "y": fr.get("y", 0),
                     "cx": fr.get("cx"), "cy": fr.get("cy"), "bh": int(fr.get("boxHeight", H)),
                     "shot": spec.get("shot", "main"), "speaker": spk}
        if piece:
            segs[sid].update({"piece": True, **piece})
        segs[sid]["parent"] = (piece or {}).get("parent", sid)
        segs[sid]["enter"] = segs[segs[sid]["parent"]]["from"]
        cursor = segs[sid]["to"]
    ids = [s["id"] for s in edit["segments"]]
    # No repeats (user, Sergey build v3): this is a teaser, every second is new. The
    # cold open borrows the payoff line ONCE; no segment may replay it, and no two
    # segments may share source time. The reference film's double-hit predates this
    # rule and opts back in with "allowRepeat": true.
    if not edit.get("allowRepeat", False):
        wins = [("the cold open", co_in, co_out)] + [
            (f"segment {sp['id']!r}", sp["src"][0], sp["src"][1]) for sp in edit["segments"]]
        for i_, (na, a0, a1) in enumerate(wins):
            for nb, b0, b1 in wins[i_ + 1:]:
                if a0 < b1 - 1e-3 and b0 < a1 - 1e-3:
                    die(f"{na} ({a0}-{a1}s) and {nb} ({b0}-{b1}s) play the same source audio — "
                        f"a teaser never repeats a line. Pick a different passage "
                        f"(or set allowRepeat for the reference-style double hit)")
    if ids[0] != "take" or ids[-1] != "quote":
        die("segments must start with 'take' (the unbroken hook) and end with 'quote' (the answer)")
    # The one rule, stated as what it protects: a cut between two segments of the SAME
    # shot (same person, same layout) must be a real reframe, or it reads as a jump cut.
    # Cutting to a different person or layout is free. Mark shots with "shot".
    for prev_id, next_id in zip(ids, ids[1:]):
        # compare the LAST piece of prev with the FIRST piece of next
        a_ = segs[[k for k, v in segs.items() if v.get("parent") == prev_id][-1]]
        b_ = segs[next_id]
        if a_["shot"] == b_["shot"]:
            ratio = max(a_["s1"], b_["s0"]) / min(a_["s1"], b_["s0"])
            if ratio < 1.20:   # the reference cut is 1.10 -> 1.34 = 1.22x
                die(f"cut {prev_id!r} -> {next_id!r} stays on shot {a_['shot']!r} with only a "
                    f"{ratio:.2f}x reframe — that is a jump cut. Reframe >= 1.20x, or put a "
                    f"different shot between them")

    # the pull-quote card restates a line already heard: off unless asked for
    card_frames = int(edit.get("cardFrames", 0))
    outro_frames = int(edit.get("outroFrames", 79))
    segs["hook"] = {"from": 0, "to": hook_frames}
    segs["card"] = {"from": cursor, "to": cursor + card_frames}
    segs["outro"] = {"from": segs["card"]["to"], "to": segs["card"]["to"] + outro_frames}
    total = segs["outro"]["to"]

    def to_frame(src_time: float) -> tuple[int, str]:
        for sid, s in segs.items():
            if "src" not in s:
                continue
            span = (segs[sid]["to"] - segs[sid]["from"]) / fps
            # half a frame of tolerance: a segment of 340.5 frames rounds to 340, and a
            # plate that ends exactly on the segment's out-point must still resolve
            tol = 0.5 / fps + 1e-6
            if s["src"] - tol <= src_time <= s["src"] + span + tol:
                f = s["from"] + int(round((src_time - s["src"]) * fps))
                return min(max(f, s["from"]), s["to"]), sid
        # inside a removed gap of a deadair'd segment: snap to the nearest kept frame
        best = None
        for sid, s in segs.items():
            if not s.get("piece") and "parent_src" not in s and not any(
                    v.get("parent") == sid and v.get("piece") for v in segs.values()):
                continue
            ps = s.get("parent_src") or s.get("src")
            span = (s["to"] - s["from"]) / fps
            for t, f in ((s["src"], s["from"]), (s["src"] + span, s["to"])):
                d = abs(src_time - t)
                if best is None or d < best[0]:
                    best = (d, f, sid)
        if best and best[0] < 1.5:
            return best[1], best[2]
        die(f"source time {src_time}s is not inside any segment — the plate would have no picture")

    # ---------------- plates
    plates, last_to = [], -1
    for p in edit["plates"]:
        a, b = p["src"]
        check_join(a, b, "plate")
        f0, _ = to_frame(a)
        f1, _ = to_frame(b)
        if f1 <= f0:
            die(f"plate {p.get('lines')} has a zero or negative duration ({a}s..{b}s)")
        if f0 < last_to:
            die(f"plate at {a}s opens at frame {f0} but the previous plate runs to {last_to} — plates must not overlap")
        last_to = f1
        if p.get("identity"):
            plates.append({"from": f0, "to": f1, "lines": [ident["name"]], "sub": ident["role"],
                           "tone": p.get("tone", "bone"), "size": p.get("size", 88)})
        else:
            plates.append({"from": f0, "to": f1, "label": p.get("label"), "lines": p["lines"],
                           "tone": p.get("tone", "bone"), "size": p.get("size", 74)})

    # a plate may not run into the card or past the end
    if plates and plates[-1]["to"] > segs["card"]["from"]:
        die("the last plate runs into the end card")

    # ---------------- emit
    def j(v) -> str:
        return json.dumps(v, ensure_ascii=False)

    card = edit.get("card", {})
    L = []
    L.append("// AUTO-GENERATED by scripts/edl.py from edit.json + transcript.json.")
    L.append("// Do not edit by hand: re-run edl.py after changing the edit.")
    L.append("")
    L.append(f"export const FPS = {fps};")
    L.append(f"export const SOURCE = {j(edit.get('source', 'media/source.mp4'))};")
    L.append(f"export const HANDLE = {j(edit.get('handle', '@therollupco'))};")
    L.append("")
    L.append("export const IDENTITY = {")
    L.append(f"  name: {j(ident['name'])},")
    L.append(f"  role: {j(ident['role'])},")
    L.append(f"  company: {j(ident['company'])},")
    L.append(f"  announcement: {j(ident.get('announcement', edit.get('announcement', '')))},")
    L.append("} as const;")
    L.append("")
    L.append("/** 'column': picture box from boxLeft to the right edge, copy column to its left. */")
    L.append(f"export const LAYOUT = {{mode: {j(mode)}, boxLeft: {box_left}, colPad: {col_pad}, "
             f"colGap: {col_gap}, plateBottom: {plate_bottom}}} as const;")
    L.append("")
    L.append("export const SEG = {")
    for sid in ["hook"] + [sp["id"] for _, sp, _ in expanded] + ["card", "outro"]:
        s = segs[sid]
        body = f"{{from: {s['from']}, to: {s['to']}"
        sid = j(sid) if "." in sid else sid
        if "src" in s:
            body += (f", src: {s['src']}, s0: {s['s0']}, s1: {s['s1']}, x: {s['x']}, y: {s['y']}"
                     f", cx: {j(s['cx'])}, cy: {j(s['cy'])}")
        L.append(f"  {sid}: {body}}},")
    L.append("} as const;")
    L.append("")
    L.append("/** The room segments in film order, with their framing and who is speaking. */")
    L.append("export const SEGMENTS = [")
    for sid in [sp["id"] for _, sp, _ in expanded]:
        s_ = segs[sid]
        L.append(f"  {{id: {j(sid)}, from: {s_['from']}, to: {s_['to']}, src: {s_['src']}, "
                 f"s0: {s_['s0']}, s1: {s_['s1']}, x: {s_['x']}, y: {s_['y']}, "
                 f"cx: {j(s_['cx'])}, cy: {j(s_['cy'])}, bh: {s_['bh']}, speaker: {j(s_['speaker'])}, "
                 f"enter: {s_['enter']}}},")
    L.append("] as {id: string; from: number; to: number; src: number; s0: number; s1: number; "
             "x: number; y: number; cx: number | null; cy: number | null; bh: number; "
             "speaker: {name: string; role: string}; enter: number}[];")
    L.append("")
    L.append(f"export const TOTAL_FRAMES = {total};")
    L.append("")
    L.append("export const toFrame = (seg: {from: number; src?: number}, srcTime: number): number =>")
    L.append("  seg.from + Math.round((srcTime - (seg.src ?? 0)) * FPS);")
    L.append("")
    L.append("export const srcFrame = (sec: number): number => Math.round(sec * FPS);")
    L.append("")
    L.append("export const BEAT = {")
    L.append(f"  card: {{start: {segs['card']['from']}, end: {segs['card']['to']}}},")
    L.append(f"  outro: {{start: {segs['outro']['from']}, end: {segs['outro']['to']}}},")
    L.append("} as const;")
    L.append("")
    L.append("/** The cold-open page. Every cue is derived from the transcript. */")
    L.append("export const HOOK = {")
    L.append(f"  words: {j(hook_words)} as {{w: string; at: number}}[],")
    L.append(f"  hero: {{w: {j(co['hero'])}, at: {hero_at}, words: {j(hero_words)}}},")
    L.append(f"  and: {{w: {j(co['and'])}, at: {and_at}, words: {j(and_words)}}},")
    L.append(f"  power: {{w: {j(co['power'])}, at: {power_at}, words: {j(power_words)}}},")
    L.append(f"  meta: {j(co.get('meta', ident['company']))},")
    default_attr = f"{ident['name']} — {ident['company']}"
    L.append(f"  attribution: {j(co.get('attribution', default_attr))},")
    L.append(f"  flash: {power_at},")
    L.append(f"  cut: {hook_frames},")
    L.append("} as const;")
    L.append("")
    L.append("/** The pull-quote card. `accent` words print in red. */")
    L.append("export const CARD = {")
    L.append(f"  lines: {j(card.get('lines', []))},")
    L.append(f"  accent: {j(card.get('accent', []))},")
    L.append(f"  size: {int(card.get('size', 104))},")
    L.append(f"  attributionTop: {int(card.get('attributionTop', 726))},")
    L.append("} as const;")
    L.append("")
    L.append("export type Slate = {")
    L.append("  from: number; to: number; label?: string; lines: string[]; sub?: string;")
    L.append("  tone: 'bone' | 'ink'; size: number; align?: 'left' | 'center';")
    L.append("};")
    L.append("")
    L.append("/** One plate per sentence, strictly sequential. */")
    L.append("export const SLATES: Slate[] = [")
    for p in plates:
        bits = [f"from: {p['from']}", f"to: {p['to']}"]
        if p.get("label"):
            bits.append(f"label: {j(p['label'])}")
        bits.append(f"lines: {j(p['lines'])}")
        if p.get("sub"):
            bits.append(f"sub: {j(p['sub'])}")
        bits += [f"tone: '{p['tone']}'", f"size: {p['size']}"]
        L.append("  {" + ", ".join(bits) + "},")
    L.append("];")
    L.append("")

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(L), encoding="utf-8")

    # ---------------- resolved schedule for the audio scripts
    # score.py and envelope.py must not re-parse TypeScript, so the same
    # numbers are emitted as JSON next to the timeline.
    resolved = out.with_suffix(".json")
    resolved.write_text(json.dumps({
        "fps": fps,
        "total_frames": total,
        "segments": {k: v for k, v in segs.items()},
        "beats": {"card": segs["card"], "outro": segs["outro"]},
        "hook": {"cut": hook_frames, "power": power_at, "lead": lead,
                 "src": [co_in, co_out], "words": hook_words},
        "plates": plates,
    }, indent=1), encoding="utf-8")

    # ---------------- report
    print(f"[edl] fps {fps}   total {total} frames ({total / fps:.3f}s)")
    print(f"[edl] cold open {hook_frames}f   hero@{hero_at}  and@{and_at}  power@{power_at}")
    print(f"[edl] {'segment':10s} {'out':>14s}  source")
    for sid, s in segs.items():
        span = f"{s['from']}..{s['to']}"
        src = f"{s['src']:.2f}s" if "src" in s else "-"
        print(f"[edl]   {sid:10s} {span:>14s}  {src}")
    print(f"[edl] plates: {len(plates)}")
    for p in plates:
        head = p.get("label") or (p.get("sub") or "")[:28]
        print(f"[edl]   {p['from']:>4}..{p['to']:<4}  {p['tone']:<4} {head}")
    print(f"[edl] wrote {out}")


if __name__ == "__main__":
    main()
