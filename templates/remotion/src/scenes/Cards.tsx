import React from 'react';
import {AbsoluteFill, Img, staticFile, useCurrentFrame} from 'remotion';
import {COLORS, EASE, S, TYPE_FAMILY} from '../theme';
import {KineticLine, DrawRule, Grain, Grid, Marks, Meter, Micro, Vignette} from '../lib/atoms';
import {clamp, ease, fadeIn} from '../lib/anim';
import {BEAT, CARD, HANDLE, IDENTITY} from '../data/timeline';

/** Colour a word red when it appears in CARD.accent. Punctuation is ignored. */
const tint = (token: string) => {
  const key = token.replace(/[^\p{L}\p{N}]/gu, '').toLowerCase();
  return CARD.accent.some((a) => a.toLowerCase() === key) ? COLORS.red : undefined;
};

const QuoteLine: React.FC<{text: string}> = ({text}) => (
  <>
    {text.split(/(\s+)/).map((part, i) =>
      !part.trim() ? (
        <span key={i}>{part}</span>
      ) : (
        <span key={i} style={{color: tint(part)}}>
          {part}
        </span>
      ),
    )}
  </>
);

/**
 * THE PULL-QUOTE CARD — the cold-open line again, but set as a quiet, fully
 * punctuated quotation on paper. The film lands, it does not shout.
 */
export const SignatureCard: React.FC = () => {
  const frame = useCurrentFrame();
  const b = BEAT.card;
  const inP = fadeIn(frame, b.start + 1, 5);

  return (
    <AbsoluteFill style={{background: COLORS.bone}}>
      <div
        style={{
          position: 'absolute',
          left: S.gutter,
          right: S.gutter,
          top: 78,
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
        }}
      >
        <Img
          src={staticFile('media/rollup-logo-ink.png')}
          style={{height: 46, width: 'auto', display: 'block', opacity: 0.8}}
        />
        <Micro color={COLORS.ink} size={30} tracking={0.24} style={{opacity: 0.62}}>
          {IDENTITY.name} / {IDENTITY.company}
        </Micro>
      </div>

      <div
        style={{
          position: 'absolute',
          left: 0,
          right: 0,
          top: 300,
          textAlign: 'center',
          opacity: inP,
          transform: `scale(${1.012 - 0.012 * clamp((frame - b.start) / (b.end - b.start))})`,
        }}
      >
        <div
          style={{
            fontFamily: TYPE_FAMILY.serif,
            fontSize: CARD.size,
            lineHeight: 1.08,
            letterSpacing: '-0.022em',
            color: COLORS.ink,
          }}
        >
          {CARD.lines.map((line, i) => (
            <div key={i}>
              <KineticLine frame={frame} at={b.start + 1 + i * 4} dur={15}>
                <QuoteLine text={line} />
              </KineticLine>
            </div>
          ))}
        </div>
      </div>

      <div
        style={{
          position: 'absolute',
          left: 0,
          right: 0,
          top: CARD.attributionTop,
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          gap: 26,
          opacity: fadeIn(frame, b.start + 18, 8),
        }}
      >
        <div style={{width: 108, height: 3, background: COLORS.red}} />
        <Micro color={COLORS.ink} size={30} tracking={0.24} style={{opacity: 0.78}}>
          {IDENTITY.name} — {IDENTITY.company}
        </Micro>
      </div>
    </AbsoluteFill>
  );
};

/** END CARD — the show's own ground, the announcement, and where to find it. */
export const Outro: React.FC = () => {
  const frame = useCurrentFrame();
  const b = BEAT.outro;

  const logoP = ease(frame, b.start + 1, b.start + 14, EASE.outExpo);

  return (
    <AbsoluteFill style={{background: COLORS.ink}}>
      <Grid opacity={0.05} cell={108} />
      <Vignette strength={0.7} />
      <Marks color={COLORS.bone} opacity={0.16} inset={34} len={13} />

      <div style={{position: 'absolute', left: S.gutter, top: 168}}>
        <Img
          src={staticFile('media/rollup-logo.png')}
          style={{
            height: 196,
            width: 'auto',
            display: 'block',
            opacity: logoP,
            transform: `translateY(${(1 - logoP) * 34}px) scale(${1 + 0.03 * clamp((frame - b.start) / (b.end - b.start))})`,
            transformOrigin: 'left center',
          }}
        />
      </div>

      <div style={{position: 'absolute', left: S.gutter, top: 436, right: S.gutter}}>
        <DrawRule frame={frame} at={b.start + 7} dur={16} thickness={3} style={{width: 132}} />

        <div
          style={{
            marginTop: 34,
            fontFamily: TYPE_FAMILY.serif,
            fontSize: 104,
            lineHeight: 1.04,
            letterSpacing: '-0.022em',
            color: COLORS.bone,
          }}
        >
          <KineticLine frame={frame} at={b.start + 11} dur={15}>
            {IDENTITY.announcement}
          </KineticLine>
        </div>

        <div style={{marginTop: 30, opacity: fadeIn(frame, b.start + 20, 9)}}>
          <Micro color={COLORS.bone} size={30} tracking={0.16} style={{textTransform: 'none', opacity: 0.9}}>
            {IDENTITY.name} — {IDENTITY.role}
          </Micro>
        </div>

        <div
          style={{
            marginTop: 26,
            display: 'flex',
            alignItems: 'center',
            gap: 14,
            opacity: fadeIn(frame, b.start + 26, 9) * 0.8,
          }}
        >
          <div style={{width: 8, height: 8, background: COLORS.red}} />
          <Micro color={COLORS.bone} size={30} tracking={0.2} style={{textTransform: 'none'}}>
            {HANDLE}
          </Micro>
        </div>
      </div>

      <Meter color={COLORS.bone} opacity={0.2} height={34} />
      <Grain opacity={0.05} blend="soft-light" />
    </AbsoluteFill>
  );
};
