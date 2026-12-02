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
            words.append({"w": text, "t": float(w.get("start", 0.0))})
    if not words:
        die("transcript has no word timings — re-run transcribe.py with word timestamps")
    return words


def norm(s: str) -> str:
    return "".join(ch for ch in s.lower() if ch.isalnum())


def find_cue(words: list[dict], token: str, lo: float, hi: float, after: float) -> float | None:
    """First word matching `token` inside [lo, hi], at or after `after`."""
    want = norm(token)
    for w in words:
        if w["t"] < after:
            continue
        if w["t"] > hi:
            break
        if norm(w["w"]) == want and w["t"] >= lo:
            return w["t"]
    return None


# ---------------------------------------------------------------- main
def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--edit", required=True)
    ap.add_argument("--transcript", required=True)
    ap.add_argument("--out", required=True)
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

    lede_tokens = co["lede"].split()
    hook_words, prev = [], 0.0
    for tok in lede_tokens:
        t = find_cue(words, tok, co_in, co_out, prev)
        hook_words.append({"w": tok, "at": cue(t) if t is not None else (hook_words[-1]["at"] if hook_words else lead)})
        if t is not None:
            prev = t

    hero_at = cue_of(co["hero"], co_in)
    and_at = cue_of(co["and"], co_in)
    power_at = cue_of(co["power"], co_in)
    if not (hero_at <= and_at <= power_at):
        die("cold open cues are out of order — check the wording against the transcript")

    # ---------------- segments
    segs, cursor = {}, hook_frames
    for spec in edit["segments"]:
        sid = spec["id"]
        a, b = spec["src"]
        segs[sid] = {"from": cursor, "to": cursor + int(round((b - a) * fps)), "src": a}
        cursor = segs[sid]["to"]

    card_frames = int(edit.get("cardFrames", 39))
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
            if s["src"] - 1e-6 <= src_time <= s["src"] + span + 1e-6:
                return s["from"] + int(round((src_time - s["src"]) * fps)), sid
        die(f"source time {src_time}s is not inside any segment — the plate would have no picture")

    # ---------------- plates
    plates, last_to = [], -1
    for p in edit["plates"]:
        a, b = p["src"]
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
    L.append("export const SEG = {")
    for sid in ["hook"] + [s["id"] for s in edit["segments"]] + ["card", "outro"]:
        s = segs[sid]
        body = f"{{from: {s['from']}, to: {s['to']}"
        if "src" in s:
            body += f", src: {s['src']}"
        L.append(f"  {sid}: {body}}},")
    L.append("} as const;")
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
    L.append(f"  hero: {{w: {j(co['hero'])}, at: {hero_at}}},")
    L.append(f"  and: {{w: {j(co['and'])}, at: {and_at}}},")
    L.append(f"  power: {{w: {j(co['power'])}, at: {power_at}}},")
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
