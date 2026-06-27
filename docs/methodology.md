# Methodology

## Scope

The analysis focuses only on students at or above the 2025 undergraduate cutoff line. This makes the comparison less sensitive to incomplete low-end score tables and keeps the analysis aligned with the part of the distribution where undergraduate admission competition occurs.

This is not a direct comparison of raw scores across provinces. It is a comparison of within-province distribution structure.

## Metric 1: One-Point Influence Rate

For each province/category, the one-score-one-rank table is converted into score-point counts. Within the above-cutoff sample, the analysis computes how many students are passed, on average, when a student gains one extra point.

The rate is reported as:

```text
average students passed per point / above-cutoff student count * 1000
```

The unit is permille. Higher values mean the score interval is denser: one point corresponds to a larger rank movement.

The metric is calculated for:

- top 25% of above-cutoff students
- top 50%
- top 75%
- top 100%

The top 25% version is used as the primary high-score competition density indicator.

## Metric 2: High-Score Thick Tail

Scores above the undergraduate cutoff are normalized:

```text
x = (score - undergraduate_cutoff + 0.5) / (max_score - undergraduate_cutoff + 1)
```

The high-score thick-tail indicator is the share of above-cutoff students whose normalized score is in the top 20% of the score range.

Higher values mean more above-cutoff students are concentrated near the high-score end.

## Metric 3: Beta Distribution Shape

The normalized above-cutoff score distribution is also summarized with a Beta distribution fit. The curve is used as a visual summary of distribution shape.

The interpretation is simple:

- a curve with more mass on the right means the above-cutoff distribution is more concentrated toward higher scores;
- the curve is not used as a standalone final ranking;
- it is read together with the high-score thick-tail metric.

## Metric 4: 985 Opportunity Ratio

The opportunity-side metric is:

```text
985 enrollment seats / above-cutoff student count * 10000
```

The unit is seats per 10,000 above-cutoff students.

Because the collected 985 dataset does not cover every 985 university equally, the main chart uses a high-coverage subset of 29 universities. The chart title and notes call this "985 university opportunity" for readability, while the note clarifies the data collection limit.

## Final Interpretation

The main interpretation combines:

1. top-25% one-point influence rate,
2. high-score thick tail and Beta distribution shape,
3. 985 opportunity ratio.

The strongest "high-pressure narrow-gate" cases are provinces that combine high score density, high high-score concentration, and lower relative 985 opportunity.

## Caveats

- Exam structures, subject combinations, and score assignment rules differ by province.
- Comprehensive-category provinces and history/physics-track provinces are not perfectly equivalent.
- The 985 enrollment data is collected from public web sources and should be sampled against official plans before formal publication.
- The analysis describes competition structure, not exam difficulty, education quality, or individual admission probability.
