import React from 'react';
import {Easing, interpolate, useCurrentFrame} from 'remotion';
import {appear} from '../../utils/appear';
import {BLUE, GOLD, GRID, GREEN, PINK} from '../../theme';

type CurveItem = {
  label: string;
  alpha: number;
  beta: number;
  highlight: boolean;
};

const logGamma = (z: number): number => {
  const coeff = [
    676.5203681218851, -1259.1392167224028, 771.32342877765313, -176.61502916214059,
    12.507343278686905, -0.13857109526572012, 9.9843695780195716e-6, 1.5056327351493116e-7,
  ];
  if (z < 0.5) return Math.log(Math.PI) - Math.log(Math.sin(Math.PI * z)) - logGamma(1 - z);
  let x = 0.99999999999980993;
  const zz = z - 1;
  for (let i = 0; i < coeff.length; i++) x += coeff[i] / (zz + i + 1);
  const t = zz + coeff.length - 0.5;
  return 0.5 * Math.log(2 * Math.PI) + (zz + 0.5) * Math.log(t) - t + Math.log(x);
};

const betaPdf = (x: number, a: number, b: number) => {
  const xx = Math.min(0.995, Math.max(0.005, x));
  const log =
    (a - 1) * Math.log(xx) +
    (b - 1) * Math.log(1 - xx) -
    (logGamma(a) + logGamma(b) - logGamma(a + b));
  return Math.exp(log);
};

const palette = [BLUE, PINK, GOLD, GREEN];

export const CurveChart = ({
  curves,
  height = 1180,
}: {
  curves: readonly CurveItem[];
  height?: number;
}) => {
  const frame = useCurrentFrame();
  const width = 940;
  const margin = {top: 48, right: 36, bottom: 72, left: 64};
  const w = width - margin.left - margin.right;
  const h = height - margin.top - margin.bottom;
  const xs = Array.from({length: 140}, (_, i) => 0.005 + (i / 139) * 0.99);
  const maxY = Math.max(...curves.flatMap((c) => xs.map((x) => betaPdf(x, c.alpha, c.beta))));
  const ease = Easing.bezier(0.16, 1, 0.3, 1);
  const zoom = interpolate(frame, [90, 150], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: ease,
  });

  const xScale = (x: number) => margin.left + x * w;
  const yScale = (y: number) => margin.top + h - (y / maxY) * h;

  return (
    <div style={{width: '100%', height: '100%', overflow: 'hidden'}}>
      <svg
        width={width}
        height={height}
        viewBox={`0 0 ${width} ${height}`}
        style={{
          width: '100%',
          height: '100%',
          scale: 1 + zoom * 0.55,
          translate: `${-zoom * 220}px ${zoom * 40}px`,
          transformOrigin: '78% 58%',
        }}
      >
        <defs>
          {curves.map((c, i) =>
            c.highlight ? (
              <linearGradient key={c.label} id={`area-${i}`} x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor={palette[i % 4]} stopOpacity={0.22} />
                <stop offset="100%" stopColor={palette[i % 4]} stopOpacity={0.02} />
              </linearGradient>
            ) : null,
          )}
        </defs>

        {[0.2, 0.4, 0.6, 0.8].map((x) => (
          <line
            key={x}
            x1={xScale(x)}
            x2={xScale(x)}
            y1={margin.top}
            y2={margin.top + h}
            stroke={GRID}
            strokeWidth={2}
          />
        ))}
        <line
          x1={margin.left}
          x2={margin.left + w}
          y1={margin.top + h}
          y2={margin.top + h}
          stroke={GRID}
          strokeWidth={3}
        />
        <rect
          x={xScale(0.72)}
          y={margin.top}
          width={xScale(0.98) - xScale(0.72)}
          height={h}
          fill="rgba(216,79,145,0.08)"
          rx={20}
        />
        <text x={xScale(0.74)} y={margin.top + 42} fontSize={36} fill={PINK} fontWeight={900}>
          高分端更集中
        </text>

        {curves.map((c, i) => {
          const progress = appear(frame, 12 + i * 4, 22);
          const stroke = c.highlight ? palette[i % 4] : 'rgba(216,79,145,0.18)';
          const points = xs.map((x) => `${xScale(x)},${yScale(betaPdf(x, c.alpha, c.beta))}`).join(' ');
          const areaPoints = `${xScale(xs[0])},${yScale(0)} ${points} ${xScale(xs[xs.length - 1])},${yScale(0)}`;
          return (
            <g key={c.label} opacity={c.highlight ? progress : progress * 0.65}>
              {c.highlight ? <polygon points={areaPoints} fill={`url(#area-${i})`} /> : null}
              <polyline
                points={points}
                fill="none"
                stroke={stroke}
                strokeWidth={c.highlight ? 7 : 3}
                strokeLinecap="round"
                strokeLinejoin="round"
              />
              {c.highlight ? (
                <text
                  x={xScale(0.86)}
                  y={yScale(betaPdf(0.86, c.alpha, c.beta)) - 12}
                  fontSize={30}
                  fill={palette[i % 4]}
                  fontWeight={850}
                >
                  {c.label}
                </text>
              ) : null}
            </g>
          );
        })}
      </svg>
    </div>
  );
};
