#!/usr/bin/env python3
"""Interactive EDA dashboard: Gapminder wealth, health & population, 1952-2025.

Runs both as a server-side Streamlit app and in the browser via stlite/Pyodide
(only streamlit + pandas + plotly are used).
"""
import json
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

BASE = Path(__file__).resolve().parent

T = {
    "en": {
        "title": "Wealth, Health & Population — an EDA",
        "subtitle": "Gapminder extended: 142 countries, 1952–2025 (5-year snapshots + 2025; 2012+ chain-linked from UN WPP2024 / World Bank / IMF, 2025 life & population are UN projections). "
                    "Explore distributions first, then relationships — and explain outliers instead of deleting them.",
        "filters": "Filters", "continent": "Continent", "year": "Snapshot year",
        "log": "Log scale for GDP per capita (recommended: skew 3.85 → 0.11)",
        "highlight": "Highlight country",
        "countries": "Countries", "med_life": "Median life expectancy",
        "med_gdp": "Median GDP per capita", "corr": "r (life exp. vs log GDP)",
        "tabs": ["Overview", "Distributions", "Relationships", "Trends",
                 "Outliers & quality", "Data"],
        "years_suffix": "years",
        "overview_note": "Each bubble is a country; size = population. Press play to watch "
                         "1952 → 2025. Notice the curve flattening: extra GDP buys less "
                         "extra life at high incomes (diminishing returns).",
        "dist_note": "GDP per capita and population are heavily right-skewed; life "
                     "expectancy is roughly symmetric. Toggle the log scale in the sidebar "
                     "and watch the GDP histogram become bell-shaped.",
        "rel_note": "Raw-scale Pearson r understates the association because of skew. "
                    "Against log10 GDP the relationship is strong — but association is "
                    "not causation (institutions, disease, education and conflict confound it).",
        "trend_note": "Median life expectancy by continent, with your highlighted country. "
                      "Africa's 1990s dip and Rwanda's collapse are real crises in the data, "
                      "not errors to smooth away.",
        "quality_note": "142 countries in every snapshot, no duplicate country–years. "
                        "1952–2007 is the original Gapminder panel; 2012–2025 is chain-linked "
                        "from UN WPP2024 (life/population; 2025 = UN projection) and World "
                        "Bank/IMF GDP growth — see the source column in the Data tab. A few "
                        "extension GDP cells are missing (no source). Flag: Central African "
                        "Republic 2022 life expectancy is an implausible spike in the UN "
                        "source itself (18.8 years, rebounding to 57.4 in 2023) — treat that "
                        "one point as a modelling artefact, not a measurement.",
        "download": "Download filtered CSV",
        "empty": "No data for this filter combination — widen the continent selection.",
        "life": "Life expectancy (years)", "gdp": "GDP per capita (PPP $)",
        "pop": "Population", "country": "Country",
    },
    "zh": {
        "title": "財富、健康與人口 — 探索性資料分析 (EDA)",
        "subtitle": "Gapminder 延伸版：142 個國家，1952–2025（每 5 年快照 + 2025；2012 年後以 UN WPP2024 / 世界銀行 / IMF 資料鏈接延伸，2025 平均餘命與人口為 UN 推估）。"
                    "先看分布，再看關係；離群值要解釋，不要直接刪除。",
        "filters": "篩選", "continent": "洲別", "year": "快照年份",
        "log": "GDP 人均使用對數尺度（建議：偏態 3.85 → 0.11）",
        "highlight": "標示國家",
        "countries": "國家數", "med_life": "平均餘命中位數",
        "med_gdp": "人均 GDP 中位數", "corr": "r（平均餘命 vs log GDP）",
        "tabs": ["總覽", "分布", "關係", "趨勢", "離群值與品質", "資料"],
        "years_suffix": "歲",
        "overview_note": "每個泡泡是一個國家，大小 = 人口。按播放可看 1952 → 2025。"
                         "注意曲線趨平：高收入時，額外 GDP 換到的壽命越來越少（邊際遞減）。",
        "dist_note": "人均 GDP 與人口嚴重右偏；平均餘命大致對稱。在側邊欄切換對數尺度，"
                     "可看到 GDP 直方圖變成鐘形。",
        "rel_note": "原始尺度的 Pearson r 會因偏態低估關聯；對 log10 GDP 則關聯很強。"
                    "但關聯不等於因果（制度、疾病、教育、衝突都是混雜因素）。",
        "trend_note": "各洲平均餘命中位數與你標示的國家。非洲 1990 年代的下滑與盧安達的"
                      "崩落是資料中的真實危機，不是該抹平的錯誤。",
        "quality_note": "每個快照皆 142 國、無重複的國家–年份。1952–2007 為原始 Gapminder "
                        "資料；2012–2025 以 UN WPP2024（平均餘命/人口，2025 為 UN 推估）與"
                        "世界銀行/IMF GDP 成長鏈接延伸，來源見「資料」分頁的 source 欄。"
                        "少數延伸年份 GDP 無來源而缺失。注意：中非共和國 2022 平均餘命是 UN "
                        "原始資料本身的異常尖峰（18.8 歲，2023 回升至 57.4），應視為模型"
                        "假象而非測量值。",
        "download": "下載篩選後 CSV",
        "empty": "此篩選組合無資料——請放寬洲別選擇。",
        "life": "平均餘命（歲）", "gdp": "人均 GDP（PPP 美元）",
        "pop": "人口", "country": "國家",
    },
}


@st.cache_data
def load():
    df = pd.read_csv(BASE / "data" / "gapminder.csv")
    df["log_gdp"] = df["gdpPercap"].apply(lambda v: __import__("math").log10(v))
    summary = {}
    p = BASE / "eda_summary.json"
    if p.exists():
        summary = json.loads(p.read_text(encoding="utf-8"))
    return df, summary


def show_df(df, **kwargs):
    """st.dataframe, with a plain-HTML fallback.

    This VM's server-side venv has pyarrow 27 + numpy 1.26, which makes
    st.dataframe raise ImportError; the browser (stlite) build is fine.
    """
    try:
        st.dataframe(df, **kwargs)
    except Exception:
        st.markdown(df.to_html(index=False), unsafe_allow_html=True)


def main():
    st.set_page_config(page_title="Gapminder EDA", page_icon="📊", layout="wide")
    df, summary = load()

    lang_label = st.sidebar.radio("Language / 語言", ["English", "繁體中文"], horizontal=True)
    t = T["zh" if lang_label == "繁體中文" else "en"]

    st.title(t["title"])
    st.caption(t["subtitle"])

    st.sidebar.header(t["filters"])
    continents = sorted(df.continent.unique())
    sel_cont = st.sidebar.multiselect(t["continent"], continents, default=continents)
    years = sorted(df.year.unique())
    year = st.sidebar.select_slider(t["year"], options=years, value=years[-1])
    log_scale = st.sidebar.checkbox(t["log"], value=True)
    countries = sorted(df.country.unique())
    highlight = st.sidebar.selectbox(
        t["highlight"], countries,
        index=countries.index("Taiwan") if "Taiwan" in countries else 0)

    f = df[df.continent.isin(sel_cont)]
    fy = f[f.year == year]
    if fy.empty:
        st.warning(t["empty"])
        return

    c1, c2, c3, c4 = st.columns(4)
    c1.metric(t["countries"], f"{fy.country.nunique()} ({year})")
    c2.metric(t["med_life"], f"{fy.lifeExp.median():.1f} {t['years_suffix']}")
    c3.metric(t["med_gdp"], f"${fy.gdpPercap.median():,.0f}")
    corr = fy["lifeExp"].corr(fy["log_gdp"]) if len(fy) > 2 else float("nan")
    c4.metric(t["corr"], f"{corr:.2f}")

    labels = {"lifeExp": t["life"], "gdpPercap": t["gdp"], "pop": t["pop"],
              "country": t["country"], "continent": t["continent"], "year": t["year"]}
    tabs = st.tabs(t["tabs"])

    with tabs[0]:  # Overview — animated bubble chart
        st.write(t["overview_note"])
        fig = px.scatter(
            f.sort_values("year"), x="gdpPercap", y="lifeExp", size="pop",
            color="continent", hover_name="country", animation_frame="year",
            animation_group="country", size_max=55, log_x=log_scale,
            range_y=[20, 90], labels=labels,
            range_x=[200, 120000] if not log_scale else None)
        # Highlight: faint trajectory across all years + ONE labelled star at
        # the selected snapshot year. (Labelling every year stamps the country
        # name across the whole chart — confusing, as Orlin spotted.)
        hl = f[f.country == highlight].sort_values("year")
        if len(hl) > 1:
            fig.add_scatter(x=hl.gdpPercap, y=hl.lifeExp, mode="lines",
                            line=dict(color="gold", width=1.5, dash="dot"),
                            name=f"{highlight} trajectory", showlegend=False,
                            hoverinfo="skip")
        hl_year = hl[hl.year == year]
        if len(hl_year):
            fig.add_scatter(x=hl_year.gdpPercap, y=hl_year.lifeExp,
                            mode="markers+text", text=[highlight],
                            textposition="top center",
                            marker=dict(size=16, symbol="star", color="gold",
                                        line=dict(color="black", width=1)),
                            name=highlight, showlegend=False)
        st.plotly_chart(fig, use_container_width=True)

    with tabs[1]:  # Distributions
        st.write(t["dist_note"])
        col_a, col_b = st.columns(2)
        with col_a:
            st.plotly_chart(px.histogram(fy, x="lifeExp", color="continent",
                                         nbins=30, labels=labels),
                            use_container_width=True)
            st.plotly_chart(px.box(fy, x="continent", y="lifeExp",
                                   color="continent", points="all", labels=labels),
                            use_container_width=True)
        with col_b:
            xcol = "log_gdp" if log_scale else "gdpPercap"
            st.plotly_chart(px.histogram(fy, x=xcol, color="continent", nbins=30,
                                         labels={**labels, "log_gdp": "log10 GDP per capita"}),
                            use_container_width=True)
            st.plotly_chart(px.box(fy, x="continent", y=xcol, color="continent",
                                   points="all",
                                   labels={**labels, "log_gdp": "log10 GDP per capita"}),
                            use_container_width=True)
        show_df(fy[["lifeExp", "gdpPercap", "pop"]].describe().T.round(2),
                     use_container_width=True)

    with tabs[2]:  # Relationships
        st.write(t["rel_note"])
        fig = px.scatter(fy, x="gdpPercap", y="lifeExp", size="pop", color="continent",
                         hover_name="country", log_x=log_scale, size_max=50,
                         labels=labels)
        hl_year = fy[fy.country == highlight]
        if len(hl_year):
            fig.add_scatter(x=hl_year.gdpPercap, y=hl_year.lifeExp,
                            mode="markers+text", text=[highlight],
                            textposition="top center",
                            marker=dict(size=16, symbol="star", color="gold",
                                        line=dict(color="black", width=1)),
                            name=highlight, showlegend=False)
        st.plotly_chart(fig, use_container_width=True)
        rel = summary.get("relationships", {})
        if rel:
            show_df(pd.DataFrame([
                {"measure": "Pearson r, lifeExp vs gdpPercap (raw, all years)",
                 "value": round(rel["pearson_lifeExp_gdpPercap"], 3)},
                {"measure": "Pearson r, lifeExp vs log10 gdpPercap (all years)",
                 "value": round(rel["pearson_lifeExp_log_gdp"], 3)},
                {"measure": "Spearman ρ, lifeExp vs gdpPercap (all years)",
                 "value": round(rel["spearman_lifeExp_gdpPercap"], 3)},
                {"measure": "Pearson r, lifeExp vs pop (raw, all years)",
                 "value": round(rel["pearson_lifeExp_pop"], 3)},
            ]), use_container_width=True, hide_index=True)
        st.plotly_chart(px.imshow(
            fy[["lifeExp", "gdpPercap", "log_gdp", "pop"]].corr(),
            text_auto=".2f", color_continuous_scale="RdBu_r", zmin=-1, zmax=1),
            use_container_width=True)

    with tabs[3]:  # Trends
        st.write(t["trend_note"])
        med = (f.groupby(["year", "continent"], as_index=False)
                 .agg(lifeExp=("lifeExp", "median"), gdpPercap=("gdpPercap", "median")))
        fig = px.line(med, x="year", y="lifeExp", color="continent", markers=True,
                      labels=labels)
        hl = df[df.country == highlight]
        fig.add_scatter(x=hl.year, y=hl.lifeExp, mode="lines+markers",
                        name=highlight, line=dict(color="black", width=3, dash="dash"))
        st.plotly_chart(fig, use_container_width=True)
        fig2 = px.line(med, x="year", y="gdpPercap", color="continent", markers=True,
                       log_y=log_scale, labels=labels)
        fig2.add_scatter(x=hl.year, y=hl.gdpPercap, mode="lines+markers",
                         name=highlight, line=dict(color="black", width=3, dash="dash"))
        st.plotly_chart(fig2, use_container_width=True)
        if len(hl):
            first, last = hl.iloc[0], hl.iloc[-1]
            st.info(f"{highlight}: {int(first.year)} → {int(last.year)} · "
                    f"{t['life']} {first.lifeExp:.1f} → {last.lifeExp:.1f} · "
                    f"{t['gdp']} ${first.gdpPercap:,.0f} → ${last.gdpPercap:,.0f} "
                    f"({last.gdpPercap / first.gdpPercap:.1f}×)")

    with tabs[4]:  # Outliers & quality
        st.write(t["quality_note"])
        if summary:
            st.subheader("Sharpest snapshot-to-snapshot life-expectancy drops")
            show_df(pd.DataFrame(summary["worst_snapshot_life_drops"]).round(2),
                         use_container_width=True, hide_index=True)
            st.subheader("Highest GDP-per-capita rows")
            show_df(pd.DataFrame(summary["top_gdp_percap_rows"]).round(1),
                         use_container_width=True, hide_index=True)
            q = summary["quality"]
            st.json({"rows": q["rows"], "countries": q["countries"],
                     "missing_total": sum(q["missing_by_column"].values()),
                     "duplicate_country_year": q["duplicate_country_year"],
                     "iso_alpha_unique": q["iso_alpha_unique"],
                     "iso_shared": q["iso_shared"]})

    with tabs[5]:  # Data
        show = fy.sort_values("lifeExp", ascending=False)
        show_df(show, use_container_width=True, hide_index=True)
        st.download_button(t["download"], show.to_csv(index=False).encode("utf-8"),
                           file_name=f"gapminder_{year}_filtered.csv", mime="text/csv")

    st.caption("Source: Gapminder (1952–2007) extended with UN WPP2024 + World Bank/IMF (2012–2025) · EDA method: distributions → "
               "transform → relationships → groups/time → outliers → limitations · "
               "See EDA_REPORT.md in the project for the full write-up.")


if __name__ == "__main__":
    main()
