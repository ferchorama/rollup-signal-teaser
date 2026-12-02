import React, {useEffect, useState} from 'react';
import {AbsoluteFill, continueRender, delayRender, interpolate, staticFile, useCurrentFrame} from 'remotion';
import {COLORS, FONT_FILES, S, TYPE_FAMILY} from '../theme';
import {clamp, fadeIn, hash} from './anim';
import {EASE} from '../theme';
import {rmsAt} from '../data/audio';

/* ------------------------------------------------------------------ typeface */

const FONT_CSS = FONT_FILES.map(
  (f) => `@font-face{font-family:'${f.family}';src:url('${staticFile(
    `fonts/${f.file}`,
  )}') format('woff2');font-weight:${f.weight};font-style:${f.style};font-display:block;}`,
).join('\n');

/** Injects the @font-face rules and holds the render until they are usable. */
export const Typeface: React.FC = () => {
  const [handle] = useState(() => delayRender('SIGNAL typefaces'));
  useEffect(() => {
    const specs = [
      '400 100px "Instrument Serif"',
      'italic 400 100px "Instrument Serif"',
      '400 100px "Inter Tight"',
      '500 100px "Inter Tight"',
      '600 100px "Inter Tight"',
      '700 100px "Inter Tight"',
    ];
    Promise.all(specs.map((s) => document.fonts.load(s)))
      .then(() => document.fonts.ready)
      .then(() => continueRender(handle))
      .catch(() => continueRender(handle));
  }, [handle]);
  return <style dangerouslySetInnerHTML={{__html: FONT_CSS}} />;
};

/* ------------------------------------------------------------------ texture */

/** Tiled monochrome grain. Offset steps every 2 frames so it shimmers like film. */
export const Grain: React.FC<{opacity?: number; blend?: 'overlay' | 'soft-light' | 'normal'}> = ({
  opacity = 0.08,
  blend = 'overlay',
}) => {
  const frame = useCurrentFrame();
  const ox = Math.floor(hash(frame) * 4) * 64;
  const oy = Math.floor(hash(frame + 99) * 4) * 64;
  return (
    <AbsoluteFill
      style={{
        backgroundImage: `url(${staticFile('media/grain.png')})`,
        backgroundRepeat: 'repeat',
        backgroundPosition: `${ox}px ${oy}px`,
        opacity,
        mixBlendMode: blend,
        pointerEvents: 'none',
      }}
    />
  );
};

/** Faint cell grid — the "data availability" motif. */
export const Grid: React.FC<{opacity?: number; cell?: number; color?: string}> = ({
  opacity = 0.055,
  cell = 120,
  color = COLORS.bone,
}) => (
  <AbsoluteFill
    style={{
      backgroundImage: `linear-gradient(to right, ${color} 1px, transparent 1px),
                        linear-gradient(to bottom, ${color} 1px, transparent 1px)`,
      backgroundSize: `${cell}px ${cell}px`,
      opacity,
      pointerEvents: 'none',
    }}
  />
);

/** Edge vignette — keeps type legible without a hard box. */
export const Vignette: React.FC<{strength?: number}> = ({strength = 0.55}) => (
  <AbsoluteFill
    style={{
      background: `radial-gradient(ellipse 78% 72% at 50% 46%, rgba(0,0,0,0) 40%, rgba(8,8,10,${strength}) 100%)`,
      pointerEvents: 'none',
    }}
  />
);

/** Four crop marks. Cheap specimen-page furniture. */
export const Marks: React.FC<{color?: string; opacity?: number; inset?: number; len?: number}> = ({
  color = COLORS.bone,
  opacity = 0.28,
  inset = 40,
  len = 16,
}) => {
  const common: React.CSSProperties = {position: 'absolute', background: color, opacity};
  const v = (x: number, y: number, w: number, h: number): React.CSSProperties => ({
    ...common,
    left: x,
    top: y,
    width: w,
    height: h,
  });
  return (
    <>
      <div style={v(inset, inset, len, 1)} />
      <div style={v(inset, inset, 1, len)} />
      <div style={v(S.W - inset - len, inset, len, 1)} />
      <div style={v(S.W - inset - 1, inset, 1, len)} />
      <div style={v(inset, S.H - inset - 1, len, 1)} />
      <div style={v(inset, S.H - inset - len, 1, len)} />
      <div style={v(S.W - inset - len, S.H - inset - 1, len, 1)} />
      <div style={v(S.W - inset - 1, S.H - inset - len, 1, len)} />
    </>
  );
};

/* ------------------------------------------------------------------ meter */

/** Scrolling RMS history along the bottom edge. Newest sample at the right. */
export const Meter: React.FC<{
  color?: string;
  height?: number;
  opacity?: number;
  bars?: number;
  playhead?: string | null;
}> = ({color = COLORS.bone, height = 44, opacity = 0.34, bars = 120, playhead = COLORS.red}) => {
  const frame = useCurrentFrame();
  const pitch = S.W / bars;
  return (
    <div
      style={{
        position: 'absolute',
        left: 0,
        right: 0,
        bottom: 0,
        height,
        display: 'flex',
        alignItems: 'flex-end',
        gap: 0,
        opacity,
        pointerEvents: 'none',
      }}
    >
      {Array.from({length: bars}).map((_, i) => {
        const v = rmsAt(frame - (bars - 1 - i));
        const h = Math.max(2, v * height);
        const isHead = i >= bars - 6;
        return (
          <div
            key={i}
            style={{
              width: pitch * 0.62,
              marginLeft: pitch * 0.19,
              height: h,
              background: isHead && playhead ? playhead : color,
              opacity: isHead ? 0.9 : 0.55 + v * 0.45,
            }}
          />
        );
      })}
    </div>
  );
};

/* ------------------------------------------------------------------ words */

export const Micro: React.FC<{
  children: React.ReactNode;
  color?: string;
  size?: number;
  tracking?: number;
  weight?: number;
  style?: React.CSSProperties;
}> = ({children, color = COLORS.bone, size = S.micro, tracking = 0.24, weight = 600, style}) => (
  <div
    style={{
      fontFamily: TYPE_FAMILY.sans,
      fontSize: size,
      fontWeight: weight,
      letterSpacing: `${tracking}em`,
      textTransform: 'uppercase',
      color,
      lineHeight: 1,
      ...style,
    }}
  >
    {children}
  </div>
);

export const Rule: React.FC<{
  color?: string;
  thickness?: number;
  width?: number | string;
  style?: React.CSSProperties;
}> = ({color = COLORS.bone, thickness = 1, width = '100%', style}) => (
  <div style={{background: color, height: thickness, width, ...style}} />
);

/** A rule that draws itself from the left. */
export const DrawRule: React.FC<{
  frame: number;
  at: number;
  dur?: number;
  color?: string;
  thickness?: number;
  style?: React.CSSProperties;
}> = ({frame, at, dur = 14, color = COLORS.red, thickness = 3, style}) => {
  const p = clamp((frame - at) / dur);
  return (
    <div
      style={{
        background: color,
        height: thickness,
        width: `${p * 100}%`,
        transformOrigin: 'left center',
        ...style,
      }}
    />
  );
};

/** Letter-spaced caps that reveal on a per-character stagger. */
export const Stagger: React.FC<{
  text: string;
  frame: number;
  at: number;
  per?: number;
  style?: React.CSSProperties;
}> = ({text, frame, at, per = 1.6, style}) => (
  <span style={{display: 'inline-flex', ...style}}>
    {text.split('').map((ch, i) => {
      const o = fadeIn(frame, at + i * per, 3);
      return (
        <span
          key={i}
          style={{
            opacity: o,
            transform: `translateY(${interpolate(o, [0, 1], [6, 0])}px)`,
            display: 'inline-block',
            whiteSpace: 'pre',
          }}
        >
          {ch}
        </span>
      );
    })}
  </span>
);

/* ------------------------------------------------------------------ motion */

/**
 * Masked reveal: the line is clipped and slides up from below its own box.
 * Used instead of a plain fade so every entrance reads as movement.
 */
export const KineticLine: React.FC<{
  frame: number;
  at: number;
  dur?: number;
  children: React.ReactNode;
  style?: React.CSSProperties;
}> = ({frame, at, dur = 13, children, style}) => {
  const p = EASE.outExpo(clamp((frame - at) / dur));
  return (
    <span
      style={{
        display: 'inline-block',
        overflow: 'hidden',
        verticalAlign: 'bottom',
        paddingBottom: '0.1em',
        marginBottom: '-0.1em',
        ...style,
      }}
    >
      <span
        style={{
          display: 'inline-block',
          transform: `translateY(${(1 - p) * 108}%)`,
          willChange: 'transform',
        }}
      >
        {children}
      </span>
    </span>
  );
};

/**
 * Running tick strip. Continuous horizontal drift so the frame is never
 * completely still during a hold — reads as a scanner marking time.
 */
export const Ticks: React.FC<{
  frame: number;
  width?: number;
  gap?: number;
  height?: number;
  speed?: number;
  color?: string;
  opacity?: number;
  style?: React.CSSProperties;
}> = ({frame, width = S.W, gap = 38, height = 7, speed = 0.35, color = COLORS.bone, opacity = 0.3, style}) => {
  const offset = (frame * speed) % gap;
  const count = Math.ceil(width / gap) + 1;
  return (
    <div
      style={{
        width,
        height,
        position: 'relative',
        overflow: 'hidden',
        opacity,
        pointerEvents: 'none',
        ...style,
      }}
    >
      {Array.from({length: count}).map((_, i) => (
        <div
          key={i}
          style={{
            position: 'absolute',
            left: i * gap - offset,
            top: 0,
            width: 1,
            height,
            background: color,
          }}
        />
      ))}
    </div>
  );
};

/** A rule that sweeps from one side to the other, used as a graphic wipe. */
export const SweepRule: React.FC<{
  frame: number;
  at: number;
  dur?: number;
  color?: string;
  thickness?: number;
  style?: React.CSSProperties;
}> = ({frame, at, dur = 10, color = COLORS.red, thickness = 4, style}) => {
  const p = EASE.inOutExpo(clamp((frame - at) / dur));
  if (p <= 0) return null;
  return (
    <div
      style={{
        position: 'absolute',
        background: color,
        height: thickness,
        width: `${p * 100}%`,
        ...style,
      }}
    />
  );
};
