import React from 'react';
import {Composition} from 'remotion';
import {Film} from './Film';
import {TOTAL_FRAMES} from './data/timeline';
import {COLORS, S} from './theme';
import {Grid, Marks, Vignette} from './lib/atoms';
import {BEAT, SEG} from './data/timeline';

/**
 * A safe-zone / alignment overlay for authoring. Not part of any render.
 */
const Guides: React.FC = () => (
  <div style={{width: S.W, height: S.H, background: COLORS.ink, position: 'relative'}}>
    <Grid opacity={0.14} cell={120} />
    <Vignette strength={0.2} />
    <Marks color={COLORS.red} opacity={0.6} inset={34} len={16} />
    {/* safe margins */}
    <div style={{position: 'absolute', inset: 48, border: `1px solid ${COLORS.red}`, opacity: 0.35}} />
    <div style={{position: 'absolute', inset: 96, border: `1px dashed ${COLORS.bone}`, opacity: 0.22}} />
    {/* title-safe thirds */}
    {[1, 2].map((i) => (
      <div
        key={`v${i}`}
        style={{position: 'absolute', left: (S.W / 3) * i, top: 0, bottom: 0, width: 1, background: COLORS.bone, opacity: 0.14}}
      />
    ))}
    {[1, 2].map((i) => (
      <div
        key={`h${i}`}
        style={{position: 'absolute', top: (S.H / 3) * i, left: 0, right: 0, height: 1, background: COLORS.bone, opacity: 0.14}}
      />
    ))}
    <div style={{position: 'absolute', left: 60, bottom: 60, color: COLORS.bone, fontFamily: 'monospace', fontSize: 22, opacity: 0.9}}>
      {SEG.hook.from} hook · {SEG.take.from} take · {SEG.quote.from} quote ·{' '}
      {BEAT.card.start} card · {SEG.outro.from} outro · {TOTAL_FRAMES} end
    </div>
  </div>
);

export const Root: React.FC = () => (
  <>
    <Composition
      id="Signal"
      component={Film}
      durationInFrames={TOTAL_FRAMES}
      fps={30}
      width={S.W}
      height={S.H}
    />
    <Composition id="SignalGuides" component={Guides} durationInFrames={1} fps={30} width={S.W} height={S.H} />
  </>
);
