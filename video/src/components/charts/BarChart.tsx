import React from 'react';
import {useCurrentFrame} from 'remotion';
import {appear, fmt} from '../../utils/appear';
import {BLUE, INK, MUTED} from '../../theme';

type BarItem = {label: string; value: number | null};

export const BarChart = ({
  data,
  unit,
  color = BLUE,
  max,
  delay = 0,
  height = 900,
}: {
  data: readonly BarItem[];
  unit: string;
  color?: string;
  max?: number;
  delay?: number;
  height?: number;
}) => {
  const frame = useCurrentFrame();
  const width = 940;
  const padTop = 8;
  const padBottom = 12;
  const rowH = Math.floor((height - padTop - padBottom) / Math.max(data.length, 1));
  const labelW = 140;
  const rankW = 52;
  const chartW = width - labelW - rankW - 150;
  const values = data.map((d) => d.value ?? 0);
  const m = max ?? Math.max(...values, 0.001) * 1.06;
  const svgH = data.length * rowH + padTop + padBottom;

  return (
    <svg width={width} height={svgH} viewBox={`0 0 ${width} ${svgH}`} style={{width: '100%', height: '100%'}}>
      <defs>
        <linearGradient id="barGrad" x1="0" y1="0" x2="1" y2="0">
          <stop offset="0%" stopColor={color} stopOpacity={0.85} />
          <stop offset="100%" stopColor={color} stopOpacity={1} />
        </linearGradient>
      </defs>
      {data.map((d, i) => {
        const progress = appear(frame, delay + i * 5, 24);
        const barW = ((d.value ?? 0) / m) * chartW * progress;
        const y = padTop + i * rowH;
        const barH = Math.max(rowH - 18, 44);
        return (
          <g key={d.label} transform={`translate(0 ${y})`}>
            <text x={0} y={barH * 0.72} fontSize={34} fill={MUTED} fontWeight={800}>
              #{i + 1}
            </text>
            <text x={rankW + 8} y={barH * 0.72} fontSize={36} fill={INK} fontWeight={750}>
              {d.label}
            </text>
            <rect
              x={labelW + rankW}
              y={4}
              width={chartW}
              height={barH}
              rx={barH / 2}
              fill="rgba(224,214,196,0.55)"
            />
            <rect
              x={labelW + rankW}
              y={4}
              width={barW}
              height={barH}
              rx={barH / 2}
              fill={i < 3 ? 'url(#barGrad)' : 'rgba(59,120,144,0.52)'}
            />
            <text
              x={labelW + rankW + barW + 16}
              y={barH * 0.72}
              fontSize={32}
              fill={INK}
              fontWeight={800}
            >
              {fmt(d.value ?? 0, unit === '%' ? 2 : 2)}
              {unit}
            </text>
          </g>
        );
      })}
    </svg>
  );
};
