import React from 'react';
import {useCurrentFrame} from 'remotion';
import {COLORS, EASE, S, TYPE_FAMILY} from '../theme';
import {Micro} from '../lib/atoms';
import {clamp, fadeIn} from '../lib/anim';
import {
  BEAT,
  IDENTITY,
  LAYOUT,
  SLATES,
  Slate as SlateSpec,
} from '../data/timeline';

/**
 * One sentence per plate.
 *
 * The old full-width bands left a wide empty strip under the picture. These
 * plates are sized to their own text, so there is no dead area, and they are
 * strictly sequential — a plate wipes in, holds, and wipes out before the next
 * one exists, so nothing ever overlaps.
 */
const Plate: React.FC<{frame: number; spec: SlateSpec}> = ({frame, spec}) => {
  const {from, to, label, lines, sub, tone, size, align = 'left'} = spec;
  const dur = to - from;

  // in: wipe from the left. out: wipe to the right. Both quick, both on rails.
  const inP = EASE.outExpo(clamp((frame - from) / 10));
  const outP = EASE.inOutExpo(clamp((frame - (to - 8)) / 8));
  const wipeIn = (1 - inP) * 100;
  const wipeOut = outP * 100;

  const ink = tone === 'ink';
  const bg = ink ? COLORS.ink : COLORS.bone;
  const fg = ink ? COLORS.bone : COLORS.ink;

  // a slow lateral drift while the plate is held, so the hold is never static
  const held = clamp((frame - from) / Math.max(dur, 1));
  const drift = -10 * held;

  return (
    <div
      style={{
        position: 'absolute',
        // column layout: plates live in the copy column and can never reach the
        // picture box (edl.py asserts the geometry); full layout: the old band
        left: LAYOUT.boxLeft > 0 ? LAYOUT.colPad : S.gutter,
        right: LAYOUT.boxLeft > 0 ? S.W - LAYOUT.boxLeft + LAYOUT.colGap : S.gutter,
        bottom: LAYOUT.boxLeft > 0 ? LAYOUT.plateBottom : 92,
        display: 'flex',
        justifyContent: align === 'center' ? 'center' : 'flex-start',
        pointerEvents: 'none',
      }}
    >
      <div
        style={{
          display: 'inline-block',
          background: bg,
          padding: '26px 44px 30px 44px',
          borderLeft: `6px solid ${COLORS.red}`,
          clipPath: `inset(0 ${Math.max(wipeIn, wipeOut)}% 0 0)`,
          transform: `translateX(${drift}px)`,
          maxWidth: LAYOUT.boxLeft > 0 ? LAYOUT.boxLeft - LAYOUT.colPad - LAYOUT.colGap : 1560,
          boxSizing: 'border-box',
        }}
      >
        {label ? (
          <div style={{display: 'flex', alignItems: 'center', gap: 12, marginBottom: 16}}>
            <div style={{width: 11, height: 11, background: COLORS.red}} />
            <Micro color={fg} size={28} tracking={0.24} style={{opacity: 0.8}}>
              {label}
            </Micro>
          </div>
        ) : null}

        {lines.map((line, i) => {
          const p = EASE.outExpo(clamp((frame - (from + 3 + i * 3)) / 12));
          return (
            <div
              key={i}
              style={{
                fontFamily: TYPE_FAMILY.serif,
                fontSize: size,
                lineHeight: 1.08,
                letterSpacing: '-0.018em',
                color: fg,
                overflow: 'hidden',
                paddingBottom: '0.06em',
              }}
            >
              <div
                style={{
                  transform: `translateY(${(1 - p) * 105}%)`,
                  willChange: 'transform',
                }}
              >
                {line}
              </div>
            </div>
          );
        })}

        {sub ? (
          <div style={{marginTop: 14, opacity: fadeIn(frame, from + 8, 10)}}>
            <Micro color={fg} size={30} tracking={0.24} style={{opacity: 0.8}}>
              {sub}
            </Micro>
          </div>
        ) : null}
      </div>
    </div>
  );
};

export const Slates: React.FC = () => {
  const frame = useCurrentFrame();
  const active = SLATES.find((s) => frame >= s.from && frame < s.to);
  if (!active) return null;
  return <Plate frame={frame} spec={active} />;
};
