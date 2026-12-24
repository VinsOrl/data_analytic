# EDA Report — Wealth, Health & Population (Gapminder, 1952–2025)

## Questions
1. How are life expectancy, GDP per capita, and population distributed?
2. Is richer associated with longer life — and is the relationship linear?
3. How do continents and time periods differ?
4. Which countries are outliers or anomalies, and why?

## Data & quality
- **2,272 rows** = 142 countries × 16 snapshots
  (1952–2025: every 5 years to 2022, plus 2025).
  [142] countries in every snapshot.
- 1952–2007: original Gapminder panel (Plotly bundle). 2012/2017/2022/2025:
  extension chain-linked from each country's 2007 values — life expectancy and
  population from UN World Population Prospects 2024, GDP per capita growth
  from World Bank constant-PPP series (IMF fallback incl. Taiwan). The `source`
  column records provenance row by row. **2025 life expectancy/population are
  UN medium-variant projections, not measurements** (UN estimates end in 2023;
  World Bank life expectancy ends in 2024); 2025 GDP is World Bank/IMF data.
- Missing values: 19 GDP-per-capita cells in extension years for
  countries with no usable World Bank/IMF series (see `missing_gdp_by_year` in
  eda_summary.json) — left missing, never invented. Duplicate country–years:
  0.
- Identifier fix: the original data coded both Koreas as `KOR`; North Korea is
  recoded `PRK`, so `iso_alpha` now has 142 unique codes.
- Chain-linking preserves the original levels and applies modern growth rates,
  so extension GDP levels are in the original series' dollars, not 2021 dollars.

## Distributions (look before you correlate)
| variable | median | mean | skew | IQR outliers |
|---|---|---|---|---|
| lifeExp (years) | 64.4 | 62.2 | -0.38 | 1 |
| gdpPercap ($) | 4,161 | 8,762 | 2.79 | 201 |
| pop | 8,318,106 | 34,884,967 | 8.26 | 276 |

GDP per capita and population are heavily right-skewed (a few very rich / very
populous countries). On a log10 scale the skew nearly vanishes
(gdpPercap 2.79 → log 0.06;
pop 8.26 → log 0.06), so log axes are the
honest default for both. Life expectancy is roughly symmetric.

## Relationships
- Life expectancy vs GDP per capita: Pearson r = **0.63**
  on the raw scale, but **0.82** against log10 GDP
  (Spearman ρ = 0.84). The association is strong but
  **diminishing**: going from $500 to $5,000 buys far more life expectancy than
  $30,000 to $40,000. This is association, not proof that GDP *causes* longevity.
- Population size is essentially unrelated to life expectancy
  (r = 0.08 raw, 0.20 log).

## Groups & time
- Median life expectancy rose from **45.1 years (1952)** to
  **74.6 (2025)**; median GDP per capita went
  $1,969 → $8,012.
  Note the COVID-era dent: median life expectancy
  73.9 (2017) → 73.9 (2022) →
  74.6 (2025).
- In 2025 the continent gap remained large: median life expectancy
  Oceania 83.3 / Europe 81.5
  vs Africa 61.4 years (note: Oceania is only 2 countries).
- Median country gained 23.1 years of life expectancy 1952→2025;
  largest gains: Indonesia (+36.7), Saudi Arabia (+37.0), Oman (+42.9).
  Countries ending lower than they started: 0
  (none).

## Outliers & anomalies (explain, don't delete)
- Richest rows: Kuwait 1957 ($113,523), Kuwait 1972 ($109,348), Kuwait 1952 ($108,382), Kuwait 1962 ($95,458), Kuwait 1967 ($80,895)
  — resource/finance wealth with only middling-to-good life expectancy.
- Sharpest snapshot-to-snapshot life-expectancy drops:
  - Central African Republic 2022: -26.4 years (to 14.2)
  - Rwanda 1992: -20.4 years (to 23.6)
  - Zimbabwe 1997: -13.6 years (to 46.8)
  - Lesotho 2002: -11.0 years (to 44.6)
  - Swaziland 2002: -10.4 years (to 43.9)
  Most align with known crises (the Rwanda snapshot labelled 1992 captures the
  early-1990s catastrophe including the 1994 genocide; HIV/AIDS in southern Africa;
  Syria's civil war). One does not: Central African Republic 2022 is an implausible
  spike present in the UN WPP2024 source itself (18.8 years in 2022, rebounding to
  57.4 in 2023) — a modelling artefact to flag, not a measurement. Anomalies should
  be investigated, not trimmed away. Note the
  early snapshot labels are period estimates, not single-year measurements, and
  the final step (2022→2025) spans 3 years, not 5.

## Taiwan (in the data)
Taiwan 1952 → 2025: life expectancy 58.5 → 81.3 years,
GDP per capita $1,207 → $53,062
(44.0×), population
23.3M in 2025 — one of the strongest wealth-and-health
trajectories in the panel. (Taiwan's official 2025 life expectancy is 81.27 years;
the chain-linked UN-based figure here is 81.3.)

## Limitations
- 5-year snapshots hide within-period shocks (the 2022 snapshot only partly
  captures COVID-19 mortality); 142 countries exclude many small states.
- Extension years are chain-linked from 2007 levels using UN/World Bank/IMF
  growth — consistent over time, but levels inherit the original series'
  definitions and any error in its 2007 values. 2025 life/population are UN
  projections. A few extension GDP cells are missing (no source).
- Country-level aggregates: within-country inequality is invisible (ecological fallacy risk).
- Continent is a crude grouping (Oceania n=2).
- Correlation ≠ causation: institutions, disease burden, education, and conflict confound GDP ↔ longevity.
