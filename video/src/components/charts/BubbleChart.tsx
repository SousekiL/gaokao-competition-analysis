import React from 'react';
import {interpolate, useCurrentFrame} from 'remotion';
import {appear, fmt} from '../../utils/appear';
import {INK, MUTED, RED} from '../../theme';

type BubbleItem = {
  province: string;
  x: number;
  y: number;
  size: number;
  highlight: boolean;
};

const labelOffset: Record<string, {dx: number; dy: number}> = {
  江苏: {dx: 34, dy: 8},
  安徽: {dx: 36, dy: -22},
  云南: {dx: 38, dy: 26},
  河北: {dx: 32, dy: 40},
  江西: {dx: 30, dy: 12},
};

export const BubbleChart = ({
  data,
  height = 1200,
}: {
  data: readonly BubbleItem[];
  height?: number;
}) => {
  const frame = useCurrentFrame();
  const width = 940;
  const margin = {top: 72, right: 48, bottom: 88, left: 88};
  const plotW = width - margin.left - margin.right;
  const plotH = height - margin.top - margin.bottom;

  const xs = data.map((d) => d.x);
  const ys = data.map((d) => d.y);
  const ss = data.map((d) => d.size);
  const minX = Math.min(...xs) * 0.9;
  const maxX = Math.max(...xs) * 1.08;
  const minY = Math.min(...ys) * 0.78;
  const maxY = Math.max(...ys) * 1.1;
  const minS = Math.min(...ss);
  const maxS = Math.max(...ss);

  const xScale = (x: number) =>
    margin.left + ((Math.log(x) - Math.log(minX)) / (Math.log(maxX) - Math.log(minX))) * plotW;
  const yScale = (y: number) =>
    margin.top + (1 - (Math.log(y) - Math.log(minY)) / (Math.log(maxY) - Math.log(minY))) * plotH;

  const qx = xScale(minX + (maxX - minX) * 0.55);
  const qy = yScale(minY + (maxY - minY) * 0.42);
  const qw = xScale(maxX) - qx + 12;
  const qh = yScale(minY) - qy + 12;
  const zonePulse = interpolate(Math.sin(frame / 18), [-1, 1], [0.06, 0.12]);

  return (
    <svg width={width} height={height} viewBox={`0 0 ${width} ${height}`} style={{width: '100%', height: '100%'}}>
      <defs>
        <radialGradient id="bubbleHi">
          <stop offset="0%" stopColor={RED} stopOpacity={0.95} />
          <stop offset="100%" stopColor="#8f2d2d" stopOpacity={0.85} />
        </radialGradient>
        <radialGradient id="bubbleLo">
          <stop offset="0%" stopColor="#3b7890" stopOpacity={0.55} />
          <stop offset="100%" stopColor="#3b7890" stopOpacity={0.28} />
        </radialGradient>
      </defs>

      <rect x={margin.left} y={margin.top} width={plotW} height={plotH} fill="rgba(255,255,255,0.22)" rx={24} />
      <line
        x1={margin.left}
        x2={margin.left + plotW}
        y1={margin.top + plotH}
        y2={margin.top + plotH}
        stroke="#dfd5c2"
        strokeWidth={3}
      />
      <line
        x1={margin.left}
        x2={margin.left}
        y1={margin.top}
        y2={margin.top + plotH}
        stroke="#dfd5c2"
        strokeWidth={3}
      />

      <rect
        x={qx}
        y={qy}
        width={qw}
        height={qh}
        rx={20}
        fill={`rgba(207,79,79,${zonePulse})`}
        stroke={RED}
        strokeWidth={2}
        strokeDasharray="8 6"
        opacity={appear(frame, 12, 20)}
      />
      <text x={qx + 18} y={qy - 12} fill={RED} fontSize={34} fontWeight={900} opacity={appear(frame, 16, 18)}>
        重点观察区域
      </text>

      {data.map((d, i) => {
        const progress = appear(frame, 14 + i * 1.2, 16);
        const r = 16 + ((d.size - minS) / (maxS - minS)) * 38;
        const cx = xScale(d.x);
        const cy = yScale(d.y);
        return (
          <g key={d.province} opacity={progress}>
            <circle
              cx={cx}
              cy={cy}
              r={r * progress}
              fill={d.highlight ? 'url(#bubbleHi)' : 'url(#bubbleLo)'}
              stroke={d.highlight ? '#8f2d2d' : 'rgba(32,40,45,0.35)'}
              strokeWidth={d.highlight ? 3 : 1.5}
            />
            {d.highlight ? (() => {
              const offset = labelOffset[d.province] ?? {dx: r + 10, dy: 8};
              return (
                <>
                  <line
                    x1={cx}
                    y1={cy}
                    x2={cx + offset.dx - 6}
                    y2={cy + offset.dy - 6}
                    stroke="rgba(32,40,45,0.35)"
                    strokeWidth={2}
                  />
                  <text
                    x={cx + offset.dx}
                    y={cy + offset.dy}
                    fill={INK}
                    fontSize={32}
                    fontWeight={900}
                  >
                    {d.province}
                  </text>
                </>
              );
            })() : null}
          </g>
        );
      })}

      <text x={margin.left + plotW * 0.35} y={height - 28} fontSize={32} fill={MUTED} fontWeight={750}>
        一分分差影响率 →
      </text>
      <text
        x={24}
        y={margin.top + 36}
        fontSize={32}
        fill={MUTED}
        fontWeight={750}
        transform={`rotate(-90 24 ${margin.top + 36})`}
      >
        985比例 ↑
      </text>
    </svg>
  );
};
