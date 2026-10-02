# Gaokao Admission Analysis

Analysis of Chinese National College Entrance Examination (Gaokao) admission data, focusing on university admission scores and major-specific trends across different provinces.

## Overview

This project analyzes Gaokao admission data to understand:
- Provincial admission score trends
- Major-specific admission patterns
- University competitiveness across regions
- Year-over-year changes in admission requirements

## Project Structure

```
gaokao-admission-analysis/
├── data/           # Raw admission data by province and year
├── main/           # Main analysis scripts
│   ├── main.R                    # Primary analysis pipeline
│   ├── major.R                   # Major-level analysis
│   ├── major_shandong.R         # Shandong province analysis
│   └── major_zhejiang.R         # Zhejiang province analysis
├── plot/           # Generated visualizations
└── ppt/            # Presentation materials
```

## Data Sources

- Provincial education department admission data (2020-2023)
- Covers Shandong and Zhejiang provinces
- Includes university names, majors, and admission score lines

## Requirements

- R (>= 4.0)
- Required packages:
  - `tidyverse`
  - `ggplot2`
  - `readxl`

## Usage

```r
# Run main analysis
source("main/main.R")

# Generate province-specific visualizations
source("main/major_shandong.R")
source("main/major_zhejiang.R")
```

## Visualizations

The project generates various visualizations including:
- Admission score distributions by major
- University ranking trends
- Provincial comparison charts
- Major competitiveness rankings

## Author

**Liu, Felix**
Email: wfliu127@gmail.com

## License

MIT License

---

*Last updated: 2026-02-09*
