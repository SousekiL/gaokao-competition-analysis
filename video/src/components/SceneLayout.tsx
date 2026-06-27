import React from 'react';
import {useCurrentFrame} from 'remotion';
import {Page} from './Page';
import {appear, drift} from '../utils/appear';
import {INK, MUTED, SAFE_X} from '../theme';

type SceneLayoutProps = {
  title: string;
  subtitle?: string;
  kicker?: string;
  caption?: React.ReactNode;
  footnote?: React.ReactNode;
  children: React.ReactNode;
};

export const SceneLayout = ({
  title,
  subtitle,
  kicker,
  caption,
  footnote,
  children,
}: SceneLayoutProps) => {
  const frame = useCurrentFrame();

  return (
    <Page>
      <div
        style={{
          position: 'absolute',
          inset: 0,
          display: 'flex',
          flexDirection: 'column',
          padding: `80px ${SAFE_X}px 56px`,
          boxSizing: 'border-box',
        }}
      >
        <header style={{flexShrink: 0, marginBottom: 28}}>
          {kicker ? (
            <div
              style={{
                opacity: appear(frame, 0),
                translate: `0 ${drift(frame, 0, 14)}px`,
                fontSize: 28,
                color: MUTED,
                fontWeight: 700,
                marginBottom: 12,
              }}
            >
              {kicker}
            </div>
          ) : null}
          <div
            style={{
              opacity: appear(frame, 4),
              translate: `0 ${drift(frame, 4, 20)}px`,
              fontSize: 68,
              lineHeight: 1.08,
              fontWeight: 900,
            }}
          >
            {title}
          </div>
          {subtitle ? (
            <div
              style={{
                opacity: appear(frame, 10),
                translate: `0 ${drift(frame, 10, 14)}px`,
                fontSize: 36,
                lineHeight: 1.28,
                color: MUTED,
                marginTop: 16,
                fontWeight: 650,
              }}
            >
              {subtitle}
            </div>
          ) : null}
        </header>

        <main
          style={{
            flex: 1,
            minHeight: 0,
            display: 'flex',
            flexDirection: 'column',
            justifyContent: 'center',
            alignItems: 'stretch',
          }}
        >
          {children}
        </main>

        {caption ? (
          <div
            style={{
              flexShrink: 0,
              marginTop: 24,
              color: INK,
              fontSize: 34,
              lineHeight: 1.35,
              fontWeight: 650,
              minHeight: 88,
            }}
          >
            {caption}
          </div>
        ) : null}

        {footnote ? (
          <div
            style={{
              flexShrink: 0,
              marginTop: 12,
              color: '#8c897f',
              fontSize: 24,
              lineHeight: 1.35,
            }}
          >
            {footnote}
          </div>
        ) : null}
      </div>
    </Page>
  );
};
