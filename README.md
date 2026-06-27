# Gaokao Competition Structure Analysis

This repository contains data, charts, documents, and Remotion video code for a 2025 China Gaokao competition-structure analysis.

The analysis asks a narrow question: among students above the undergraduate cutoff line, which provinces show denser score competition, stronger high-score concentration, and narrower access to top university seats?

## Main Documents

- [English article translation](docs/article_en.md)
- [Methodology notes](docs/methodology.md)
- [Data inventory](docs/data_inventory.md)
- [Original Chinese article PDF](docs/original_chinese_article.pdf)

Note: the original article was manually written in Chinese. The English Markdown article in this repository is an AI-assisted translation and light adaptation.

## Repository Structure

- `data/source/`: source CSV files used as inputs.
- `data/source/raw_province_csv/`: province-level one-score-one-rank CSV files.
- `data/processed/`: cleaned and derived analysis tables.
- `analysis/`: Python scripts used during the analysis process.
- `figures/mobile/`: mobile-friendly chart images used in the article and video.
- `video/`: Remotion source code and rendered mobile video.

## Key Metrics

- **One-point influence rate**: average rank movement from one extra point, divided by the number of students above the undergraduate cutoff line.
- **High-score thick tail**: share of above-cutoff students in the top 20% of the normalized score range.
- **985 opportunity ratio**: 985 university seats divided by the number of students above the undergraduate cutoff line.

## Reproduce the Video

```bash
cd video
npm install
npm run data
npm run render
```

The rendered video is also included at:

- [video/out/gaokao-rollness-mobile.mp4](video/out/gaokao-rollness-mobile.mp4)

## Caveats

This is an exploratory distribution analysis. It should not be interpreted as a ranking of exam difficulty, education quality, or admission fairness.
