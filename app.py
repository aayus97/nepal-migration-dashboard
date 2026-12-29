"""Nepal Migration Explorer: portfolio dashboard starter."""
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from nepal_geo_data import get_geojson
from portfolio_theme import (
    apply_portfolio_theme,
    render_hero,
    render_sidebar,
    render_footer,
)

ROOT = Path(__file__).resolve().parent
REMITTANCES_CSV = ROOT / "data" / "processed" / "nepal_remittances_pct_gdp.csv"
DISTRICTS_CSV = ROOT / "data" / "processed" / "district_migration_2021.csv"

st.set_page_config(page_title="Nepal Migration Explorer", page_icon="🇳🇵", layout="wide")
apply_portfolio_theme()
render_hero()
render_sidebar()

col1, col2, col3 = st.columns(3)
col1.metric("People absent abroad (2021 census)", "2,190,592")
col2.metric("Households with someone abroad (2021)", "1,555,961")
col3.metric(
    "Share of households with someone abroad",
    f"{1_555_961 / 6_660_841 * 100:.2f}%",
    help="National total: 1,555,961 / 6,660,841 households (2021 census)",
)
st.caption("Census source: National Statistics Office, Nepal (NPHC 2021). These are counts in the census reference period, not annual migration flows.")

tab1, tab2, tab3 = st.tabs(["📈 Remittance trends", "🗺️ District explorer", "📚 Sources & methods"])

with tab1:
    st.subheader("Personal remittances received (% of GDP)")
    if not REMITTANCES_CSV.exists():
        st.info("No data file yet. In your terminal, run: `python scripts/fetch_remittances.py`, then refresh this page.")
    else:
        df = pd.read_csv(REMITTANCES_CSV)
        required = {"year", "remittances_pct_gdp"}
        if not required.issubset(df.columns):
            st.error(f"Missing required CSV columns: {sorted(required - set(df.columns))}")
        else:
            df = df.dropna(subset=["year", "remittances_pct_gdp"]).copy()
            df["year"] = pd.to_numeric(df["year"], errors="coerce")
            df["remittances_pct_gdp"] = pd.to_numeric(df["remittances_pct_gdp"], errors="coerce")
            df = df.dropna().sort_values("year")
            if df.empty:
                st.warning("The CSV contains no usable data.")
            else:
                min_year, max_year = int(df.year.min()), int(df.year.max())
                start, end = st.slider("Year range", min_year, max_year, (min_year, max_year))
                shown = df[df.year.between(start, end)]


                # Summary statistics for the selected years
                latest = shown.iloc[-1]
                peak = shown.loc[shown["remittances_pct_gdp"].idxmax()]

                previous = shown.iloc[-2] if len(shown) > 1 else None

                if (
                    previous is not None
                    and latest["year"] - previous["year"] == 1
                ):
                    annual_change = (
                        latest["remittances_pct_gdp"]
                        - previous["remittances_pct_gdp"]
                    )
                    change_text = f"{annual_change:+.2f} pp"
                else:
                    change_text = "N/A"

                # Display interactive KPI cards
                kpi1, kpi2, kpi3 = st.columns(3)

                kpi1.metric(
                    "Latest remittance ratio",
                    f"{latest['remittances_pct_gdp']:.2f}%",
                    help=f"Year: {int(latest['year'])}"
                )

                kpi2.metric(
                    "Annual change",
                    change_text
                )

                kpi3.metric(
                    "Highest ratio in selected period",
                    f"{peak['remittances_pct_gdp']:.2f}%",
                    help=f"Year: {int(peak['year'])}"
                )

                fig = px.line(shown, x="year", y="remittances_pct_gdp", markers=True,
                              labels={"year": "Year", "remittances_pct_gdp": "Remittances (% of GDP)"})
                fig.update_layout(margin=dict(l=12, r=12, t=18, b=12))
                st.plotly_chart(fig, use_container_width=True)
                st.caption(f"Last available observation in the data: {max_year}. Source: World Bank indicator BX.TRF.PWKR.DT.GD.ZS.")
                st.dataframe(shown.sort_values("year", ascending=False), hide_index=True, use_container_width=True)

                # Calculate annual changes in percentage points
                changes = shown.copy()
                changes["change_pp"] = changes["remittances_pct_gdp"].diff()

                # Avoid comparing years that are not consecutive
                changes.loc[
                    changes["year"].diff() != 1,
                    "change_pp"
                ] = float("nan")

                changes = changes.dropna(subset=["change_pp"])

                st.subheader("Year-over-year changes")

                if changes.empty:
                    st.info("Select at least two consecutive years.")
                else:
                    fig_change = px.bar(
                        changes,
                        x="year",
                        y="change_pp",
                        color="change_pp",
                        color_continuous_scale="RdYlGn",
                        labels={
                            "year": "Year",
                            "change_pp": "Change (percentage points)"
                        },
                        title="Annual change in remittances as % of GDP"
                    )

                    fig_change.update_layout(
                        coloraxis_showscale=False
                    )

                    st.plotly_chart(
                        fig_change,
                        use_container_width=True
                    )


# with tab2:
#     st.subheader("Households with someone abroad, by district")
#     st.write("This module is your Week 2 goal. Prepare a district-level census CSV and the explorer will become active.")
#     if not DISTRICTS_CSV.exists():
#         st.info("Create `data/processed/district_migration_2021.csv` with columns: `district`, `province`, `total_households`, `households_with_absentee_abroad`.")
#     else:
#         df = pd.read_csv(DISTRICTS_CSV)
#         required = {"district", "province", "total_households", "households_with_absentee_abroad"}
#         if not required.issubset(df.columns):
#             st.error(f"Missing required CSV columns: {sorted(required - set(df.columns))}")
#         else:
#             df = df.copy()
#             for c in ("total_households", "households_with_absentee_abroad"):
#                 df[c] = pd.to_numeric(df[c], errors="coerce")
#             df = df[df.total_households > 0].copy()
#             df["household_rate_pct"] = 100 * df.households_with_absentee_abroad / df.total_households
#             province = st.selectbox("Choose a province", ["All"] + sorted(df.province.dropna().unique().tolist()))
#             if province != "All":
#                 df = df[df.province == province]
#             top = df.nlargest(15, "household_rate_pct").sort_values("household_rate_pct")
#             if top.empty:
#                 st.warning("No valid district records for this selection.")
#             else:
#                 fig = px.bar(top, x="household_rate_pct", y="district", orientation="h",
#                              labels={"household_rate_pct": "Households with someone abroad (%)", "district": "District"})
#                 fig.update_layout(margin=dict(l=12, r=12, t=18, b=12))
#                 st.plotly_chart(fig, use_container_width=True)
#                 st.caption("2021 census household proportion; not the annual migration rate.")




with tab2:
    st.subheader("🗺️ Nepal District Migration Explorer")

    if not DISTRICTS_CSV.exists():
        st.warning(
            "District migration dataset not found. "
            "Run: python scripts/prepare_district_migration.py"
        )

    else:
        import re
        from collections import Counter

        # =====================================
        # 1. LOAD AND VALIDATE DATA
        # =====================================

        districts = pd.read_csv(DISTRICTS_CSV)

        required = {
            "district",
            "province",
            "total_households",
            "households_with_absentee_abroad",
        }

        missing = required - set(districts.columns)

        if missing:
            st.error(f"Missing columns: {sorted(missing)}")

        else:
            for col in (
                "total_households",
                "households_with_absentee_abroad",
            ):
                districts[col] = pd.to_numeric(
                    districts[col],
                    errors="coerce"
                )

            districts = districts.dropna(
                subset=[
                    "district",
                    "province",
                    "total_households",
                    "households_with_absentee_abroad",
                ]
            ).copy()

            districts = districts[
                (districts["total_households"] > 0)
                & (districts["households_with_absentee_abroad"] >= 0)
                & (
                    districts["households_with_absentee_abroad"]
                    <= districts["total_households"]
                )
            ].copy()

            if districts.empty:
                st.error("No valid district records found.")

            else:
                # =====================================
                # 2. CALCULATE MIGRATION INDICATORS
                # =====================================

                districts["household_rate_pct"] = (
                    districts["households_with_absentee_abroad"]
                    / districts["total_households"]
                    * 100
                )

                national_rate = (
                    districts[
                        "households_with_absentee_abroad"
                    ].sum()
                    / districts["total_households"].sum()
                    * 100
                )

                # Aggregate counts first, then calculate
                # the weighted province-level proportions.
                provinces = districts.groupby(
                    "province",
                    as_index=False
                ).agg(
                    total_households=(
                        "total_households", "sum"
                    ),
                    abroad_households=(
                        "households_with_absentee_abroad",
                        "sum"
                    )
                )

                provinces["rate"] = (
                    provinces["abroad_households"]
                    / provinces["total_households"]
                    * 100
                )

                # =====================================
                # 3. PROVINCE FILTER
                # =====================================

                selected_province = st.selectbox(
                    "Select a province",
                    ["All"] + sorted(
                        districts["province"].unique().tolist()
                    )
                )

                if selected_province == "All":
                    filtered = districts.copy()
                else:
                    filtered = districts[
                        districts["province"]
                        == selected_province
                    ].copy()

                selected_rate = (
                    filtered[
                        "households_with_absentee_abroad"
                    ].sum()
                    / filtered["total_households"].sum()
                    * 100
                )

                top_district = filtered.loc[
                    filtered["household_rate_pct"].idxmax()
                ]

                # =====================================
                # 4. DASHBOARD KPI CARDS
                # =====================================

                col1, col2, col3 = st.columns(3)

                col1.metric(
                    "National household rate",
                    f"{national_rate:.2f}%"
                )

                col2.metric(
                    "Selected area rate",
                    f"{selected_rate:.2f}%"
                )

                col3.metric(
                    "Highest district rate",
                    f"{top_district['household_rate_pct']:.2f}%",
                    help=top_district["district"]
                )

                st.divider()

                # =====================================
                # 5. TOP 15 DISTRICT RANKINGS
                # =====================================

                st.subheader(
                    "Top 15 Districts by Households with Members Abroad"
                )

                top15 = filtered.nlargest(
                    15,
                    "household_rate_pct"
                ).sort_values("household_rate_pct")

                fig = px.bar(
                    top15,
                    x="household_rate_pct",
                    y="district",
                    orientation="h",
                    color="province",
                    labels={
                        "household_rate_pct":
                            "Households with someone abroad (%)",
                        "district": "District",
                        "province": "Province"
                    },
                    hover_data=[
                        "total_households",
                        "households_with_absentee_abroad"
                    ],
                    title="District-level household migration proportions"
                )

                fig.add_vline(
                    x=national_rate,
                    line_dash="dash",
                    line_color="gray",
                    annotation_text="Nepal average"
                )

                fig.update_layout(
                    height=550,
                    margin=dict(l=12, r=12, t=45, b=12)
                )

                st.plotly_chart(
                    fig,
                    use_container_width=True
                )

                st.divider()

                # =====================================
                # 6. PROVINCE COMPARISON
                # =====================================

                st.subheader(
                    "Household Migration Comparison Across Provinces"
                )

                provinces = provinces.sort_values("rate")

                fig2 = px.bar(
                    provinces,
                    x="rate",
                    y="province",
                    orientation="h",
                    color="rate",
                    color_continuous_scale="YlOrRd",
                    labels={
                        "rate":
                            "Households with someone abroad (%)",
                        "province": "Province"
                    },
                    title="2021 Census: Province-level comparison"
                )

                fig2.update_layout(
                    height=450,
                    coloraxis_showscale=False
                )

                st.plotly_chart(
                    fig2,
                    use_container_width=True
                )

                st.divider()

                # =====================================
                # 7. INTERACTIVE NEPAL DISTRICT MAP
                # =====================================

                st.subheader(
                    "Interactive Nepal District Migration Map"
                )

                st.caption(
                    "District colors represent the percentage "
                    "of households with at least one member abroad."
                )

                geojson = get_geojson()

                # Normalize district names to make
                # census and GeoJSON names comparable.
                def normalize_district(name, province=None):
                    key = re.sub(
                        r"[^A-Z0-9]+",
                        " ",
                        str(name).upper()
                    ).strip()

                    key = " ".join(key.split())

                    aliases = {
                        "CHITAWAN": "CHITWAN",
                        "KAPILBASTU": "KAPILVASTU",
                        "KAVREPALANCHOWK": "KAVREPALANCHOK",
                        "KABHREPALANCHOK": "KAVREPALANCHOK",
                        "KABHREPALANCHOWK": "KAVREPALANCHOK",
                        "KAVRE": "KAVREPALANCHOK",
                        "TERHATHUM": "TEHRATHUM",

                        "NAWALPARASI BARDAGHAT SUSTA EAST":
                            "NAWALPARASI EAST",
                        "NAWALPARASI BARDAGHAT SUSTA WEST":
                            "NAWALPARASI WEST",
                        "NAWALPUR": "NAWALPARASI EAST",
                        "PARASI": "NAWALPARASI WEST",

                        "EAST RUKUM": "RUKUM EAST",
                        "WEST RUKUM": "RUKUM WEST",
                        "EASTERN RUKUM": "RUKUM EAST",
                        "WESTERN RUKUM": "RUKUM WEST"
                    }

                    p = str(province).strip().upper()

                    # Handle abbreviated Rukum names
                    if key == "RUKUM":
                        if p in (
                            "5", "LUMBINI", "LUMBINI PROVINCE"
                        ):
                            return "RUKUM EAST"

                        if p in (
                            "6", "KARNALI", "KARNALI PROVINCE"
                        ):
                            return "RUKUM WEST"

                    # Handle abbreviated Nawalparasi names
                    if key == "NAWALPARASI":
                        if p in (
                            "4", "GANDAKI", "GANDAKI PROVINCE"
                        ):
                            return "NAWALPARASI EAST"

                        if p in (
                            "5", "LUMBINI", "LUMBINI PROVINCE"
                        ):
                            return "NAWALPARASI WEST"

                    return aliases.get(key, key)

                # =====================================
                # 8. PREPARE GEOJSON JOIN KEYS
                # =====================================

                for feature in geojson["features"]:
                    props = feature["properties"]

                    province = (
                        props.get("province_code")
                        or props.get("PROVINCE")
                        or props.get("province_name_en")
                        or props.get("PROVINCE_NAME")
                        or props.get("province")
                    )

                    props["join_key"] = normalize_district(
                        props.get("DISTRICT", ""),
                        province
                    )

                geo_keys = [
                    f["properties"]["join_key"]
                    for f in geojson["features"]
                ]

                # Prepare census matching keys
                all_map_df = districts.copy()

                all_map_df["join_key"] = all_map_df.apply(
                    lambda row: normalize_district(
                        row["district"],
                        row["province"]
                    ),
                    axis=1
                )

                # Apply the selected province filter
                map_df = all_map_df.loc[
                    all_map_df.index.isin(filtered.index)
                ].copy()

                # =====================================
                # 9. VALIDATE ALL DISTRICT MATCHES
                # =====================================

                census_keys = all_map_df[
                    "join_key"
                ].tolist()

                unmatched = sorted(
                    set(census_keys) - set(geo_keys)
                )

                extra_geo = sorted(
                    set(geo_keys) - set(census_keys)
                )

                duplicate_geo = [
                    name
                    for name, count in Counter(
                        geo_keys
                    ).items()
                    if count > 1
                ]

                duplicate_census = [
                    name
                    for name, count in Counter(
                        census_keys
                    ).items()
                    if count > 1
                ]

                st.write(
                    "Total census districts:",
                    len(all_map_df)
                )

                st.write(
                    "Total GeoJSON features:",
                    len(geojson["features"])
                )

                st.write(
                    "Unique map district keys:",
                    len(set(geo_keys))
                )

                map_valid = (
                    len(all_map_df) == 77
                    and len(geojson["features"]) == 77
                    and not unmatched
                    and not extra_geo
                    and not duplicate_geo
                    and not duplicate_census
                    and "" not in geo_keys
                )

                if not map_valid:
                    st.error(
                        "District map matching needs correction."
                    )

                    if unmatched:
                        st.warning(
                            "Unmatched census districts: "
                            + ", ".join(unmatched)
                        )

                    if duplicate_geo:
                        st.warning(
                            "Duplicate GeoJSON keys: "
                            + ", ".join(duplicate_geo)
                        )

                    if duplicate_census:
                        st.warning(
                            "Duplicate census keys: "
                            + ", ".join(duplicate_census)
                        )

                    with st.expander(
                        "View GeoJSON district names"
                    ):
                        for feature in geojson["features"]:
                            props = feature["properties"]
                            st.write(
                                props.get("DISTRICT"),
                                "→",
                                props.get("join_key")
                            )

                        if extra_geo:
                            st.write(
                                "Unmatched GeoJSON keys:",
                                extra_geo
                            )

                else:
                    st.success(
                        "Successfully matched all 77 districts!"
                    )

                    st.caption(
                        f"Showing {len(map_df)} districts "
                        f"for {selected_province}."
                    )

                    # =====================================
                    # 10. DRAW INTERACTIVE CHOROPLETH MAP
                    # =====================================

                    fig_map = px.choropleth_map(
                        map_df,
                        geojson=geojson,
                        locations="join_key",
                        featureidkey="properties.join_key",
                        color="household_rate_pct",
                        hover_name="district",
                        hover_data={
                            "province": True,
                            "join_key": False,
                            "total_households": True,
                            "households_with_absentee_abroad": True,
                            "household_rate_pct": ":.2f"
                        },
                        color_continuous_scale="YlOrRd",
                        range_color=(
                            0,
                            max(
                                45,
                                districts[
                                    "household_rate_pct"
                                ].max()
                            )
                        ),
                        center={
                            "lat": 28.4,
                            "lon": 84.1
                        },
                        zoom=5.5,
                        map_style="carto-positron",
                        opacity=0.85,
                        labels={
                            "household_rate_pct":
                                "Households with member abroad (%)",
                            "total_households":
                                "Total households",
                            "households_with_absentee_abroad":
                                "Households with member abroad"
                        },
                        title="Nepal Migration by District (2021)"
                    )

                    fig_map.update_layout(
                        height=650,
                        margin=dict(
                            l=0,
                            r=0,
                            t=45,
                            b=0
                        )
                    )

                    st.plotly_chart(
                        fig_map,
                        use_container_width=True
                    )

                st.divider()

                # =====================================
                # 11. DOWNLOAD DATASET
                # =====================================

                st.subheader("Download District Data")

                st.download_button(
                    label="Download District Migration CSV",
                    data=filtered.to_csv(index=False),
                    file_name="nepal_district_migration_2021.csv",
                    mime="text/csv"
                )

                st.caption(
                    "Source: Nepal National Statistics Office, "
                    "National Population and Housing Census 2021. "
                    "The indicator measures the percentage of "
                    "households with at least one absentee abroad, "
                    "not an annual migration rate."
                )


with tab3:
    st.markdown("""
    **Official sources**
    - [Nepal National Statistics Office census tables](https://censusresults.nsonepal.gov.np/downloads/census-dataset)
    - [World Bank indicator: Personal remittances received (% of GDP)](https://data.worldbank.org/indicator/BX.TRF.PWKR.DT.GD.ZS?locations=NP)

    **Methodological cautions**
    - Census people absent abroad = stock measured at the 2021 reference period.
    - Households with members abroad = household indicator (not number of migrants).
    - Remittances = money received, not a migrant count.
    - Migration cannot be inferred to *cause* remittance trends or other economic changes from these descriptive comparisons alone.
    """)

render_footer()
