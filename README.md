# Gaokao Admission Analysis (Version 2)

Enhanced analysis of Chinese National College Entrance Examination (Gaokao) admission data with improved data processing pipeline and interactive visualizations.

## Overview

Version 2 introduces:
- Streamlined ETL (Extract, Transform, Load) pipeline
- Quarto-based reproducible reports
- Enhanced data cleaning procedures
- Improved visualization capabilities

## Project Structure

```
gaokao-admission-analysis-v2/
├── data/           # Raw and processed admission data
├── main/           # Analysis scripts
│   ├── main.qmd                 # Main Quarto analysis document
│   └── etl.R                    # ETL pipeline
├── figure/         # Generated figures
├── plot/           # Static plots
└── README_files/   # Supporting files for README
```

## Features

- **ETL Pipeline**: Automated data extraction and transformation from Excel files
- **Quarto Reports**: Reproducible analysis documents with embedded R code
- **Interactive Analysis**: Dynamic visualizations and statistical summaries
- **Multi-year Comparison**: Trend analysis across admission years

## Requirements

- R (>= 4.0)
- Quarto (>= 1.3)
- Required R packages:
  - `tidyverse`
  - `readxl`
  - `ggplot2`
  - `knitr`

## Installation

```r
# Install required packages
install.packages(c("tidyverse", "readxl", "ggplot2", "knitr"))
```

## Usage

### Running the Analysis

```r
# Load ETL functions
source("main/etl.R")

# Render Quarto report
quarto render main/main.qmd
```

### Generating Visualizations

The analysis automatically generates:
- Admission score distributions
- Major popularity trends
- University competitiveness rankings
- Year-over-year comparisons

## Output

- HTML report with embedded visualizations
- Static plots in `plot/` directory
- Processed data files

## Author

**Liu, Felix**
Email: wfliu127@gmail.com

## License

MIT License

---

*Last updated: 2026-02-09*
