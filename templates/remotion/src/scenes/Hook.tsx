import React from 'react';
import {AbsoluteFill, Img, staticFile, useCurrentFrame} from 'remotion';
import {COLORS, EASE, S, TYPE_FAMILY} from '../theme';
import {KineticLine, Micro, Rule, SweepRule} from '../lib/atoms';
import {ease, fadeIn} from '../lib/anim';
import {HOOK} from '../data/timeline';

/** Inline word that occupies layout space before it is spoken. */
const W: React.FC<{
  children: React.ReactNode;
  frame: number;
  at: number;
}> = ({children, frame, at}) => {
  const o = fadeIn(frame, at, 4);
  return (
    <span
      style={{
        opacity: o,
        display: 'inline-block',
        whiteSpace: 'pre',
        transform: `translateY(${(1 - o) * 30}px)`,
      }}
    >
      {children}
    </span>
  );
};

/**
 * COLD OPEN — the payoff line, ripped out of context and set as a magazine
 * cover on bone paper. Everything arrives on the spoken word, behind a mask.
 *
 * All copy and every cue frame comes from `HOOK` in data/timeline.ts, which the
 * EDL generator derives from the transcript. Nothing here is hard-coded.
 */
export const Hook: React.FC = () => {
  const frame = useCurrentFrame();

  const paperIn = frame >= 1;
  const lift = ease(frame, HOOK.cut - 2, HOOK.cut + 7, EASE.inOutExpo);
  const flashP = frame >= HOOK.flash ? Math.max(0, 1 - (frame - HOOK.flash) / 4) : 0;
  const drift = frame < HOOK.cut ? (frame / Math.max(HOOK.cut, 1)) * -10 : -10;

  return (
    <AbsoluteFill style={{background: COLORS.ink, transform: `translateY(${-lift * S.H}px)`}}>
      {paperIn && (
        <AbsoluteFill style={{background: COLORS.bone}}>
          <div style={{position: 'absolute', left: S.gutter, top: 62, right: S.gutter}}>
            <div style={{display: 'flex', justifyContent: 'space-between', alignItems: 'center'}}>
              <Img
                src={staticFile('media/rollup-logo-ink.png')}
                style={{height: 58, width: 'auto', display: 'block'}}
              />
              <Micro color={COLORS.ink} size={30} tracking={0.24} style={{opacity: 0.62}}>
                {HOOK.meta}
              </Micro>
            </div>
            <Rule color={COLORS.ink} thickness={1} style={{marginTop: 20, opacity: 0.28}} />
          </div>

          <div
            style={{
              position: 'absolute',
              left: 120,
              top: 322,
              transform: `translateY(${drift}px)`,
            }}
          >
            <div
              style={{
                fontFamily: TYPE_FAMILY.serif,
                fontStyle: 'italic',
                fontSize: 78,
                lineHeight: 1.1,
                color: COLORS.ink,
                opacity: 0.72,
                letterSpacing: '-0.005em',
              }}
            >
              {HOOK.words.map((w, i) => (
                <W key={i} frame={frame} at={w.at}>
                  {w.w}
                  {i < HOOK.words.length - 1 ? ' ' : ''}
                </W>
              ))}
            </div>

            <div
              style={{
                fontFamily: TYPE_FAMILY.serif,
                fontSize: S.hero,
                lineHeight: 0.94,
                color: COLORS.ink,
                letterSpacing: '-0.025em',
                marginTop: 18,
              }}
            >
              <KineticLine frame={frame} at={HOOK.hero.at} dur={16}>
                {HOOK.hero.w}
              </KineticLine>
            </div>

            <div
              style={{
                fontFamily: TYPE_FAMILY.serif,
                fontSize: S.hero,
                lineHeight: 0.94,
                letterSpacing: '-0.025em',
                marginTop: 0,
                whiteSpace: 'nowrap',
              }}
            >
              <span
                style={{
                  fontStyle: 'italic',
                  fontSize: 74,
                  // the hero line's -0.025em resolves on its 200 px parent (-5 px/glyph)
                  // and crushes this italic phrase; give it the lede's own tracking
                  letterSpacing: '-0.005em',
                  color: COLORS.ink,
                  opacity: 0.7,
                  marginRight: 26,
                  verticalAlign: 'baseline',
                  display: 'inline-block',
                  
                }}
              >
                {/* spaces sit BETWEEN the word boxes: a trailing space inside an
                    inline-block collapses, and the phrase reads as one long word */}
                {HOOK.and.words.map((w, i) => (
                  <React.Fragment key={i}>
                    {i > 0 ? ' ' : null}
                    <W frame={frame} at={w.at}>
                      {w.w}
                    </W>
                  </React.Fragment>
                ))}
              </span>
              <span style={{color: COLORS.red, verticalAlign: 'baseline'}}>
                <KineticLine frame={frame} at={HOOK.power.at} dur={13}>
                  {HOOK.power.w}
                </KineticLine>
              </span>
            </div>
          </div>

          {/* a red rule tears across the page as the cold open ends */}
          <SweepRule
            frame={frame}
            at={HOOK.cut - 6}
            dur={9}
            thickness={6}
            style={{position: 'absolute', left: 0, top: 806, height: 6}}
          />

          <div
            style={{
              position: 'absolute',
              left: 120,
              bottom: 96,
              display: 'flex',
              alignItems: 'center',
              gap: 18,
              opacity: fadeIn(frame, HOOK.power.at + 2, 8),
              transform: `translateX(${(1 - fadeIn(frame, HOOK.power.at + 2, 12)) * -24}px)`,
            }}
          >
            <div style={{width: 54, height: 2, background: COLORS.ink, opacity: 0.5}} />
            <Micro color={COLORS.ink} size={30} tracking={0.22} style={{opacity: 0.75}}>
              {HOOK.attribution}
            </Micro>
          </div>
        </AbsoluteFill>
      )}

      {flashP > 0 && <AbsoluteFill style={{background: COLORS.red, opacity: flashP * 0.62}} />}
    </AbsoluteFill>
  );
};
