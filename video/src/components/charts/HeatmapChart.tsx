import React from 'react';
import {interpolate, useCurrentFrame} from 'remotion';
import {appear, fmt} from '../../utils/appear';
import {INK, MUTED} from '../../theme';

export const HeatmapChart = ({
  rows,
  height = 1100,
}: {
  rows: readonly {province: string; values: readonly number[]}[];
  height?: number;
}) => {
  const frame = useCurrentFrame();
  const cols = ['前25%', '前50%', '前75%', '整体'];
  const width = 940;
  const headerH = 56;
  const labelW = 108;
  const gap = 10;
  const cellH = Math.floor((height - headerH - gap * (rows.length - 1)) / rows.length);
  const cellW = Math.floor((width - labelW - gap * cols.length) / cols.length);
  const all = rows.flatMap((r) => r.values);
  const min = Math.min(...all);
  const max = Math.max(...all);
  const active = Math.min(3, Math.floor(interpolate(frame, [24, 120], [0, 4], {extrapolateRight: 'clamp'})));
  const intensity = (v: number) => (v - min) / (max - min);

  return (
    <svg width={width} height={height} viewBox={`0 0 ${width} ${height}`} style={{width: '100%', height: '100%'}}>
      {cols.map((c, ci) => (
        <text
          key={c}
          x={labelW + ci * (cellW + gap) + cellW / 2}
          y={38}
          fontSize={30}
          fill={ci === active ? INK : MUTED}
          fontWeight={850}
          textAnchor="middle"
        >
          {c}
        </text>
      ))}
      {rows.map((row, ri) => {
        const y = headerH + ri * (cellH + gap);
        return (
          <g key={row.province}>
            <text x={0} y={y + cellH * 0.62} fontSize={32} fill={MUTED} fontWeight={780}>
              {row.province}
            </text>
            {row.values.map((v, ci) => {
              const p = appear(frame, 10 + ri * 4 + ci * 3, 16);
              const t = intensity(v);
              const x = labelW + ci * (cellW + gap);
              const fill =
                ci === active
                  ? `rgba(59,120,144,${0.35 + t * 0.62})`
                  : `rgba(216,79,145,${0.16 + t * 0.36})`;
              return (
                <g key={`${row.province}-${ci}`} opacity={p}>
                  <rect
                    x={x}
                    y={y}
                    width={cellW}
                    height={cellH}
                    rx={18}
                    fill={fill}
                    stroke={ci === active ? '#3b7890' : 'transparent'}
                    strokeWidth={ci === active ? 3 : 0}
                  />
                  <text
                    x={x + cellW / 2}
                    y={y + cellH * 0.62}
                    fontSize={30}
                    fontWeight={900}
                    fill={t > 0.56 ? 'white' : INK}
                    textAnchor="middle"
                  >
                    {fmt(v, 2)}
                  </text>
                </g>
              );
            })}
          </g>
        );
      })}
    </svg>
  );
};
