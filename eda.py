#!/usr/bin/env python3
"""
Reproducible EDA: wealth, health & population (142 countries, 1952-2025).

Original panel: Gapminder as bundled with Plotly, 1952-2007, 5-year snapshots.
Extension (added 2026-12-24 at Orlin's request): snapshots 2012, 2017, 2022,
2025, chain-linked from each country's 2007 original values so there is no
definition jump at the splice:
  - life expectancy & population: UN World Population Prospects 2024
    (estimates to 2023; 2025 is the medium-variant projection, flagged in
    the `source` column). Life: additive splice (change since 2007).
    Population: growth-ratio splice.
  - GDP per capita: World Bank WDI GDP per capita PPP, constant 2021 intl $
    (NY.GDP.PCAP.PP.KD), growth-ratio splice. Countries the World Bank does
    not cover (incl. Taiwan) fall back to IMF WEO GDP per capita PPP
    (current intl $, PPPPC) growth deflated by the US current-vs-constant
    factor. A few countries have no usable GDP source in some extension
    years; those cells are left missing, never invented.

EDA principles followed:
  1. State the questions before touching the data.
  2. Check provenance, shape, types, missingness, duplicates, panel balance.
  3. Look at distributions (centre, spread, skew) before relationships.
  4. Transform skewed variables (log10) and show the effect.
  5. Compare Pearson vs Spearman; correlation is not causation.
  6. Segment by group (continent) and time; watch for Simpson-type effects.
  7. Hunt outliers/anomalies and explain them, don't silently drop them.
  8. Record limitations and what the data cannot answer.

Outputs: data/gapminder.csv, eda_summary.json, EDA_REPORT.md
Raw extension inputs are cached in data/raw/ (downloaded if absent).
"""
import json
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px

BASE = Path(__file__).resolve().parent
RAW = BASE / "data" / "raw"
NUM = ["lifeExp", "pop", "gdpPercap"]
EXT_YEARS = [2012, 2017, 2022, 2025]
BASE_YEAR = 2007


def fetch(url: str, dest: Path) -> Path:
    if not dest.exists() or dest.stat().st_size == 0:
        dest.parent.mkdir(parents=True, exist_ok=True)
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=120) as r:
            dest.write_bytes(r.read())
    return dest


def iqr_outliers(s: pd.Series) -> int:
    s = s.dropna()
    q1, q3 = s.quantile([0.25, 0.75])
    iqr = q3 - q1
    return int(((s < q1 - 1.5 * iqr) | (s > q3 + 1.5 * iqr)).sum())


def build_extended() -> pd.DataFrame:
    orig = px.data.gapminder().sort_values(["country", "year"]).reset_index(drop=True)
    # Fix the original identifier flaw: North Korea was coded KOR (same as South).
    orig.loc[orig.country == "Korea, Dem. Rep.", "iso_alpha"] = "PRK"
    orig["source"] = "Gapminder original (1952-2007)"

    countries = orig[["country", "continent", "iso_alpha", "iso_num"]].drop_duplicates()
    base = orig[orig.year == BASE_YEAR].set_index("iso_alpha")

    # --- UN WPP2024: life expectancy + population, all 142 countries --------
    un_path = fetch(
        "https://datahub.io/core/world-population-prospects/_r/-/data/population-indicators.csv",
        RAW / "un_wpp_indicators.csv")
    un = pd.read_csv(un_path)
    un = un[un.iso3.isin(countries.iso_alpha)]
    un_piv_life = un.pivot_table(index="iso3", columns="year", values="life_expectancy")
    un_piv_pop = un.pivot_table(index="iso3", columns="year", values="population")

    # --- World Bank: GDP per capita PPP constant 2021 -----------------------
    wb_path = fetch(
        "https://api.worldbank.org/v2/country/all/indicator/NY.GDP.PCAP.PP.KD"
        "?format=json&per_page=20000&date=2007:2025",
        RAW / "wb_NY.GDP.PCAP.PP.KD.json")
    wb_records = json.loads(wb_path.read_text())[1]
    wb = pd.DataFrame([{"iso": r["countryiso3code"], "year": int(r["date"]),
                        "value": r["value"]} for r in wb_records
                       if r["countryiso3code"]])
    wb_piv = wb.pivot_table(index="iso", columns="year", values="value")

    # --- IMF WEO fallback: GDP per capita PPP, current intl $ ---------------
    imf_path = fetch("https://www.imf.org/external/datamapper/api/v1/PPPPC",
                     RAW / "imf_ppppc.json")
    imf = json.loads(imf_path.read_text())["values"]["PPPPC"]

    def imf_val(iso, year):
        v = imf.get(iso, {}).get(str(year))
        return float(v) if v is not None else np.nan

    # US inflation factor per year: current-$ growth / constant-$ growth.
    def us_factor(year):
        cur = imf_val("USA", year) / imf_val("USA", BASE_YEAR)
        const = wb_piv.loc["USA", year] / wb_piv.loc["USA", BASE_YEAR]
        return cur / const

    rows = []
    for _, c in countries.iterrows():
        iso = c.iso_alpha
        b = base.loc[iso]
        for year in EXT_YEARS:
            life = b.lifeExp + (un_piv_life.loc[iso, year] - un_piv_life.loc[iso, BASE_YEAR])
            pop = b["pop"] * (un_piv_pop.loc[iso, year] / un_piv_pop.loc[iso, BASE_YEAR])
            gdp, gdp_src = np.nan, "missing (no WB/IMF source)"
            if iso in wb_piv.index and pd.notna(wb_piv.loc[iso, BASE_YEAR]) \
                    and year in wb_piv.columns and pd.notna(wb_piv.loc[iso, year]):
                gdp = b.gdpPercap * (wb_piv.loc[iso, year] / wb_piv.loc[iso, BASE_YEAR])
                gdp_src = "World Bank constant PPP growth"
            elif pd.notna(imf_val(iso, BASE_YEAR)) and pd.notna(imf_val(iso, year)):
                growth = (imf_val(iso, year) / imf_val(iso, BASE_YEAR)) / us_factor(year)
                gdp = b.gdpPercap * growth
                gdp_src = "IMF PPP growth (US-deflated)"
            period = "UN projection" if year >= 2024 else "UN estimate"
            rows.append({
                "country": c.country, "continent": c.continent, "year": year,
                "lifeExp": round(float(life), 3), "pop": int(round(pop)),
                "gdpPercap": round(float(gdp), 2) if pd.notna(gdp) else np.nan,
                "iso_alpha": iso, "iso_num": c.iso_num,
                "source": f"Extension: UN WPP2024 life/pop ({period}) + GDP {gdp_src}, "
                          f"chain-linked from 2007",
            })
    ext = pd.DataFrame(rows)
    df = pd.concat([orig, ext], ignore_index=True).sort_values(
        ["country", "year"]).reset_index(drop=True)
    return df


def main() -> None:
    df = build_extended()
    (BASE / "data").mkdir(exist_ok=True)
    df.to_csv(BASE / "data" / "gapminder.csv", index=False)
    last = int(df.year.max())

    df["log_gdp"] = np.log10(df["gdpPercap"])
    df["log_pop"] = np.log10(df["pop"])

    # --- structure / quality -------------------------------------------------
    quality = {
        "rows": int(len(df)),
        "columns": [c for c in df.columns if c not in ("log_gdp", "log_pop")],
        "countries": int(df.country.nunique()),
        "years": sorted(int(y) for y in df.year.unique()),
        "continents": df.continent.value_counts().to_dict(),
        "missing_by_column": {c: int(df[c].isna().sum())
                              for c in df.columns if c not in ("log_gdp", "log_pop")},
        "missing_gdp_by_year": {str(int(y)): int(n) for y, n in
                                df[df.gdpPercap.isna()].groupby("year").size().items()},
        "duplicate_country_year": int(df.duplicated(["country", "year"]).sum()),
        "countries_per_year": sorted(int(n) for n in df.groupby("year").country.nunique().unique()),
        "iso_alpha_unique": int(df.iso_alpha.nunique()),
        "iso_shared": {
            k: sorted(v)
            for k, v in df.groupby("iso_alpha").country.unique().items()
            if len(v) > 1
        },
    }

    # --- distributions -------------------------------------------------------
    dist = {}
    for c in NUM + ["log_gdp", "log_pop"]:
        s = df[c].dropna()
        dist[c] = {
            "min": float(s.min()), "q1": float(s.quantile(0.25)),
            "median": float(s.median()), "mean": float(s.mean()),
            "q3": float(s.quantile(0.75)), "max": float(s.max()),
            "std": float(s.std()), "skew": float(s.skew()),
            "iqr_outliers": iqr_outliers(s),
        }

    # --- relationships -------------------------------------------------------
    pearson = df[["lifeExp", "pop", "gdpPercap", "log_gdp", "log_pop"]].corr(method="pearson")
    spearman = df[["lifeExp", "pop", "gdpPercap"]].corr(method="spearman")
    rel = {
        "pearson_lifeExp_gdpPercap": float(pearson.loc["lifeExp", "gdpPercap"]),
        "pearson_lifeExp_log_gdp": float(pearson.loc["lifeExp", "log_gdp"]),
        "spearman_lifeExp_gdpPercap": float(spearman.loc["lifeExp", "gdpPercap"]),
        "pearson_lifeExp_pop": float(pearson.loc["lifeExp", "pop"]),
        "pearson_lifeExp_log_pop": float(pearson.loc["lifeExp", "log_pop"]),
    }

    # --- group + time ---------------------------------------------------------
    by_year = df.groupby("year")[["lifeExp", "gdpPercap", "pop"]].median()
    by_cont_last = df[df.year == last].groupby("continent")[["lifeExp", "gdpPercap"]].median()
    by_cont_all = df.groupby("continent")[["lifeExp", "gdpPercap"]].median()

    # --- change 1952 -> last ---------------------------------------------------
    piv_life = df.pivot(index="country", columns="year", values="lifeExp")
    piv_gdp = df.pivot(index="country", columns="year", values="gdpPercap")
    life_change = (piv_life[last] - piv_life[1952]).sort_values()
    gdp_ratio = (piv_gdp[last] / piv_gdp[1952]).sort_values()

    # --- anomalies --------------------------------------------------------------
    d = df.copy()
    d["d_life"] = d.groupby("country").lifeExp.diff()
    worst_drops = d.nsmallest(5, "d_life")[["country", "continent", "year", "lifeExp", "d_life"]]
    top_gdp = df.nlargest(5, "gdpPercap")[["country", "year", "gdpPercap", "lifeExp"]]

    taiwan = df[df.country == "Taiwan"][["year", "lifeExp", "gdpPercap", "pop"]]

    summary = {
        "quality": quality,
        "distributions": dist,
        "relationships": rel,
        "median_by_year": {str(int(k)): {c: float(v) for c, v in row.items()}
                           for k, row in by_year.iterrows()},
        f"median_by_continent_{last}": {k: {c: float(v) for c, v in row.items()}
                                        for k, row in by_cont_last.iterrows()},
        "median_by_continent_all_years": {k: {c: float(v) for c, v in row.items()}
                                          for k, row in by_cont_all.iterrows()},
        f"life_change_1952_{last}": {
            "smallest": {k: float(v) for k, v in life_change.head(3).items()},
            "largest": {k: float(v) for k, v in life_change.tail(3).items()},
            "median": float(life_change.median()),
            "countries_declined": int((life_change < 0).sum()),
        },
        f"gdp_ratio_1952_{last}": {
            "smallest": {k: float(v) for k, v in gdp_ratio.head(3).items()},
            "largest": {k: float(v) for k, v in gdp_ratio.tail(3).items()},
            "median": float(gdp_ratio.median()),
        },
        "worst_snapshot_life_drops": worst_drops.to_dict("records"),
        "top_gdp_percap_rows": top_gdp.to_dict("records"),
        "taiwan": taiwan.to_dict("records"),
    }
    (BASE / "eda_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    # --- report ------------------------------------------------------------------
    r = rel
    missing_gdp = quality["missing_by_column"].get("gdpPercap", 0)
    report = f"""# EDA Report — Wealth, Health & Population (Gapminder, 1952–{last})

## Questions
1. How are life expectancy, GDP per capita, and population distributed?
2. Is richer associated with longer life — and is the relationship linear?
3. How do continents and time periods differ?
4. Which countries are outliers or anomalies, and why?

## Data & quality
- **{quality['rows']:,} rows** = {quality['countries']} countries × {len(quality['years'])} snapshots
  ({quality['years'][0]}–{last}: every 5 years to 2022, plus 2025).
  {quality['countries_per_year']} countries in every snapshot.
- 1952–2007: original Gapminder panel (Plotly bundle). 2012/2017/2022/2025:
  extension chain-linked from each country's 2007 values — life expectancy and
  population from UN World Population Prospects 2024, GDP per capita growth
  from World Bank constant-PPP series (IMF fallback incl. Taiwan). The `source`
  column records provenance row by row. **2025 life expectancy/population are
  UN medium-variant projections, not measurements** (UN estimates end in 2023;
  World Bank life expectancy ends in 2024); 2025 GDP is World Bank/IMF data.
- Missing values: {missing_gdp} GDP-per-capita cells in extension years for
  countries with no usable World Bank/IMF series (see `missing_gdp_by_year` in
  eda_summary.json) — left missing, never invented. Duplicate country–years:
  {quality['duplicate_country_year']}.
- Identifier fix: the original data coded both Koreas as `KOR`; North Korea is
  recoded `PRK`, so `iso_alpha` now has {quality['iso_alpha_unique']} unique codes.
- Chain-linking preserves the original levels and applies modern growth rates,
  so extension GDP levels are in the original series' dollars, not 2021 dollars.

## Distributions (look before you correlate)
| variable | median | mean | skew | IQR outliers |
|---|---|---|---|---|
| lifeExp (years) | {dist['lifeExp']['median']:.1f} | {dist['lifeExp']['mean']:.1f} | {dist['lifeExp']['skew']:.2f} | {dist['lifeExp']['iqr_outliers']} |
| gdpPercap ($) | {dist['gdpPercap']['median']:,.0f} | {dist['gdpPercap']['mean']:,.0f} | {dist['gdpPercap']['skew']:.2f} | {dist['gdpPercap']['iqr_outliers']} |
| pop | {dist['pop']['median']:,.0f} | {dist['pop']['mean']:,.0f} | {dist['pop']['skew']:.2f} | {dist['pop']['iqr_outliers']} |

GDP per capita and population are heavily right-skewed (a few very rich / very
populous countries). On a log10 scale the skew nearly vanishes
(gdpPercap {dist['gdpPercap']['skew']:.2f} → log {dist['log_gdp']['skew']:.2f};
pop {dist['pop']['skew']:.2f} → log {dist['log_pop']['skew']:.2f}), so log axes are the
honest default for both. Life expectancy is roughly symmetric.

## Relationships
- Life expectancy vs GDP per capita: Pearson r = **{r['pearson_lifeExp_gdpPercap']:.2f}**
  on the raw scale, but **{r['pearson_lifeExp_log_gdp']:.2f}** against log10 GDP
  (Spearman ρ = {r['spearman_lifeExp_gdpPercap']:.2f}). The association is strong but
  **diminishing**: going from $500 to $5,000 buys far more life expectancy than
  $30,000 to $40,000. This is association, not proof that GDP *causes* longevity.
- Population size is essentially unrelated to life expectancy
  (r = {r['pearson_lifeExp_pop']:.2f} raw, {r['pearson_lifeExp_log_pop']:.2f} log).

## Groups & time
- Median life expectancy rose from **{by_year.loc[1952,'lifeExp']:.1f} years (1952)** to
  **{by_year.loc[last,'lifeExp']:.1f} ({last})**; median GDP per capita went
  ${by_year.loc[1952,'gdpPercap']:,.0f} → ${by_year.loc[last,'gdpPercap']:,.0f}.
  Note the COVID-era dent: median life expectancy
  {by_year.loc[2017,'lifeExp']:.1f} (2017) → {by_year.loc[2022,'lifeExp']:.1f} (2022) →
  {by_year.loc[last,'lifeExp']:.1f} ({last}).
- In {last} the continent gap remained large: median life expectancy
  Oceania {by_cont_last.loc['Oceania','lifeExp']:.1f} / Europe {by_cont_last.loc['Europe','lifeExp']:.1f}
  vs Africa {by_cont_last.loc['Africa','lifeExp']:.1f} years (note: Oceania is only 2 countries).
- Median country gained {life_change.median():.1f} years of life expectancy 1952→{last};
  largest gains: {', '.join(f"{k} (+{v:.1f})" for k, v in life_change.tail(3).items())}.
  Countries ending lower than they started: {int((life_change < 0).sum())}
  ({', '.join(f"{k} ({v:.1f})" for k, v in life_change.head(3).items() if v < 0) or 'none'}).

## Outliers & anomalies (explain, don't delete)
- Richest rows: {', '.join(f"{row.country} {int(row.year)} (${row.gdpPercap:,.0f})" for row in top_gdp.itertuples())}
  — resource/finance wealth with only middling-to-good life expectancy.
- Sharpest snapshot-to-snapshot life-expectancy drops:
""" + "\n".join(
        f"  - {row.country} {int(row.year)}: {row.d_life:.1f} years (to {row.lifeExp:.1f})"
        for row in worst_drops.itertuples()
    ) + f"""
  Most align with known crises (the Rwanda snapshot labelled 1992 captures the
  early-1990s catastrophe including the 1994 genocide; HIV/AIDS in southern Africa;
  Syria's civil war). One does not: Central African Republic 2022 is an implausible
  spike present in the UN WPP2024 source itself (18.8 years in 2022, rebounding to
  57.4 in 2023) — a modelling artefact to flag, not a measurement. Anomalies should
  be investigated, not trimmed away. Note the
  early snapshot labels are period estimates, not single-year measurements, and
  the final step (2022→2025) spans 3 years, not 5.

## Taiwan (in the data)
Taiwan 1952 → {last}: life expectancy {taiwan.iloc[0]['lifeExp']:.1f} → {taiwan.iloc[-1]['lifeExp']:.1f} years,
GDP per capita ${taiwan.iloc[0]['gdpPercap']:,.0f} → ${taiwan.iloc[-1]['gdpPercap']:,.0f}
({taiwan.iloc[-1]['gdpPercap']/taiwan.iloc[0]['gdpPercap']:.1f}×), population
{taiwan.iloc[-1]['pop']/1e6:.1f}M in {last} — one of the strongest wealth-and-health
trajectories in the panel. (Taiwan's official 2025 life expectancy is 81.27 years;
the chain-linked UN-based figure here is {taiwan.iloc[-1]['lifeExp']:.1f}.)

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
"""
    (BASE / "EDA_REPORT.md").write_text(report, encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()
