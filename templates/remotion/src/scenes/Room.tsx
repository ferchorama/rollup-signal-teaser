import React from 'react';
import {AbsoluteFill, Img, OffthreadVideo, staticFile, useCurrentFrame} from 'remotion';
import {COLORS, S, TYPE_FAMILY} from '../theme';
import {Marks, Meter, Micro, Rule, Ticks} from '../lib/atoms';
import {IDENTITY, LAYOUT, SEGMENTS} from '../data/timeline';

/* ------------------------------------------------------------------ footage */

/** A slice of the take. Frame 0 of this component is the cut's first frame. */
export const Footage: React.FC<{startFrom: number; src: string}> = ({startFrom, src}) => (
  <OffthreadVideo
    src={staticFile(src)}
    startFrom={startFrom}
    muted
    style={{width: '100%', height: '100%', objectFit: 'cover'}}
  />
);

/* ------------------------------------------------------------------ chrome */

/**
 * The running interface: lockup, credit line, hairline, tick strip, crop marks
 * and the audio-driven RMS trace. The compact top vignette exists only so the
 * white lockup survives a bright wall — a tall scrim reads as a visible band.
 */
export const Chrome: React.FC<{opacity?: number; accent?: string}> = ({
  opacity = 1,
  accent = COLORS.bone,
}) => {
  const frame = useCurrentFrame();
  if (LAYOUT.boxLeft > 0) {
    // COLUMN layout: lockup + a standing identity block in the copy column, so every
    // plate can carry speech and nothing but hairlines is drawn over the picture.
    const colW = LAYOUT.boxLeft - LAYOUT.colPad - LAYOUT.colGap;
    // whoever is speaking in this segment: the guest, or the host on a host segment
    const seg = SEGMENTS.find((g) => frame >= g.from && frame < g.to);
    const who = seg ? seg.speaker : {name: IDENTITY.name, role: IDENTITY.role};
    const enter = seg ? Math.min(1, (frame - seg.enter) / 8) : 1;  // once per segment, not per piece
    return (
      <AbsoluteFill style={{opacity, pointerEvents: 'none'}}>
        <div style={{position: 'absolute', left: LAYOUT.colPad, top: 64, width: colW}}>
          <Img src={staticFile('media/rollup-logo.png')} style={{height: 54, width: 'auto', display: 'block'}} />
          <Rule color={accent} thickness={1} style={{marginTop: 22, opacity: 0.22}} />
          <Ticks frame={frame} width={colW} height={7} gap={38} speed={0.4} color={accent} opacity={0.28} style={{marginTop: 6}} />
          <div
            style={{
              marginTop: 44,
              fontFamily: TYPE_FAMILY.serif,
              fontSize: 64,
              lineHeight: 1.0,
              letterSpacing: '-0.018em',
              color: COLORS.bone,
              opacity: enter,
              transform: `translateY(${(1 - enter) * 14}px)`,
            }}
          >
            {who.name}
          </div>
          <div style={{marginTop: 14, display: 'flex', alignItems: 'center', gap: 12, opacity: enter}}>
            <div style={{width: 10, height: 10, background: COLORS.red}} />
            <Micro color={accent} size={28} tracking={0.22} style={{opacity: 0.8}}>
              {who.role}
            </Micro>
          </div>
        </div>
        <Marks color={accent} opacity={0.18} inset={34} len={13} />
        <Meter color={accent} opacity={0.26} height={40} />
      </AbsoluteFill>
    );
  }
  return (
    <AbsoluteFill style={{opacity, pointerEvents: 'none'}}>
      <div
        style={{
          position: 'absolute',
          left: 0,
          right: 0,
          top: 0,
          height: 150,
          background:
            'linear-gradient(to bottom, rgba(6,6,8,0.58) 0%, rgba(6,6,8,0.34) 52%, rgba(6,6,8,0) 100%)',
        }}
      />
      <div style={{position: 'absolute', left: S.gutter, top: 54, right: S.gutter}}>
        <div style={{display: 'flex', justifyContent: 'space-between', alignItems: 'center'}}>
          <Img
            src={staticFile('media/rollup-logo.png')}
            style={{height: 54, width: 'auto', display: 'block'}}
          />
          <Micro
            color={accent}
            size={30}
            tracking={0.24}
            style={{opacity: 0.8, textShadow: '0 2px 14px rgba(0,0,0,0.75), 0 0 2px rgba(0,0,0,0.5)'}}
          >
            {IDENTITY.name} — {IDENTITY.company}
          </Micro>
        </div>
        <Rule color={accent} thickness={1} style={{marginTop: 16, opacity: 0.22}} />
        <Ticks
          frame={frame}
          width={S.W - S.gutter * 2}
          height={7}
          gap={38}
          speed={0.4}
          color={accent}
          opacity={0.28}
          style={{marginTop: 6}}
        />
      </div>
      <Marks color={accent} opacity={0.18} inset={34} len={13} />
      <Meter color={accent} opacity={0.26} height={40} />
    </AbsoluteFill>
  );
};
