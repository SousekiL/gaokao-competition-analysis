import React from 'react';
import {useCurrentFrame} from 'remotion';
import {appear, drift} from '../../utils/appear';
import {BLUE, GOLD, GRID, RED} from '../../theme';

type Tier = {name: string; items: readonly string[]};

const tierColors = [RED, GOLD, BLUE];

export const TierPanel = ({tiers}: {tiers: readonly Tier[]}) => {
  const frame = useCurrentFrame();
  return (
    <div style={{display: 'flex', flexDirection: 'column', gap: 20, height: '100%', width: '100%'}}>
      {tiers.map((tier, i) => (
        <div
          key={tier.name}
          style={{
            flex: 1,
            opacity: appear(frame, 10 + i * 12),
            translate: `0 ${drift(frame, 10 + i * 12, 20)}px`,
            borderRadius: 32,
            padding: '32px 34px',
            background: 'rgba(255,255,255,0.62)',
            border: `2px solid ${GRID}`,
            borderLeft: `8px solid ${tierColors[i]}`,
            display: 'flex',
            flexDirection: 'column',
            justifyContent: 'center',
          }}
        >
          <div style={{fontSize: 38, color: tierColors[i], fontWeight: 900}}>{tier.name}</div>
          <div
            style={{
              fontSize: 34,
              lineHeight: 1.45,
              marginTop: 16,
              fontWeight: 750,
              display: 'flex',
              flexWrap: 'wrap',
              gap: '10px 14px',
            }}
          >
            {tier.items.map((item) => (
              <span
                key={item}
                style={{
                  background: `${tierColors[i]}18`,
                  borderRadius: 999,
                  padding: '8px 18px',
                  fontSize: 30,
                }}
              >
                {item}
              </span>
            ))}
          </div>
        </div>
      ))}
    </div>
  );
};

export const ClosingPanel = () => {
  const frame = useCurrentFrame();
  const layers = [
    {title: '第一层', value: '分数密度', color: BLUE},
    {title: '第二层', value: '高分分布', color: '#d95791'},
    {title: '第三层', value: '机会结构', color: GOLD},
  ];
  return (
    <div style={{display: 'flex', flexDirection: 'column', gap: 24, height: '100%', width: '100%', position: 'relative'}}>
      {layers.map((layer, i) => (
        <div key={layer.title} style={{flex: 1, position: 'relative'}}>
          <div
            style={{
              opacity: appear(frame, 8 + i * 14),
              translate: `0 ${drift(frame, 8 + i * 14, 18)}px`,
              height: '100%',
              borderRadius: 32,
              padding: '36px 38px',
              background: 'rgba(255,255,255,0.62)',
              border: `2px solid ${GRID}`,
              borderLeft: `8px solid ${layer.color}`,
              display: 'flex',
              flexDirection: 'column',
              justifyContent: 'center',
            }}
          >
            <div style={{fontSize: 32, color: layer.color, fontWeight: 850}}>{layer.title}</div>
            <div style={{fontSize: 56, fontWeight: 900, marginTop: 12}}>{layer.value}</div>
          </div>
          {i < layers.length - 1 ? (
            <div
              style={{
                position: 'absolute',
                left: '50%',
                bottom: -18,
                width: 4,
                height: 24,
                background: layer.color,
                opacity: appear(frame, 20 + i * 14),
                translate: '-50% 0',
              }}
            />
          ) : null}
        </div>
      ))}
    </div>
  );
};
