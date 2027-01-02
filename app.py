"""Nepal Migration Explorer: portfolio dashboard starter."""
from pathlib import Path
from collections import Counter
import re

from dashboard_gold import load_gold
from census_panel import render_context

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
st.set_page_config(page_title="Nepal Migration Explorer", page_icon="🇳🇵", layout="wide")
apply_portfolio_theme()
render_hero()
render_sidebar()

try:
    districts, provinces, manifest, release_id, local = load_gold()
except (OSError, ValueError, RuntimeError):
    districts = None
    st.error("Census data could not be verified. Restore the Gold snapshot or rerun the Gold build.")
else:
    households = int(provinces.total_households.sum())
    reporting = int(provinces.households_with_absentee_abroad.sum())
    national_rate = 100 * reporting / households
    col1, col2, col3 = st.columns(3)
    col1.metric("People absent abroad (2021 census)", f"{provinces.people_abroad.sum():,}")
    col2.metric("Households with someone abroad (2021)", f"{reporting:,}")
    col3.metric("Share of households with someone abroad", f"{national_rate:.2f}%",
                help=f"{reporting:,} of {households:,} households in the 2021 census")
    st.caption("Nepal National Statistics Office · 2021 census · Household absence is measured at the census reference date.")

tab1, tab2, context_tab, tab3 = st.tabs(["📈 Remittance trends", "🗺️ District explorer", "Education & demographics", "📚 Sources & methods"])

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


with tab2:
    st.subheader("🗺️ Nepal District Migration Explorer")
    if districts is None:
        st.warning("District comparisons are unavailable until the Gold release passes verification.")
    else:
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

        selected_rate = national_rate if selected_province == "All" else float(
            provinces.loc[provinces.province == selected_province, "household_rate_pct"].iloc[0]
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

        st.caption(
            f"{top_district['district'].title()} leads the selection at "
            f"{top_district['household_rate_pct']:.2f}% "
            f"({top_district['gap_vs_nepal_pp']:+.2f} percentage points vs Nepal)."
        )
        st.divider()

        # =====================================
        # 5. TOP 15 DISTRICT RANKINGS
        # =====================================

        st.subheader(
            f"Top {min(15, len(filtered))} districts by household absence rate"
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
            title="Share of households with at least one member abroad"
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
            "Household absence across all provinces"
        )

        provinces = provinces.sort_values("household_rate_pct")

        fig2 = px.bar(
            provinces,
            x="household_rate_pct",
            y="province",
            orientation="h",
            color="household_rate_pct",
            color_continuous_scale="YlOrRd",
            labels={
                "household_rate_pct":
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

        all_map_df = districts.rename(columns={"map_key": "join_key"})
        map_df = filtered.rename(columns={"map_key": "join_key"})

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
                    "province_rank": True,
                    "gap_vs_nepal_pp": ":.2f",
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
                    "province_rank": "Rank in province",
                    "gap_vs_nepal_pp": "Gap vs Nepal (pp)",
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

        st.subheader("District comparisons")
        st.caption("Rank 1 is the highest rate in each province. The gap is measured in percentage points from Nepal’s household rate.")
        ordered = filtered.sort_values("household_rate_pct", ascending=False)
        table = ordered[["district", "province", "household_rate_pct", "province_rank", "gap_vs_nepal_pp"]].copy()
        table.columns = ["District", "Province", "Household rate (%)", "Province rank", "Gap vs Nepal (pp)"]
        st.dataframe(table, hide_index=True, use_container_width=True, column_config={
            "Household rate (%)": st.column_config.NumberColumn(format="%.2f"),
            "Gap vs Nepal (pp)": st.column_config.NumberColumn(format="%.2f"),
        })
        original_columns = ["district", "province", "total_households", "households_with_absentee_abroad",
                            "people_abroad", "male_abroad", "female_abroad", "household_rate_pct"]
        st.download_button("Download District Migration CSV", ordered[original_columns].to_csv(index=False),
                           "nepal_district_migration_2021.csv", "text/csv")
        st.download_button("Download selected districts with ranks and gaps", ordered.to_csv(index=False),
                           "district_analysis_2021.csv", "text/csv")
        st.download_button("Download all provinces", provinces.to_csv(index=False),
                           "province_absence_2021.csv", "text/csv")

        st.caption(
            "Source: Nepal National Statistics Office, "
            "National Population and Housing Census 2021. "
            "The indicator measures the percentage of "
            "households with at least one absentee abroad, "
            "not an annual migration rate."
        )


with context_tab:
    if districts is None:
        st.warning("District profiles require a verified census release.")
    else:
        render_context(districts)

with tab3:
    if districts is not None:
        st.subheader("Census data version")
        origin = "Local Gold build" if local else "Bundled Gold snapshot"
        st.caption(f"{origin} · 77 districts · 7 provinces · Release {release_id[:12]}")
        st.markdown("Province and national rates use total reporting households divided by all households in the area. District ranks use unrounded rates and preserve ties.")
        with st.expander("Individual census tables and definitions"):
            st.write("01 covers population by sex, 04 covers age bands, 17 covers literacy and 18 covers educational attainment. The two tables numbered 17 belong to different census series.")
            for key, source in manifest["individual_sources"].items():
                st.markdown(f"[{key} · {source['filename']}]({source['url']})")
        with st.expander("View census source and file fingerprints"):
            st.json(manifest)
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
