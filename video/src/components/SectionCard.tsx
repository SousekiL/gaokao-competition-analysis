import React from 'react';
import {useCurrentFrame} from 'remotion';
import {appear, drift} from '../utils/appear';
import {GRID} from '../theme';

export const SectionCard = ({
  title,
  value,
  color,
  delay,
}: {
  title: string;
  value: string;
  color: string;
  delay: number;
}) => {
  const frame = useCurrentFrame();
  return (
    <div
      style={{
        opacity: appear(frame, delay),
        translate: `0 ${drift(frame, delay, 24)}px`,
        borderRadius: 34,
        padding: '36px 34px',
        background: 'rgba(255,255,255,0.62)',
        border: `2px solid ${GRID}`,
        width: '100%',
      }}
    >
      <div style={{fontSize: 30, color, fontWeight: 850}}>{title}</div>
      <div style={{fontSize: 48, lineHeight: 1.2, marginTop: 18, fontWeight: 900}}>{value}</div>
    </div>
  );
};
