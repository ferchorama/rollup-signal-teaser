/**
 * SIGNAL — the visual system for the Mustafa / Celestia Labs teaser.
 * Single 1920x1080 master. No vertical cut.
 *
 * Two worlds, one film:
 *   PAPER  — bone ground, ink type, editorial serif. Title cards, pull quotes.
 *   SIGNAL — ink ground, bone type, red accents, cell grid. Footage, chrome.
 *
 * Deliberately does NOT reuse the channel's existing language
 * (yellow highlight boxes, heavy uppercase sans headlines, avatar bug).
 */
import {Easing} from 'remotion';

export const COLORS = {
  ink: '#0B0B0C',
  inkSoft: '#141416',
  bone: '#EFE9DE',
  boneDim: '#C9C0B0',
  paper: '#E6DFD2',
  red: '#E8330F',
  redDeep: '#B72709',
  white: '#F7F4EC',
} as const;

export const TYPE_FAMILY = {
  serif: '"Instrument Serif", Georgia, serif',
  sans: '"Inter Tight", "Inter", system-ui, sans-serif',
} as const;

/** Fixed 1080p geometry + type scale. */
export const S = {
  W: 1920,
  H: 1080,
  gutter: 96,
  /** Legibility floor: nothing on screen is set below this. At 1080p a
   *  28 px label is ~12 pt on a phone, 58 px captions ~26 pt. */
  micro: 28,
  label: 30,
  caption: 58,
  lede: 66,
  quote: 104,
  hero: 200,
  name: 136,
  hair: 1,
} as const;

/** Motion language: everything is either a hard cut or an exponential settle. */
export const EASE = {
  outExpo: Easing.bezier(0.16, 1, 0.3, 1),
  outQuint: Easing.bezier(0.22, 1, 0.36, 1),
  inOutQuart: Easing.bezier(0.76, 0, 0.24, 1),
  inOutExpo: Easing.bezier(0.87, 0, 0.13, 1),
  softIn: Easing.bezier(0.55, 0, 1, 0.45),
} as const;

/** Fonts emitted as @font-face rules by <Typeface/>. */
export const FONT_FILES = [
  {family: 'Instrument Serif', file: 'instrument-serif-400-normal.woff2', weight: '400', style: 'normal'},
  {family: 'Instrument Serif', file: 'instrument-serif-400-italic.woff2', weight: '400', style: 'italic'},
  // Inter Tight ships as one variable file covering the whole weight axis
  {family: 'Inter Tight', file: 'inter-tight-400-normal.woff2', weight: '100 900', style: 'normal'},
] as const;
