import React from 'react';
import {interpolate, useCurrentFrame} from 'remotion';
import {appear} from '../../utils/appear';
import {INK, MUTED} from '../../theme';
import chinaMap from '../../data/china-provinces.json';

type MapValues = Record<string, number | null>;

export const MapChart = ({
  values,
  title,
  height = 1180,
  color = '#3b7890',
}: {
  values: MapValues;
  title: string;
  height?: number;
  color?: string;
}) => {
  const frame = useCurrentFrame();
  const width = 940;
  const [minLon, minLat, maxLon, maxLat] = chinaMap.bbox as [number, number, number, number];
  const vbW = maxLon - minLon;
  const vbH = maxLat - minLat;
  const mapTop = 56;
  const mapHeight = height - mapTop - 72;

  const nums = Object.values(values).filter((v): v is number => v != null && Number.isFinite(v));
  const minV = Math.min(...nums);
  const maxV = Math.max(...nums);
  const fillFor = (v: number | null | undefined) => {
    if (v == null || !Number.isFinite(v)) return '#eee9df';
    const t = (v - minV) / (maxV - minV || 1);
    const r = Math.round(255 - t * 110);
    const g = Math.round(248 - t * 95);
    const b = Math.round(239 - t * 70);
    return `rgb(${r},${g},${b})`;
  };

  const topProvinces = Object.entries(values)
    .filter(([, v]) => v != null)
    .sort((a, b) => (b[1] ?? 0) - (a[1] ?? 0))
    .slice(0, 5)
    .map(([k]) => k);

  return (
    <svg width={width} height={height} viewBox={`0 0 ${width} ${height}`} style={{width: '100%', height: '100%'}}>
      <defs>
        <linearGradient id="mapLegend" x1="0" y1="0" x2="1" y2="0">
          <stop offset="0%" stopColor="#fff8ef" />
          <stop offset="100%" stopColor={color} />
        </linearGradient>
      </defs>
      <text x={0} y={36} fontSize={34} fill={MUTED} fontWeight={750}>
        {title}
      </text>
      <svg
        x={0}
        y={mapTop}
        width={width}
        height={mapHeight}
        viewBox={`${minLon} ${minLat} ${vbW} ${vbH}`}
        preserveAspectRatio="xMidYMid meet"
      >
        <g transform={`scale(1 -1) translate(0 ${-(minLat + maxLat)})`}>
          {chinaMap.features.map((feat, fi) => {
            const val = values[feat.name] ?? null;
            const p = appear(frame, 8 + fi * 1.2, 12);
            const isTop = topProvinces.includes(feat.name);
            const pulse = isTop ? interpolate(Math.sin(frame / 14 + fi), [-1, 1], [0.5, 1]) : 1;
            return (
              <g key={feat.name} opacity={p}>
                {feat.paths.map((d, pi) => (
                  <path
                    key={pi}
                    d={d}
                    fill={fillFor(val)}
                    stroke={isTop ? color : '#4a555c'}
                    strokeWidth={isTop ? 0.35 * pulse : 0.15}
                    vectorEffect="non-scaling-stroke"
                  />
                ))}
              </g>
            );
          })}
        </g>
        {chinaMap.features
          .filter((f) => topProvinces.includes(f.name) && f.centroid)
          .map((feat) => {
            const [lon, lat] = feat.centroid as [number, number];
            const x = ((lon - minLon) / vbW) * width;
            const y = mapTop + (1 - (lat - minLat) / vbH) * mapHeight;
            return (
              <text key={feat.name} x={x} y={y - 8} fontSize={26} fill={INK} fontWeight={900} textAnchor="middle">
                {feat.name}
              </text>
            );
          })}
      </svg>
      <rect x={width - 220} y={height - 56} width={180} height={16} rx={8} fill="url(#mapLegend)" stroke="#dfd5c2" />
      <text x={width - 220} y={height - 28} fontSize={24} fill={MUTED}>
        低
      </text>
      <text x={width - 40} y={height - 28} fontSize={24} fill={MUTED} textAnchor="end">
        高
      </text>
    </svg>
  );
};
