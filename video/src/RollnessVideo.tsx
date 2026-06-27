import React from 'react';
import {
  AbsoluteFill,
  Audio,
  Easing,
  Sequence,
  interpolate,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';
import {videoData} from './videoData';

const BG = '#f6f1e8';
const INK = '#20282d';
const MUTED = '#667080';
const GRID = '#dfd5c2';
const BLUE = '#3b7890';
const PINK = '#d95791';
const GOLD = '#c0913f';
const RED = '#cf4f4f';
const GREEN = '#4f8b70';

const sec = (s: number) => Math.round(s * 30);

const scenes = [
  {name: 'Title', dur: sec(13)},
  {name: 'Framework', dur: sec(14)},
  {name: 'Overall', dur: sec(22)},
  {name: 'Top25', dur: sec(20)},
  {name: 'Matrix', dur: sec(15)},
  {name: 'Tail', dur: sec(19)},
  {name: 'Curves', dur: sec(21)},
  {name: 'Opportunity', dur: sec(18)},
  {name: 'Bubble', dur: sec(20)},
  {name: 'Tiers', dur: sec(17)},
  {name: 'Closing', dur: sec(11)},
];

const totalFrames = scenes.reduce((sum, s) => sum + s.dur, 0);

const ease = Easing.bezier(0.16, 1, 0.3, 1);

const appear = (frame: number, start = 0, duration = 18) =>
  interpolate(frame, [start, start + duration], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: ease,
  });

const drift = (frame: number, start = 0, amount = 30) =>
  interpolate(frame, [start, start + 20], [amount, 0], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: ease,
  });

const fmt = (n: number | null | undefined, digits = 2) =>
  typeof n === 'number' && Number.isFinite(n) ? n.toFixed(digits) : '';

const Page = ({children}: {children: React.ReactNode}) => (
  <AbsoluteFill style={{backgroundColor: BG, color: INK, fontFamily: '"PingFang SC", "Arial Unicode MS", sans-serif'}}>
    <div
      style={{
        position: 'absolute',
        inset: 0,
        background:
          'radial-gradient(circle at 18% 12%, rgba(216,79,138,0.12), transparent 24%), radial-gradient(circle at 86% 16%, rgba(59,120,144,0.13), transparent 22%), linear-gradient(180deg, rgba(255,255,255,0.16), transparent)',
      }}
    />
    {children}
  </AbsoluteFill>
);

const Header = ({
  title,
  subtitle,
  kicker,
}: {
  title: string;
  subtitle?: string;
  kicker?: string;
}) => {
  const frame = useCurrentFrame();
  return (
    <div style={{position: 'absolute', left: 70, right: 70, top: 74}}>
      {kicker ? (
        <div
          style={{
            opacity: appear(frame, 0),
            translate: `0 ${drift(frame, 0, 18)}px`,
            fontSize: 28,
            color: MUTED,
            fontWeight: 700,
            marginBottom: 18,
          }}
        >
          {kicker}
        </div>
      ) : null}
      <div
        style={{
          opacity: appear(frame, 4),
          translate: `0 ${drift(frame, 4, 26)}px`,
          fontSize: 72,
          lineHeight: 1.08,
          letterSpacing: 0,
          fontWeight: 900,
        }}
      >
        {title}
      </div>
      {subtitle ? (
        <div
          style={{
            opacity: appear(frame, 12),
            translate: `0 ${drift(frame, 12, 16)}px`,
            fontSize: 38,
            lineHeight: 1.28,
            color: MUTED,
            marginTop: 24,
            fontWeight: 650,
          }}
        >
          {subtitle}
        </div>
      ) : null}
    </div>
  );
};

const Footnote = ({children}: {children: React.ReactNode}) => (
  <div
    style={{
      position: 'absolute',
      left: 70,
      right: 70,
      bottom: 48,
      color: '#8c897f',
      fontSize: 24,
      lineHeight: 1.35,
    }}
  >
    {children}
  </div>
);

const Caption = ({children}: {children: React.ReactNode}) => (
  <div
    style={{
      position: 'absolute',
      left: 70,
      right: 70,
      bottom: 130,
      minHeight: 100,
      color: INK,
      fontSize: 34,
      lineHeight: 1.35,
      fontWeight: 650,
    }}
  >
    {children}
  </div>
);

const NumberCard = ({label, people, permille, delay}: {label: string; people: number; permille: number; delay: number}) => {
  const frame = useCurrentFrame();
  return (
    <div
      style={{
        opacity: appear(frame, delay),
        translate: `0 ${drift(frame, delay, 28)}px`,
        background: 'rgba(255,255,255,0.58)',
        border: `2px solid ${GRID}`,
        borderRadius: 28,
        padding: '30px 34px',
        boxShadow: '0 18px 45px rgba(58,48,32,0.08)',
      }}
    >
      <div style={{fontSize: 33, color: MUTED, fontWeight: 700}}>{label}</div>
      <div style={{fontSize: 74, lineHeight: 1.05, fontWeight: 900, marginTop: 12}}>
        约 <span style={{color: BLUE}}>{people}</span> 人
      </div>
      <div style={{fontSize: 27, color: MUTED, marginTop: 8}}>一分分差影响率 {fmt(permille)}‰</div>
    </div>
  );
};

const BarChart = ({
  data,
  unit,
  color = BLUE,
  max,
  delay = 0,
}: {
  data: readonly {label: string; value: number | null}[];
  unit: string;
  color?: string;
  max?: number;
  delay?: number;
}) => {
  const frame = useCurrentFrame();
  const width = 900;
  const rowH = 72;
  const labelW = 128;
  const chartW = width - labelW - 130;
  const values = data.map((d) => d.value ?? 0);
  const m = max ?? Math.max(...values) * 1.08;
  return (
    <svg width={width} height={data.length * rowH + 20}>
      {data.map((d, i) => {
        const progress = appear(frame, delay + i * 4, 22);
        const w = ((d.value ?? 0) / m) * chartW * progress;
        return (
          <g key={d.label} transform={`translate(0 ${i * rowH + 12})`}>
            <text x={0} y={36} fontSize={30} fill={MUTED} fontWeight={700}>
              {d.label}
            </text>
            <rect x={labelW} y={8} width={chartW} height={38} rx={19} fill="rgba(224,214,196,0.55)" />
            <rect x={labelW} y={8} width={w} height={38} rx={19} fill={i < 4 ? color : 'rgba(59,120,144,0.54)'} />
            <text x={labelW + w + 18} y={38} fontSize={28} fill={INK} fontWeight={750}>
              {fmt(d.value ?? 0, unit === '%' ? 2 : 2)}
              {unit}
            </text>
          </g>
        );
      })}
    </svg>
  );
};

const SectionCard = ({title, value, color, delay}: {title: string; value: string; color: string; delay: number}) => {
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

const TitleScene = () => {
  const frame = useCurrentFrame();
  return (
    <Page>
      <div
        style={{
          position: 'absolute',
          left: 70,
          right: 70,
          top: 260,
          opacity: appear(frame, 0, 24),
          translate: `0 ${drift(frame, 0, 36)}px`,
        }}
      >
        <div style={{fontSize: 90, lineHeight: 1.08, fontWeight: 950}}>高考出分了，</div>
        <div style={{fontSize: 90, lineHeight: 1.08, fontWeight: 950, color: BLUE, marginTop: 8}}>哪个省更卷？</div>
        <div style={{fontSize: 46, lineHeight: 1.25, color: MUTED, marginTop: 44, fontWeight: 700}}>
          本科线以上的竞争结构
        </div>
      </div>
      <div
        style={{
          position: 'absolute',
          left: 70,
          right: 70,
          bottom: 310,
          opacity: appear(frame, 28, 20),
          display: 'grid',
          gap: 18,
          fontSize: 36,
          lineHeight: 1.35,
          fontWeight: 700,
        }}
      >
        <div>每年出分后，大家都会问：到底哪个省更卷？</div>
        <div>这个问题，要放到本科线以上的竞争结构里看。</div>
      </div>
      <Footnote>2025年各省一分一段表、本科线、985招生计划</Footnote>
    </Page>
  );
};

const FrameworkScene = () => (
  <Page>
    <Header title="我们从三个视角看“卷”" />
    <div style={{position: 'absolute', left: 70, right: 70, top: 420, display: 'grid', gap: 28}}>
      <SectionCard title="一分分差影响率" value="分数密度" color={BLUE} delay={10} />
      <SectionCard title="高分端厚尾" value="高分聚集" color={PINK} delay={20} />
      <SectionCard title="顶尖资源机会结构" value="机会宽窄" color={GOLD} delay={30} />
    </div>
    <Caption>
      分数越密，高分越集中，顶尖资源机会越窄，竞争压力越明显。
      <br />
      接下来直接看数据。
    </Caption>
    <Footnote>所有指标只统计本科线以上样本</Footnote>
  </Page>
);

const OverallScene = () => (
  <Page>
    <Header title="1分，可能拉开几百人" />
    <div style={{position: 'absolute', left: 70, right: 70, top: 315, display: 'grid', gap: 20}}>
      {videoData.overallExamples.map((d, i) => (
        <NumberCard key={d.label} label={d.label} people={d.people} permille={d.permille} delay={10 + i * 8} />
      ))}
    </div>
    <div style={{position: 'absolute', left: 70, right: 70, top: 1160}}>
      <BarChart data={videoData.overallBars.slice(0, 5)} unit="‰" color={BLUE} delay={34} />
    </div>
    <Caption>以本科线以上整体看，江苏、浙江、天津、安徽、上海等省份，分数段都很密。</Caption>
    <Footnote>折算基于本科线以上总人数；单位为‰</Footnote>
  </Page>
);

const Top25Scene = () => (
  <Page>
    <Header title="高分层，每1分也很关键" />
    <div style={{position: 'absolute', left: 70, right: 70, top: 315, display: 'grid', gap: 20}}>
      {videoData.top25Examples.map((d, i) => (
        <NumberCard key={d.label} label={d.label} people={d.people} permille={d.permille} delay={10 + i * 8} />
      ))}
    </div>
    <div style={{position: 'absolute', left: 70, right: 70, top: 1160}}>
      <BarChart data={videoData.top25Bars.slice(0, 5)} unit="‰" color={PINK} delay={34} />
    </div>
    <Caption>进入头部区间后，绝对人数减少。每一分仍然对应明显的位次变化。</Caption>
    <Footnote>前25%指本科线以上头部区间；分母仍为本科线以上总人数</Footnote>
  </Page>
);

const MatrixScene = () => {
  const frame = useCurrentFrame();
  const cols = ['前25%', '前50%', '前75%', '整体'];
  const all = videoData.matrix.flatMap((r) => r.values);
  const min = Math.min(...all);
  const max = Math.max(...all);
  const active = Math.min(3, Math.floor(interpolate(frame, [20, 135], [0, 4], {extrapolateRight: 'clamp'})));
  const intensity = (v: number) => (v - min) / (max - min);
  return (
    <Page>
      <Header title="竞争密度，在不同分段切换" subtitle="前25% → 前50% → 前75% → 整体" />
      <div style={{position: 'absolute', left: 80, right: 80, top: 420}}>
        <div style={{display: 'grid', gridTemplateColumns: '120px repeat(4, 1fr)', gap: 12, marginBottom: 18}}>
          <div />
          {cols.map((c, i) => (
            <div key={c} style={{fontSize: 27, color: i === active ? INK : MUTED, fontWeight: 850, textAlign: 'center'}}>
              {c}
            </div>
          ))}
        </div>
        {videoData.matrix.map((row, ri) => (
          <div key={row.province} style={{display: 'grid', gridTemplateColumns: '120px repeat(4, 1fr)', gap: 12, marginBottom: 12}}>
            <div style={{fontSize: 29, color: MUTED, fontWeight: 780, display: 'flex', alignItems: 'center'}}>{row.province}</div>
            {row.values.map((v, ci) => {
              const p = appear(frame, 14 + ri * 3 + ci * 4, 18);
              const t = intensity(v);
              const color = ci === active ? `rgba(59,120,144,${0.35 + t * 0.62})` : `rgba(216,79,145,${0.18 + t * 0.38})`;
              return (
                <div
                  key={`${row.province}-${ci}`}
                  style={{
                    height: 95,
                    borderRadius: 22,
                    background: color,
                    opacity: p,
                    scale: ci === active ? 1.05 : 1,
                    boxShadow: ci === active ? '0 0 35px rgba(59,120,144,0.24)' : 'none',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    fontSize: 29,
                    fontWeight: 900,
                    color: t > 0.56 ? 'white' : INK,
                  }}
                >
                  {fmt(v, 2)}
                </div>
              );
            })}
          </div>
        ))}
      </div>
      <Caption>从头部到整体，竞争密度会发生变化。有些省份在多个区间都保持较高水平。</Caption>
      <Footnote>颜色越深，一分影响率越高</Footnote>
    </Page>
  );
};

const TailScene = () => (
  <Page>
    <Header title="高分段越厚，头部竞争越集中" />
    <div style={{position: 'absolute', left: 70, right: 70, top: 335}}>
      <div style={{fontSize: 44, lineHeight: 1.28, fontWeight: 850, marginBottom: 42}}>
        顶部20%分数区间占比越高，
        <br />
        线上考生越往高分段集中。
      </div>
      <BarChart data={videoData.tailRows} unit="%" color={PINK} delay={18} max={11} />
    </div>
    <Caption>高分端厚尾看的是头部聚集程度。高分段堆得越厚，竞争压力越集中。</Caption>
    <Footnote>本科线映射为0，线上最高分映射为1；统计顶部20%分数区间</Footnote>
  </Page>
);

const logGamma = (z: number) => {
  const coeff = [
    676.5203681218851,
    -1259.1392167224028,
    771.32342877765313,
    -176.61502916214059,
    12.507343278686905,
    -0.13857109526572012,
    9.9843695780195716e-6,
    1.5056327351493116e-7,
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
  const log = (a - 1) * Math.log(xx) + (b - 1) * Math.log(1 - xx) - (logGamma(a) + logGamma(b) - logGamma(a + b));
  return Math.exp(log);
};

const CurveScene = () => {
  const frame = useCurrentFrame();
  const w = 900;
  const h = 640;
  const xs = Array.from({length: 130}, (_, i) => 0.005 + (i / 129) * 0.99);
  const maxY = Math.max(...videoData.curves.flatMap((c) => xs.map((x) => betaPdf(x, c.alpha, c.beta))));
  const zoom = interpolate(frame, [115, 170], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: ease});
  const xScale = (x: number) => 65 + ((x - 0.0) / 1.0) * 780;
  const yScale = (y: number) => h - 55 - (y / maxY) * 500;
  return (
    <Page>
      <Header title="线上分布，谁更靠高分端？" />
      <div style={{position: 'absolute', left: 78, top: 350, width: w, height: h, overflow: 'hidden'}}>
        <svg
          width={w}
          height={h}
          style={{
            scale: 1 + zoom * 0.82,
            translate: `${-zoom * 300}px ${zoom * 55}px`,
            transformOrigin: '76% 55%',
          }}
        >
          <rect x={0} y={0} width={w} height={h} fill="rgba(255,255,255,0.38)" rx={30} />
          {[0.2, 0.4, 0.6, 0.8].map((x) => (
            <line key={x} x1={xScale(x)} x2={xScale(x)} y1={60} y2={h - 55} stroke={GRID} strokeWidth={2} />
          ))}
          <line x1={65} x2={845} y1={h - 55} y2={h - 55} stroke={GRID} strokeWidth={3} />
          <rect x={xScale(0.72)} y={70} width={xScale(0.98) - xScale(0.72)} height={h - 130} fill="rgba(216,79,145,0.08)" rx={24} />
          {videoData.curves.map((c, i) => {
            const progress = appear(frame, 18 + i * 3, 22);
            const points = xs.map((x) => `${xScale(x)},${yScale(betaPdf(x, c.alpha, c.beta))}`).join(' ');
            const stroke = c.highlight ? [BLUE, PINK, GOLD, GREEN][i % 4] : 'rgba(216,79,145,0.20)';
            return (
              <polyline
                key={c.label}
                points={points}
                fill="none"
                stroke={stroke}
                strokeWidth={c.highlight ? 7 : 3}
                opacity={c.highlight ? progress : progress * 0.72}
                strokeLinecap="round"
                strokeLinejoin="round"
              />
            );
          })}
          <text x={xScale(0.74)} y={112} fontSize={34} fill={PINK} fontWeight={900}>
            高分端更集中
          </text>
        </svg>
      </div>
      <div style={{position: 'absolute', left: 92, right: 92, top: 1020, display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 18}}>
        {videoData.curves
          .filter((c) => c.highlight)
          .slice(0, 4)
          .map((c, i) => (
            <div key={c.label} style={{fontSize: 31, color: [BLUE, PINK, GOLD, GREEN][i % 4], fontWeight: 850}}>
              {c.label}
            </div>
          ))}
      </div>
      <Caption>曲线右侧越厚，说明线上分布越靠高分端。它和高分端厚尾指标，是同一件事的两种表达。</Caption>
      <Footnote>基于本科线以上归一化分数拟合；仅用于比较分布形态</Footnote>
    </Page>
  );
};

const OpportunityScene = () => (
  <Page>
    <Header title="机会结构，会改变压力的含义" />
    <div style={{position: 'absolute', left: 70, right: 70, top: 330}}>
      <div style={{fontSize: 46, lineHeight: 1.26, fontWeight: 880, marginBottom: 42}}>
        竞争密度相近时，
        <br />
        顶尖资源机会越窄，压力越集中。
      </div>
      <BarChart data={videoData.rateRows} unit="" color={GOLD} delay={18} />
    </div>
    <Caption>同样是高分密集，名额结构不同，压力结构也不同。所以还要看顶尖资源机会是宽还是窄。</Caption>
    <Footnote>985比例 = 985名额 / 本科线以上人数；采用29所可完整采集学校</Footnote>
  </Page>
);

const BubbleScene = () => {
  const frame = useCurrentFrame();
  const w = 890;
  const h = 720;
  const xs = videoData.bubble.map((d) => d.x);
  const ys = videoData.bubble.map((d) => d.y);
  const ss = videoData.bubble.map((d) => d.size);
  const minX = Math.min(...xs) * 0.92;
  const maxX = Math.max(...xs) * 1.06;
  const minY = Math.min(...ys) * 0.82;
  const maxY = Math.max(...ys) * 1.08;
  const minS = Math.min(...ss);
  const maxS = Math.max(...ss);
  const xScale = (x: number) => 75 + ((Math.log(x) - Math.log(minX)) / (Math.log(maxX) - Math.log(minX))) * 740;
  const yScale = (y: number) => 80 + (1 - (Math.log(y) - Math.log(minY)) / (Math.log(maxY) - Math.log(minY))) * 545;
  const labelOffset: Record<string, {dx: number; dy: number; anchor?: 'start' | 'end'}> = {
    江苏: {dx: 30, dy: 10},
    安徽: {dx: 34, dy: -24},
    云南: {dx: 36, dy: 28},
    河北: {dx: 30, dy: 44},
    江西: {dx: 28, dy: 14},
  };
  return (
    <Page>
      <Header title="右下区域，压力最集中" subtitle="竞争密度高，顶尖资源机会相对窄" />
      <svg width={w} height={h} style={{position: 'absolute', left: 95, top: 465}}>
        <rect x={0} y={0} width={w} height={h} fill="rgba(255,255,255,0.38)" rx={32} />
        <line x1={75} x2={815} y1={625} y2={625} stroke={GRID} strokeWidth={3} />
        <line x1={75} x2={75} y1={80} y2={625} stroke={GRID} strokeWidth={3} />
        <rect x={445} y={350} width={370} height={275} rx={24} fill="rgba(207,79,79,0.08)" />
        <text x={520} y={330} fill={RED} fontSize={34} fontWeight={900}>
          重点观察区域
        </text>
        {videoData.bubble.map((d, i) => {
          const progress = appear(frame, 18 + i * 1.5, 18);
          const r = 14 + ((d.size - minS) / (maxS - minS)) * 32;
          return (
            <g key={d.province} opacity={progress}>
              <circle
                cx={xScale(d.x)}
                cy={yScale(d.y)}
                r={r}
                fill={d.highlight ? RED : 'rgba(59,120,144,0.42)'}
                stroke={d.highlight ? '#8f2d2d' : 'rgba(32,40,45,0.35)'}
                strokeWidth={d.highlight ? 3 : 1.4}
              />
              {d.highlight ? (() => {
                const offset = labelOffset[d.province] ?? {dx: r + 8, dy: 9};
                return (
                  <>
                    <line
                      x1={xScale(d.x)}
                      y1={yScale(d.y)}
                      x2={xScale(d.x) + offset.dx - 8}
                      y2={yScale(d.y) + offset.dy - 8}
                      stroke="rgba(32,40,45,0.32)"
                      strokeWidth={2}
                    />
                    <text
                      x={xScale(d.x) + offset.dx}
                      y={yScale(d.y) + offset.dy}
                      fill={INK}
                      fontSize={27}
                      fontWeight={900}
                      textAnchor={offset.anchor ?? 'start'}
                    >
                      {d.province}
                    </text>
                  </>
                );
              })() : null}
            </g>
          );
        })}
        <text x={360} y={690} fontSize={27} fill={MUTED} fontWeight={750}>
          一分分差影响率 →
        </text>
        <text x={18} y={60} fontSize={27} fill={MUTED} fontWeight={750}>
          985比例 ↑
        </text>
      </svg>
      <Caption>右下区域代表分数竞争密、顶尖资源机会相对窄。江苏、安徽、云南、河北、江西，是重点观察对象。</Caption>
      <Footnote>横轴：一分分差影响率；纵轴：985比例；气泡：高分端厚尾</Footnote>
    </Page>
  );
};

const TiersScene = () => {
  const colors = [RED, GOLD, BLUE];
  return (
    <Page>
      <Header title="三类竞争结构" />
      <div style={{position: 'absolute', left: 70, right: 70, top: 315, display: 'grid', gap: 28}}>
        {videoData.tiers.map((tier, i) => (
          <SectionCard key={tier.name} title={tier.name} value={tier.items.join('、')} color={colors[i]} delay={12 + i * 10} />
        ))}
      </div>
      <Caption>各省都处在高强度竞争里。差异主要体现在：分数密度、高分聚集和顶尖资源机会。</Caption>
      <Footnote>本文比较的是本科线以上竞争结构</Footnote>
    </Page>
  );
};

const ClosingScene = () => (
  <Page>
    <Header title="真正的压力，来自结构组合" />
    <div style={{position: 'absolute', left: 95, right: 95, top: 455, display: 'grid', gap: 34}}>
      <SectionCard title="第一层" value="分数密度" color={BLUE} delay={10} />
      <SectionCard title="第二层" value="高分分布" color={PINK} delay={22} />
      <SectionCard title="第三层" value="机会结构" color={GOLD} delay={34} />
    </div>
    <Caption>把分布和机会放在一起看，才更接近高考竞争的真实压力结构。</Caption>
    <Footnote>数据口径见文章说明</Footnote>
  </Page>
);

const sceneComponents = [
  TitleScene,
  FrameworkScene,
  OverallScene,
  Top25Scene,
  MatrixScene,
  TailScene,
  CurveScene,
  OpportunityScene,
  BubbleScene,
  TiersScene,
  ClosingScene,
];

export const RollnessVideo = () => {
  let from = 0;
  return (
    <AbsoluteFill style={{backgroundColor: BG}}>
      <Audio src={staticFile('voiceover.m4a')} volume={0.92} />
      {sceneComponents.map((Component, i) => {
        const start = from;
        from += scenes[i].dur;
        return (
          <Sequence key={scenes[i].name} from={start} durationInFrames={scenes[i].dur}>
            <Component />
          </Sequence>
        );
      })}
    </AbsoluteFill>
  );
};

export {totalFrames};
