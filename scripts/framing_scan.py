"""framing_scan.py: find the stretches of a long episode where a person can be framed well.

Pick a host or guest moment by its framing as well as its words. On a live-stream feed
the burned-in lower third sets a floor; a host who reads notes drops his head and his
chin goes into it, and no crop rescues that stretch. This scans a region of the frame
at N fps with OpenCV's Haar face + eye detectors and prints the runs where
  * the face is found, eyes are open toward the lens (both eyes detected),
  * the eye line is at or above --max-eyes, and
  * the chin is at or above --max-chin (keep it clear of the burned-in band).

    python framing_scan.py --src "Episode.mp4" --range 589:714 --range 1119:1160
    # split-screen two-up: scan only the host's tile (source fractions x0 y0 x1 y1)
    python framing_scan.py --src "Episode.mp4" --range 0:143 --region 0 0.03 0.49 0.78

Coordinates are source fractions. Haar's box runs brow to mouth, so eyes ~= y+0.40h and
the chin estimate y+1.05h runs a little LOW (conservative). Read each run's words from
the SRT, then confirm on stills: a 2 s glance at notes inside a run is fine in a medium
shot and fatal in a tight one.

Sergey/Chainlink (2026-12-09): every solo Robbie shot failed in its back half (head
drops, chin 0.72-0.78 over a 0.72 band); the split-screen tile passed with chin <=0.68
and gave a head-and-shoulders medium shot.
"""
import argparse
import subprocess

import numpy as np

try:
    import cv2
except ImportError:
    raise SystemExit("framing_scan: OpenCV is missing - pip install opencv-python-headless (or run setup.ps1 / setup.sh)")


def scan(src, a, b, region, fps):
    x0, y0, x1, y1 = region
    w_px = 1280
    h_px = int(round(w_px * (y1 - y0) / (x1 - x0) * 9 / 16))
    vf = (f"fps={fps},crop=iw*{x1 - x0}:ih*{y1 - y0}:iw*{x0}:ih*{y0},"
          f"scale={w_px}:{h_px},format=gray")
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(a), "-t", str(b - a), "-i", src,
                          "-vf", vf, "-f", "rawvideo", "-"], capture_output=True).stdout
    frames = np.frombuffer(raw, np.uint8).reshape(-1, h_px, w_px)
    face = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    eye = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_eye.xml")
    min_face = max(60, h_px // 7)
    rows = []
    for i, g in enumerate(frames):
        t = a + i / fps
        f = face.detectMultiScale(g, 1.1, 5, minSize=(min_face, min_face))
        if not len(f):
            rows.append((t, None))
            continue
        x, y, w, h = max(f, key=lambda r: r[2] * r[3])
        e = eye.detectMultiScale(g[y:y + h // 2, x:x + w], 1.1, 6, minSize=(w // 8, w // 8))
        X = lambda px: x0 + px / w_px * (x1 - x0)
        Y = lambda py: y0 + py / h_px * (y1 - y0)
        rows.append((t, dict(cx=X(x + w / 2), eyes=Y(y + 0.40 * h), chin=Y(y + 1.05 * h),
                             gaze=len(e) >= 2)))
    return rows


def runs_of(rows, max_eyes, max_chin, min_len, fps):
    ok = [r is not None and r["gaze"] and r["eyes"] <= max_eyes and r["chin"] <= max_chin
          for _, r in rows]
    out, i, tol = [], 0, max(1, int(0.5 * fps))   # allow a <=0.5 s blink
    while i < len(rows):
        if not ok[i]:
            i += 1
            continue
        j, last, miss = i, i, 0
        while j + 1 < len(rows) and (ok[j + 1] or miss < tol):
            j += 1
            miss = 0 if ok[j] else miss + 1
            if ok[j]:
                last = j
        a, b = rows[i][0], rows[last][0] + 1 / fps
        if b - a >= min_len:
            seg = [r for t, r in rows[i:last + 1] if r]
            out.append((a, b, np.median([r["cx"] for r in seg]),
                        np.median([r["eyes"] for r in seg]), max(r["chin"] for r in seg)))
        i = last + 1
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--src", required=True)
    ap.add_argument("--range", action="append", required=True, help="a:b source seconds (repeatable)")
    ap.add_argument("--region", nargs=4, type=float, default=[0, 0, 1, 1], metavar=("X0", "Y0", "X1", "Y1"))
    ap.add_argument("--fps", type=float, default=4)
    ap.add_argument("--max-eyes", type=float, default=0.42)
    ap.add_argument("--max-chin", type=float, default=0.70, help="keep under the burned-in band")
    ap.add_argument("--min-len", type=float, default=3.0)
    args = ap.parse_args()
    print(f"runs: eyes on lens, eyes <= {args.max_eyes}, chin <= {args.max_chin}, >= {args.min_len}s")
    for r in args.range:
        a, b = (float(v) for v in r.split(":"))
        rows = scan(args.src, a, b, args.region, args.fps)
        found = runs_of(rows, args.max_eyes, args.max_chin, args.min_len, args.fps)
        for s, e, cx, ey, ch in found:
            print(f"  {s:8.2f}-{e:8.2f}  {e - s:4.1f}s   cx {cx:.3f}  eyes {ey:.3f}  chin max {ch:.3f}")
        if not found:
            print(f"  {a:.0f}-{b:.0f}: no run passes")


if __name__ == "__main__":
    main()
