import React from 'react';
import {useCurrentFrame, useVideoConfig} from 'remotion';
import {videoData} from '../videoData';
import {SceneLayout} from '../components/SceneLayout';
import {SectionCard} from '../components/SectionCard';
import {Page} from '../components/Page';
import {BarChart} from '../components/charts/BarChart';
import {BubbleChart} from '../components/charts/BubbleChart';
import {CurveChart} from '../components/charts/CurveChart';
import {MapChart} from '../components/charts/MapChart';
import {NumberCardStack} from '../components/charts/NumberCard';
import {HeatmapChart} from '../components/charts/HeatmapChart';
import {ClosingPanel, TierPanel} from '../components/charts/TierPanel';
import {appear, drift} from '../utils/appear';
import {BLUE, PINK, GOLD} from '../theme';

export const TitleScene = () => {
  const frame = useCurrentFrame();
  return (
    <Page>
      <div
        style={{
          position: 'absolute',
          inset: 0,
          display: 'flex',
          flexDirection: 'column',
          justifyContent: 'center',
          padding: '80px 70px 120px',
        }}
      >
        <div
          style={{
            opacity: appear(frame, 0, 24),
            translate: `0 ${drift(frame, 0, 36)}px`,
          }}
        >
          <div style={{fontSize: 92, lineHeight: 1.08, fontWeight: 950}}>高考出分了，</div>
          <div style={{fontSize: 92, lineHeight: 1.08, fontWeight: 950, color: BLUE, marginTop: 8}}>
            哪个省更卷？
          </div>
          <div style={{fontSize: 46, lineHeight: 1.25, color: '#667080', marginTop: 44, fontWeight: 700}}>
            本科线以上的竞争结构
          </div>
        </div>
        <div
          style={{
            marginTop: 80,
            opacity: appear(frame, 24, 20),
            fontSize: 38,
            lineHeight: 1.4,
            fontWeight: 700,
            display: 'grid',
            gap: 20,
          }}
        >
          <div>每年出分后，大家都会问：到底哪个省更卷？</div>
          <div>这个问题，要放到本科线以上的竞争结构里看。</div>
        </div>
        <div style={{marginTop: 'auto', color: '#8c897f', fontSize: 24}}>
          2025年各省一分一段表、本科线、985招生计划
        </div>
      </div>
    </Page>
  );
};

export const FrameworkScene = () => (
  <SceneLayout
    title='我们从三个视角看"卷"'
    caption={
      <>
        分数越密，高分越集中，顶尖资源机会越窄，竞争压力越明显。
        <br />
        接下来直接看数据。
      </>
    }
    footnote="所有指标只统计本科线以上样本"
  >
    <div style={{display: 'grid', gap: 24, height: '100%'}}>
      <SectionCard title="一分分差影响率" value="分数密度" color={BLUE} delay={10} />
      <SectionCard title="高分端厚尾" value="高分聚集" color={PINK} delay={20} />
      <SectionCard title="顶尖资源机会结构" value="机会宽窄" color={GOLD} delay={30} />
    </div>
  </SceneLayout>
);

export const OverallCasesScene = () => (
  <SceneLayout
    title="1分，可能拉开几百人"
    subtitle="本科线以上整体竞争密度"
    caption="以江西、江苏为例，多考1分就能超过数百名考生。"
    footnote="折算基于本科线以上总人数；单位为‰"
  >
    <NumberCardStack items={videoData.overallExamples} accent={BLUE} />
  </SceneLayout>
);

export const OverallRankScene = () => (
  <SceneLayout
    title="整体一分分差影响率"
    subtitle="分数段最密的省份"
    caption="江苏、浙江、天津、安徽、上海等省份，本科线以上整体分数分布都很密。"
    footnote="单位为‰；数值越高竞争越密集"
  >
    <div style={{flex: 1, minHeight: 0}}>
      <BarChart data={videoData.overallBars.slice(0, 7)} unit="‰" color={BLUE} delay={8} height={980} />
    </div>
  </SceneLayout>
);

export const MapScene = () => {
  const frame = useCurrentFrame();
  const {durationInFrames} = useVideoConfig();
  const showPhysics = frame > durationInFrames / 2;
  return (
    <SceneLayout
      title="竞争密度的空间分布"
      subtitle={showPhysics ? '物理类口径' : '历史类口径'}
      caption="不同地区存在明显区域差异；地图展示各自口径下的相对位置。"
      footnote="普通/综合省份在历史与物理地图中均使用综合口径值"
    >
      <div style={{flex: 1, minHeight: 0, position: 'relative'}}>
        <div style={{position: 'absolute', inset: 0, opacity: showPhysics ? 0 : 1}}>
          <MapChart values={videoData.mapHistory} title="历史类 · 一分分差影响率" color={PINK} />
        </div>
        <div style={{position: 'absolute', inset: 0, opacity: showPhysics ? 1 : 0}}>
          <MapChart values={videoData.mapPhysics} title="物理类 · 一分分差影响率" color={BLUE} />
        </div>
      </div>
    </SceneLayout>
  );
};

export const Top25CasesScene = () => (
  <SceneLayout
    title="高分层，每1分也很关键"
    subtitle="本科线以上前25%"
    caption="进入头部区间后绝对人数减少，但每一分仍然对应明显的位次变化。"
    footnote="前25%指本科线以上头部区间"
  >
    <NumberCardStack items={videoData.top25Examples} accent={PINK} />
  </SceneLayout>
);

export const Top25RankScene = () => (
  <SceneLayout
    title="头部区间竞争密度"
    subtitle="前25%一分分差影响率排名"
    caption="天津、上海、浙江、江苏等省份，头部竞争依然十分激烈。"
    footnote="分母仍为本科线以上总人数"
  >
    <div style={{flex: 1, minHeight: 0}}>
      <BarChart data={videoData.top25Bars.slice(0, 7)} unit="‰" color={PINK} delay={8} height={980} />
    </div>
  </SceneLayout>
);

export const MatrixScene = () => (
  <SceneLayout
    title="竞争密度，在不同分段切换"
    subtitle="前25% → 前50% → 前75% → 整体"
    caption="从头部到整体，竞争密度会发生变化。有些省份在多个区间都保持较高水平。"
    footnote="颜色越深，一分影响率越高"
  >
    <div style={{flex: 1, minHeight: 0}}>
      <HeatmapChart rows={videoData.matrix} height={1040} />
    </div>
  </SceneLayout>
);

export const TailScene = () => (
  <SceneLayout
    title="高分段越厚，头部竞争越集中"
    subtitle="高分端厚尾指标"
    caption="高分端厚尾看的是头部聚集程度。高分段堆得越厚，竞争压力越集中。"
    footnote="统计本科线以上顶部20%分数区间人数占比"
  >
    <div style={{flex: 1, minHeight: 0}}>
      <BarChart data={videoData.tailRows.slice(0, 7)} unit="%" color={PINK} delay={10} max={11} height={980} />
    </div>
  </SceneLayout>
);

export const CurveScene = () => (
  <SceneLayout
    title="线上分布，谁更靠高分端？"
    subtitle="Beta 分布拟合"
    caption="曲线右侧越厚，说明线上分布越靠高分端。它和高分端厚尾指标，是同一件事的两种表达。"
    footnote="基于本科线以上归一化分数拟合；仅用于比较分布形态"
  >
    <div style={{flex: 1, minHeight: 0}}>
      <CurveChart curves={videoData.curves} height={1120} />
    </div>
  </SceneLayout>
);

export const OpportunityScene = () => (
  <SceneLayout
    title="机会结构，会改变压力的含义"
    subtitle="985 招生比例（每万人）"
    caption="同样是高分密集，名额结构不同，压力结构也不同。"
    footnote="985比例 = 985名额 / 本科线以上人数"
  >
    <div style={{flex: 1, minHeight: 0}}>
      <BarChart data={videoData.rateRows.slice(0, 7)} unit="" color={GOLD} delay={10} height={980} />
    </div>
  </SceneLayout>
);

export const BubbleScene = () => (
  <SceneLayout
    title="右下区域，压力最集中"
    subtitle="竞争密度高，顶尖资源机会相对窄"
    caption="江苏、安徽、云南、河北、江西，是重点观察对象。"
    footnote="横轴：一分分差影响率；纵轴：985比例；气泡：高分端厚尾"
  >
    <div style={{flex: 1, minHeight: 0}}>
      <BubbleChart data={videoData.bubble} height={1180} />
    </div>
  </SceneLayout>
);

export const TiersScene = () => (
  <SceneLayout
    title="三类竞争结构"
    caption="各省都处在高强度竞争里。差异主要体现在分数密度、高分聚集和顶尖资源机会。"
    footnote="本文比较的是本科线以上竞争结构"
  >
    <TierPanel tiers={videoData.tiers} />
  </SceneLayout>
);

export const ClosingScene = () => (
  <SceneLayout
    title="真正的压力，来自结构组合"
    caption="把分布和机会放在一起看，才更接近高考竞争的真实压力结构。本文讨论的是竞争结构，而非考试难度排名。"
    footnote="数据口径见文章说明"
  >
    <ClosingPanel />
  </SceneLayout>
);

export const sceneList = [
  {name: 'Title', Component: TitleScene, durSec: 18},
  {name: 'Framework', Component: FrameworkScene, durSec: 19},
  {name: 'OverallCases', Component: OverallCasesScene, durSec: 19},
  {name: 'OverallRank', Component: OverallRankScene, durSec: 19},
  {name: 'Map', Component: MapScene, durSec: 22},
  {name: 'Top25Cases', Component: Top25CasesScene, durSec: 19},
  {name: 'Top25Rank', Component: Top25RankScene, durSec: 19},
  {name: 'Matrix', Component: MatrixScene, durSec: 21},
  {name: 'Tail', Component: TailScene, durSec: 22},
  {name: 'Curves', Component: CurveScene, durSec: 25},
  {name: 'Opportunity', Component: OpportunityScene, durSec: 22},
  {name: 'Bubble', Component: BubbleScene, durSec: 25},
  {name: 'Tiers', Component: TiersScene, durSec: 22},
  {name: 'Closing', Component: ClosingScene, durSec: 17},
] as const;
