import React from 'react';
import {useCurrentFrame} from 'remotion';
import {appear, countUp, fmt} from '../../utils/appear';
import {BLUE, GRID, MUTED} from '../../theme';

export const NumberCard = ({
  label,
  people,
  permille,
  delay,
  accent = BLUE,
}: {
  label: string;
  people: number;
  permille: number;
  delay: number;
  accent?: string;
}) => {
  const frame = useCurrentFrame();
  const shown = countUp(frame, people, delay, 28);
  return (
    <div
      style={{
        opacity: appear(frame, delay),
        flex: 1,
        display: 'flex',
        flexDirection: 'column',
        justifyContent: 'center',
        background: 'rgba(255,255,255,0.58)',
        border: `2px solid ${GRID}`,
        borderRadius: 32,
        padding: '40px 38px',
        boxShadow: '0 18px 45px rgba(58,48,32,0.08)',
      }}
    >
      <div style={{fontSize: 36, color: MUTED, fontWeight: 700}}>{label}</div>
      <div style={{fontSize: 88, lineHeight: 1.05, fontWeight: 900, marginTop: 16}}>
        约 <span style={{color: accent}}>{shown}</span> 人
      </div>
      <div style={{fontSize: 32, color: MUTED, marginTop: 12}}>一分分差影响率 {fmt(permille)}‰</div>
    </div>
  );
};

export const NumberCardStack = ({
  items,
  accent = BLUE,
}: {
  items: readonly {label: string; people: number; permille: number}[];
  accent?: string;
}) => (
  <div style={{display: 'flex', flexDirection: 'column', gap: 22, height: '100%', width: '100%'}}>
    {items.map((d, i) => (
      <NumberCard key={d.label} {...d} delay={8 + i * 10} accent={accent} />
    ))}
  </div>
);
