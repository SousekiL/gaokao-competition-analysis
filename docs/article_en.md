# Gaokao Scores Are Out. The Most Competitive Provinces May Not Be the Ones You Expected

> Source note: the original article was manually written in Chinese. This English version is an AI-assisted translation and light adaptation for this repository.

Which province has the most intense Gaokao competition?

That question is difficult to answer directly. Provinces use different exam structures, score-assignment rules, applicant pools, undergraduate cutoff lines, and admission plans. If we only compare raw scores, we mix exam difficulty with competition density.

This article treats "competition intensity" as a structure rather than as exam difficulty or education quality. A province looks more competitive when the room for error is lower, score intervals are denser, and students above the undergraduate cutoff are more concentrated toward the high-score end.

The analysis uses three perspectives:

1. **One-point influence rate**: how much rank movement is associated with one additional point.
2. **High-score thick tail**: whether above-cutoff students are more concentrated in the high-score range.
3. **985 opportunity structure**: whether 985 university seats are wide or narrow relative to the above-cutoff population.

The data includes 2025 provincial one-score-one-rank tables, undergraduate cutoff lines, and collected provincial enrollment plans for 985 universities. Provinces split into history and physics tracks are calculated by track; comprehensive provinces are calculated under a comprehensive category. All distribution metrics use only students at or above the undergraduate cutoff line.

## One-Point Influence Rate: How Many People Can One Point Move You Past?

The most direct metric is the **one-point influence rate**.

In the above-cutoff sample, this metric asks: on average, how many students' ranks are affected by one extra point? To make provinces comparable, the number is divided by the number of above-cutoff students and shown in permille.

The higher the value, the denser the score interval. One more point moves a student past more people, which means competition is tighter and the margin for error is lower.

First, look at the whole above-cutoff sample.

![Overall one-point influence rate](../figures/mobile/16_mobile_top100_point_gain_by_category.png)

For example, in the Jiangxi history track, one extra point above the undergraduate cutoff moves a student past about 5.71 permille of above-cutoff students, or roughly 272 people. In the Jiangsu history track, the same one point corresponds to about 5.67 permille, or roughly 320 people. In the Jiangsu physics track, it corresponds to about 4.54 permille, or roughly 936 people.

Jiangsu, Zhejiang, Tianjin, Anhui, Shanghai, Guangdong, Hebei, Jiangxi, and Yunnan all sit at relatively high levels. This suggests that their above-cutoff score distributions are dense not only at the top, but across the full above-cutoff range.

The maps below show the spatial pattern for history and physics categories.

![History-track one-point influence map](../figures/mobile/21_mobile_map_point_gain_history.png)

![Physics-track one-point influence map](../figures/mobile/22_mobile_map_point_gain_physics.png)

These maps are useful for seeing regional patterns, but they should be read within category. Comprehensive provinces and history/physics provinces do not have identical exam structures.

The full-sample metric shows the overall density above the undergraduate cutoff. If we only look at the top 25% of above-cutoff students, we get closer to what people usually mean by high-score competition.

![Top-25% one-point influence rate](../figures/mobile/13_mobile_top25_point_gain_by_category.png)

After entering the high-score range, the number of students falls, so the absolute number passed per point also falls. But one point can still matter a lot.

For example, in the top 25% of above-cutoff students, Jiangsu history moves about 2.87 permille, or roughly 162 people, per point. Yunnan history moves about 2.46 permille, or roughly 105 people. Jiangsu physics moves about 2.49 permille, or roughly 513 people.

The heatmap below puts top 25%, top 50%, top 75%, and the whole above-cutoff sample together.

![One-point influence heatmap](../figures/mobile/32_mobile_influence_heatmap.png)

Each row is a province and each column is a score segment. All four columns use the same permille scale. Darker color means higher one-point influence.

Overall, every province shows strong competition within the above-cutoff population. The common pattern is also clear: the full-sample influence rate is the highest, and the value falls as the range narrows to the top 75%, top 50%, and top 25%. This happens because the higher-score segment contains fewer students.

But the speed of decline differs by province. Some provinces remain relatively dense from the full sample to the top 25%, while others decline more sharply. This indicates that competition density is not distributed in the same way across provinces.

## High-Score Thick Tail: How Dense Is the High-Score End?

The one-point influence rate tells us how much rank movement one point creates. But it does not fully answer whether the above-cutoff population is concentrated at the high-score end.

The second metric is **high-score thick tail**. It measures the share of above-cutoff students who fall in the top 20% of the normalized above-cutoff score range. A higher share means the high-score end is thicker.

![High-score thick-tail ranking](../figures/mobile/29_mobile_mass_top20_by_category.png)

From this perspective, comprehensive provinces such as Tianjin, Shanghai, Beijing, and Zhejiang show a very visible high-score thick tail. Among history/physics provinces, Jiangsu, Chongqing, Ningxia, Liaoning, Jilin, and Inner Mongolia also rank relatively high.

This needs careful interpretation. Comprehensive provinces have different subject structures and score-assignment rules from history/physics provinces. They are useful references, but the result should not be read as "comprehensive provinces are always more competitive."

The high-score thick-tail metric describes the share of high-score students. A Beta curve can summarize the same structure as a distribution shape.

Scores above the undergraduate cutoff are normalized to the range from 0 to 1, and a Beta distribution is fitted to the normalized distribution. The more mass the curve places on the right, the more the above-cutoff population is concentrated toward higher scores.

![History-track distribution curve](../figures/mobile/17a_mobile_beta_undergrad_history.png)

![Physics-track distribution curve](../figures/mobile/17b_mobile_beta_undergrad_physics.png)

The curve trend is broadly consistent with the high-score thick-tail metric. Provinces with thicker high-score tails usually have curves that lean more to the right. Jiangsu, Shanghai, Tianjin, and Zhejiang are examples.

The curve is not meant to be a standalone ranking. It is better read as a shape summary: if a province has a high one-point influence rate, a thick high-score tail, and a right-leaning distribution curve, then its above-cutoff distribution has a clear high-score-forward structure.

## 985 Opportunity Ratio: Competition Also Depends on the Size of the Gate

The first two metrics describe competition itself. The third describes the opportunity structure in which that competition happens.

If one province has dense high-score competition but also more high-quality university seats, its pressure structure differs from a province where high-score competition is dense and top-university seats are narrow.

The opportunity-side metric is:

```text
985 opportunity ratio = 985 university seats / above-cutoff students
```

It is shown as seats per 10,000 above-cutoff students.

![985 opportunity ratio ranking](../figures/mobile/27_mobile_a29_985_rate_ranking.png)

Shanghai, Tianjin, Beijing, Xinjiang, Qinghai, Gansu, Chongqing, and Ningxia rank relatively high on this opportunity-side measure. Henan, Hebei, Guangxi, Liaoning, Guizhou, Jiangxi, Hunan, Jiangsu, Hainan, Inner Mongolia, Yunnan, and Anhui rank lower.

The 985 opportunity ratio cannot by itself define competition intensity. It is an opportunity indicator. Its meaning becomes clearer when combined with one-point influence.

The chart below combines 985 opportunity and the overall one-point influence rate. The farther right a province is, the denser its score competition. The lower it is, the narrower its 985 opportunity. The larger the bubble, the thicker the high-score tail.

![985 opportunity vs overall one-point influence](../figures/mobile/34_mobile_985_vs_top100_bubble.png)

The lower-right area represents dense competition and relatively narrow 985 opportunity. Jiangsu, Anhui, Yunnan, Hebei, Jiangxi, and Shandong remain relatively high-pressure cases in this view. Shanghai, Tianjin, and Zhejiang also show high competition density, but their 985 opportunity ratios are higher, so their pressure structure is different.

If we replace the x-axis with the top-25% one-point influence rate, we focus more directly on high-score competition.

![985 opportunity vs top-25% one-point influence](../figures/mobile/33_mobile_985_vs_top25_bubble.png)

Jiangsu, Anhui, Yunnan, Hebei, and Jiangxi remain important cases. These provinces combine relatively high high-score competition density with narrower 985 opportunity.

## Conclusion: Three Competition Structures

The data suggests that provinces should be discussed as different competition structures rather than as a simple "most competitive" ranking.

The first type is **high-pressure narrow-gate**. These provinces combine high competition density with a lower 985 opportunity ratio. Jiangsu, Anhui, Yunnan, Hebei, Jiangxi, Shandong, and Henan are representative.

Jiangsu is especially typical. It ranks high in both top-25% and overall one-point influence, shows a clear high-score concentration pattern, and does not have a wide 985 opportunity ratio. Under this metric system, Jiangsu is the clearest high-pressure narrow-gate case.

The second type is **high-pressure wide-gate**. These provinces also have high competition density, but their 985 opportunity ratio is relatively higher. Shanghai, Tianjin, Guangdong, Sichuan, Chongqing, Fujian, Ningxia, and Hubei are closer to this pattern.

They are not "easy" provinces. Their pressure structure is simply different: high-score competition is intense, but the top-university opportunity side is less narrow.

The third type is **dense-competition**. Other provinces can be understood within this broader category. Their competition may be intense in some segments, but competition density, high-score concentration, and 985 opportunity do not all reach the same extreme at once.

The province profile chart below compresses three dimensions into one view: overall one-point influence, high-score thick tail, and 985 narrow-gate pressure. The values are percentile-scaled for mobile readability, so it is not meant for exact reading. It is useful for seeing which provinces expand outward on multiple dimensions.

![Province competition profiles](../figures/mobile/35_mobile_province_radar_profiles.png)

If "competition intensity" means one point moves many ranks, Tianjin, Shanghai, Zhejiang, Jiangsu, Beijing, Anhui, Chongqing, Yunnan, Hebei, and Guangdong all stand out.

If it means the above-cutoff distribution is concentrated toward high scores, Shanghai, Tianjin, Beijing, Zhejiang, Jiangsu, and Chongqing deserve attention.

If it means high-score competition is dense while 985 opportunity is relatively narrow, Jiangsu, Anhui, Yunnan, Hebei, and Jiangxi are the most important cases to discuss.

The safest conclusion is not that one province is absolutely the hardest. The better conclusion is structural: Gaokao competition is shaped by score density, high-score distribution, and opportunity supply at the same time.

## Data Notes

- Data sources include 2025 provincial one-score-one-rank tables, 2025 undergraduate cutoff lines, and collected provincial 985 enrollment plan data.
- All distribution metrics use only students at or above the undergraduate cutoff line.
- The one-point influence rate is shown in permille.
- The high-score thick-tail metric uses the top 20% of the normalized above-cutoff score range.
- The 985 opportunity ratio uses a 29-university high-coverage subset due to data collection limits. Robustness checks suggested that province-level ordering was broadly stable across school subsets, so the metric is used for exploratory comparison.
- Special plans such as early admission, Sino-foreign programs, and special quota programs are not the focus of this analysis.
- The word "competition" in this repository refers only to above-cutoff distribution structure. It is not a judgment about exam difficulty, education quality, or admission fairness.
