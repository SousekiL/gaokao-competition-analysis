import React from 'react';
import {AbsoluteFill} from 'remotion';
import {BG, FONT} from '../theme';

export const Page = ({children}: {children: React.ReactNode}) => (
  <AbsoluteFill
    style={{
      backgroundColor: BG,
      color: '#20282d',
      fontFamily: FONT,
    }}
  >
    <div
      style={{
        position: 'absolute',
        inset: 0,
        background:
          'radial-gradient(circle at 18% 12%, rgba(216,79,138,0.12), transparent 24%), radial-gradient(circle at 86% 16%, rgba(59,120,144,0.13), transparent 22%), repeating-linear-gradient(0deg, rgba(32,40,45,0.035) 0px, rgba(32,40,45,0.035) 1px, transparent 1px, transparent 48px), repeating-linear-gradient(90deg, rgba(32,40,45,0.035) 0px, rgba(32,40,45,0.035) 1px, transparent 1px, transparent 48px)',
      }}
    />
    {children}
  </AbsoluteFill>
);
