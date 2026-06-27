# Data Inventory

## Source Data

| Path | Description |
| --- | --- |
| `data/source/gaokao_2025_all.csv` | Combined 2025 one-score-one-rank table. |
| `data/source/undergraduate_cutoff_2025.csv` | 2025 undergraduate cutoff lines by province and category. |
| `data/source/985_enrollment_detail_final.csv` | Collected 985 university provincial enrollment plan records. |
| `data/source/raw_province_csv/` | Province-level raw CSV extracts. |

## Processed Data

| Path | Description |
| --- | --- |
| `data/processed/undergrad_score_points.csv` | Score-point table filtered to students at or above the undergraduate cutoff line. |
| `data/processed/point_gain_undergrad_only.csv` | One-point influence metrics for the top 25%, 50%, 75%, and 100% of above-cutoff students. |
| `data/processed/dimension_metrics_undergrad_only.csv` | High-score tail and related dimension metrics. |
| `data/processed/beta_undergrad_only_metrics.csv` | Beta distribution fit metrics for above-cutoff samples. |
| `data/processed/province_framework_metrics.csv` | Province-level joined metrics used for article-level interpretation. |
| `data/processed/a29_985_rate_by_province.csv` | 985 opportunity ratio by province using the collected high-coverage 985 subset. |
| `data/processed/a29_985_vs_top25_influence_quadrant.csv` | Data behind the 985 opportunity x one-point influence bubble chart. |
| `data/processed/undergrad_data_quality.csv` | Data quality checks for the undergraduate-only analysis sample. |

## Figure Files

All mobile-format figures are stored in `figures/mobile/`. The main article uses:

- `13_mobile_top25_point_gain_by_category.png`
- `16_mobile_top100_point_gain_by_category.png`
- `21_mobile_map_point_gain_history.png`
- `22_mobile_map_point_gain_physics.png`
- `29_mobile_mass_top20_by_category.png`
- `17a_mobile_beta_undergrad_history.png`
- `17b_mobile_beta_undergrad_physics.png`
- `27_mobile_a29_985_rate_ranking.png`
- `33_mobile_985_vs_top25_bubble.png`
- `34_mobile_985_vs_top100_bubble.png`
- `35_mobile_province_radar_profiles.png`

## Notes

- The analysis is based on students at or above the undergraduate cutoff line.
- For provinces split by history and physics tracks, metrics are calculated by category where possible.
- Comprehensive provinces are kept under a comprehensive category.
- The 985 enrollment metric uses a collected subset of 29 high-coverage 985 universities. Robustness checks suggested that province-level ordering was broadly stable across different school subsets, so this metric is used as an exploratory opportunity-side indicator.
