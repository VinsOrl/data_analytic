# Wealth, Health & Population — EDA (資料科學期末報告)

Exploratory data analysis of 142 countries, 1952–2025: life expectancy,
GDP per capita, and population. Original Gapminder panel (1952–2007)
extended to 2012/2017/2022/2025, chain-linked from UN World Population
Prospects 2024 (life expectancy & population; 2025 values are UN
medium-variant projections) and World Bank / IMF GDP-per-capita growth.
Per-row provenance is in the `source` column of the CSV.

- **Main dataset (CSV):** [`data/gapminder.csv`](data/gapminder.csv)
  (2,272 rows = 142 countries × 16 snapshots)
- Raw extension inputs: `data/raw/` (UN WPP indicators, World Bank WDI
  JSON, IMF PPPPC JSON)
- EDA code: `eda.py` (builds the dataset, summary, and report)
- Interactive dashboard: `app.py` (Streamlit, English / 繁體中文）
- Report: `EDA_REPORT.md` · Summary stats: `eda_summary.json`
- Presentation builder: `make_editable_pptx.py`

Author: 林新興 (111210556), 資料科學 final presentation.

Run the dashboard:

```bash
pip install -r requirements.txt
streamlit run app.py
```
