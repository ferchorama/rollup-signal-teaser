/** Small pure helpers for the SIGNAL motion language. */
import {EASE} from '../theme';

export const clamp = (v: number, lo = 0, hi = 1) => Math.min(Math.max(v, lo), hi);

/** 0..1 progress of `frame` through [from, to). */
export const norm = (frame: number, from: number, to: number) =>
  clamp((frame - from) / Math.max(to - from, 1));

/** Eased 0..1 over a window. */
export const ease = (
  frame: number,
  from: number,
  to: number,
  easing: (t: number) => number = EASE.outExpo,
) => easing(norm(frame, from, to));

/**
 * Hard cut: 1 from `at` onward, 0 before. The system's default reveal —
 * things arrive, they do not fade in.
 */
export const cut = (frame: number, at: number) => (frame >= at ? 1 : 0);

/** Fade in over `dur` frames beginning at `at`, then hold. */
export const fadeIn = (frame: number, at: number, dur = 6) =>
  clamp((frame - at) / Math.max(dur, 1));

/** Trapezoid: in over `inDur`, hold, out over `outDur`. */
export const window01 = (
  frame: number,
  at: number,
  until: number,
  inDur = 8,
  outDur = 8,
) => Math.min(fadeIn(frame, at, inDur), 1 - fadeIn(frame, until - outDur, outDur));

/** Deterministic 1-D noise, for hand-held jitter. No Math.random in render. */
export const hash = (n: number) => {
  const s = Math.sin(n * 127.1 + 311.7) * 43758.5453;
  return s - Math.floor(s);
};

/** Smooth + continuous jitter around 0. */
export const jitter = (frame: number, amp: number, seed = 0) => {
  const a = hash(Math.floor(frame / 2) + seed * 13.7) - 0.5;
  const b = hash(Math.floor(frame / 2) + seed * 13.7 + 71.3) - 0.5;
  return {x: a * amp, y: b * amp};
};

/** Scrolling waveform history: value `i` frames ago. */
export const history = (frame: number, back: number) => Math.max(frame - back, 0);
