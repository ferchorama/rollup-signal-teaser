import React from 'react';
import {AbsoluteFill, Audio, Sequence, staticFile, useCurrentFrame} from 'remotion';
import {COLORS} from './theme';
import {Grain, Typeface, Vignette} from './lib/atoms';
import {clamp} from './lib/anim';
import {BEAT, SEG, SOURCE, srcFrame} from './data/timeline';
import {Hook} from './scenes/Hook';
import {Chrome, Footage} from './scenes/Room';
import {Slates} from './scenes/Slate';
import {Outro, SignatureCard} from './scenes/Cards';

/**
 * A video slice placed on the absolute timeline. Only the OffthreadVideo lives
 * inside a <Sequence>, so its frame 0 lands on `from`; everything else in the
 * film addresses absolute frames.
 *
 * `xAnchor` / `yAnchor` are pans expressed as a fraction of the overflow the
 * scale creates, in [-1, 1]. Framing this way means the picture can never
 * expose an edge, whatever the scale is doing at that frame — a raw pixel
 * offset silently opens a black strip as soon as the zoom is not deep enough.
 */
const Cut: React.FC<{
  from: number;
  duration: number;
  startFrom: number;
  scaleFrom?: number;
  scaleTo?: number;
  xAnchor?: number;
  yAnchor?: number;
}> = ({from, duration, startFrom, scaleFrom = 1.0, scaleTo = 1.05, xAnchor = 0, yAnchor = 0}) => {
  const frame = useCurrentFrame();
  const p = clamp((frame - from) / duration);
  const scale = scaleFrom + (scaleTo - scaleFrom) * p;
  const x = (xAnchor * 1920 * (scale - 1)) / 2;
  const y = (yAnchor * 1080 * (scale - 1)) / 2;

  return (
    <Sequence from={from} durationInFrames={duration} name={`cut ${from}`}>
      <AbsoluteFill style={{background: COLORS.ink, overflow: 'hidden'}}>
        <AbsoluteFill style={{transform: `translate(${x}px, ${y}px) scale(${scale})`}}>
          <Footage startFrom={startFrom} src={SOURCE} />
        </AbsoluteFill>
      </AbsoluteFill>
    </Sequence>
  );
};

export const Film: React.FC = () => {
  const frame = useCurrentFrame();

  const inTake = frame >= SEG.take.from && frame < SEG.take.to;
  const inQuote = frame >= SEG.quote.from && frame < SEG.quote.to;
  const inRoom = inTake || inQuote;

  return (
    <AbsoluteFill style={{background: COLORS.ink}}>
      <Typeface />

      {/* ---- picture: wide, tight ---- */}
      <Cut
        from={SEG.take.from}
        duration={SEG.take.to - SEG.take.from}
        startFrom={srcFrame(SEG.take.src)}
        scaleFrom={1.0}
        scaleTo={1.1}
      />
      <Cut
        from={SEG.quote.from}
        duration={SEG.quote.to - SEG.quote.from}
        startFrom={srcFrame(SEG.quote.src)}
        scaleFrom={1.34}
        scaleTo={1.42}
        xAnchor={1}
        yAnchor={-1}
      />

      {/* ---- film treatment, over the picture only ---- */}
      {inRoom && (
        <AbsoluteFill style={{pointerEvents: 'none'}}>
          <Vignette strength={0.42} />
          <Grain opacity={0.075} blend="overlay" />
        </AbsoluteFill>
      )}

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
