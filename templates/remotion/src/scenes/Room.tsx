import React from 'react';
import {AbsoluteFill, Img, OffthreadVideo, staticFile, useCurrentFrame} from 'remotion';
import {COLORS, S} from '../theme';
import {Marks, Meter, Micro, Rule, Ticks} from '../lib/atoms';
import {IDENTITY} from '../data/timeline';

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
