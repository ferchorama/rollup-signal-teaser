import React from 'react';
import {AbsoluteFill, Audio, Sequence, staticFile, useCurrentFrame} from 'remotion';
import {COLORS, S} from './theme';
import {Grain, Grid, Typeface, Vignette} from './lib/atoms';
import {clamp} from './lib/anim';
import {BEAT, LAYOUT, SEG, SEGMENTS, SOURCE, srcFrame} from './data/timeline';
import {Hook} from './scenes/Hook';
import {Chrome, Footage} from './scenes/Room';
import {Slates} from './scenes/Slate';
import {Outro, SignatureCard} from './scenes/Cards';

/**
 * A video slice placed on the absolute timeline, inside the PICTURE BOX.
 *
 * LAYOUT 'column' puts the picture in a box on the right and the copy in its own
 * ink column on the left, so a plate can never cover a person. LAYOUT 'full' is
 * the original full-bleed frame.
 *
 * Framing: `cx`/`cy` = the subject's centre in SOURCE fractions (0..1). The
 * picture is placed so that point sits in the middle of the box, then clamped so
 * no edge of the box can ever show the ground. Without cx/cy, the legacy
 * `xAnchor`/`yAnchor` pans (fraction of the overflow, +1 = left/top edge) apply.
 */
const Cut: React.FC<{
  from: number;
  duration: number;
  startFrom: number;
  scaleFrom?: number;
  scaleTo?: number;
  xAnchor?: number;
  yAnchor?: number;
  cx?: number | null;
  cy?: number | null;
  /** picture window height: < 1080 leaves ink below, so a face can sit high
   *  without zooming past a burned-in lower third */
  bh?: number;
}> = ({from, duration, startFrom, scaleFrom = 1.0, scaleTo = 1.05, xAnchor = 0, yAnchor = 0, cx = null, cy = null, bh = S.H}) => {
  const frame = useCurrentFrame();
  const p = clamp((frame - from) / duration);
  const scale = scaleFrom + (scaleTo - scaleFrom) * p;
  const boxL = LAYOUT.boxLeft;
  const boxW = S.W - boxL;
  const vw = S.W * scale;
  const vh = S.H * scale;
  let left: number;
  let top: number;
  if (cx !== null && cy !== null) {
    left = boxW / 2 - cx * vw;
    top = bh / 2 - cy * vh;
  } else {
    left = (boxW - vw) / 2 + (xAnchor * (vw - boxW)) / 2;
    top = (bh - vh) / 2 + (yAnchor * (vh - bh)) / 2;
  }
  left = Math.min(0, Math.max(boxW - vw, left));
  top = Math.min(0, Math.max(bh - vh, top));

  return (
    <Sequence from={from} durationInFrames={duration} name={`cut ${from}`}>
      <div style={{position: 'absolute', left: boxL, top: 0, width: boxW, height: S.H, overflow: 'hidden', background: COLORS.ink}}>
        <div style={{position: 'absolute', left: 0, top: 0, width: boxW, height: bh, overflow: 'hidden'}}>
          <div style={{position: 'absolute', left, top, width: vw, height: vh}}>
            <Footage startFrom={startFrom} src={SOURCE} />
          </div>
          <AbsoluteFill style={{pointerEvents: 'none'}}>
            <Vignette strength={0.42} />
            <Grain opacity={0.075} blend="overlay" />
          </AbsoluteFill>
        </div>
        {bh < S.H ? (
          // the window's lower edge: the same red rule that divides column and picture
          <div style={{position: 'absolute', left: 0, top: bh, width: boxW, height: 4, background: COLORS.red}} />
        ) : null}
      </div>
    </Sequence>
  );
};

/** The copy column: the ink ground the plates live on, beside the picture box. */
const Column: React.FC = () => {
  if (LAYOUT.boxLeft <= 0) return null;
  return (
    <div style={{position: 'absolute', left: 0, top: 0, width: LAYOUT.boxLeft, height: S.H, background: COLORS.ink, overflow: 'hidden'}}>
      <Grid opacity={0.05} cell={108} />
      <Grain opacity={0.05} blend="soft-light" />
      <div style={{position: 'absolute', right: 0, top: 0, width: 4, height: S.H, background: COLORS.red}} />
    </div>
  );
};

export const Film: React.FC = () => {
  const frame = useCurrentFrame();

  const inRoom = SEGMENTS.some((g) => frame >= g.from && frame < g.to);

  return (
    <AbsoluteFill style={{background: COLORS.ink}}>
      <Typeface />

      {/* ---- picture: every room segment, framing from edit.json ---- */}
      {SEGMENTS.map((g) => (
        <Cut
          key={g.id}
          from={g.from}
          duration={g.to - g.from}
          startFrom={srcFrame(g.src)}
          scaleFrom={g.s0}
          scaleTo={g.s1}
          xAnchor={g.x}
          yAnchor={g.y}
          cx={g.cx}
          cy={g.cy}
          bh={g.bh}
        />
      ))}

      {inRoom && <Column />}

      {/* ---- interface ---- */}
      {inRoom && <Chrome />}
      <Slates />

      {/* ---- paper + end ---- */}
      {frame < SEG.hook.to + 8 && <Hook />}
      {frame >= BEAT.card.start && frame < BEAT.card.end && <SignatureCard />}
      {frame >= BEAT.outro.start && <Outro />}

      {/* ---- audio: one mastered track, frame 0 = t0 ---- */}
      <Audio src={staticFile('media/score.wav')} />
    </AbsoluteFill>
  );
};
