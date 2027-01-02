"""Explore district-level census measures without mixing their denominators."""
import plotly.express as px
import streamlit as st


def render_context(districts):
    st.subheader("Education, population and household absence")
    st.caption("2021 census · Each dot represents one district. Comparisons here cover all seven provinces.")
    columns = st.columns(3)
    columns[0].metric("Population", f"{districts.population.sum():,}")
    columns[1].metric("Literacy, ages 5+", f"{100 * districts.literate_5plus.sum() / districts.population_5plus.sum():.2f}%")
    columns[2].metric("Population aged 15–64", f"{100 * districts.population_15_64.sum() / districts.population.sum():.2f}%")
    axes = {"Literacy, ages 5+": "literacy_pct", "Population aged 15–64": "age_15_64_pct",
            "Female literacy, ages 5+": "female_literacy_pct", "Male literacy, ages 5+": "male_literacy_pct"}
    label = st.radio("Compare household absence with", list(axes), horizontal=True)
    x = axes[label]
    chart = px.scatter(districts, x=x, y="household_rate_pct", color="province", hover_name="district",
                       hover_data={x: ":.2f", "household_rate_pct": ":.2f", "population": ":,"},
                       labels={x: label, "household_rate_pct": "Households with someone abroad",
                               "province": "Province", "population": "Population"})
    chart.update_traces(marker_size=11, marker_opacity=0.8)
    chart.update_xaxes(ticksuffix="%")
    chart.update_yaxes(ticksuffix="%", rangemode="tozero")
    chart.update_layout(height=490, margin=dict(t=18, l=10, r=10, b=5))
    st.plotly_chart(chart, use_container_width=True)
    st.caption("District comparisons cannot tell us whether individuals with a particular education level went abroad or why they left.")

    name = st.selectbox("Inspect one district", sorted(districts.district), format_func=str.title)
    row = districts.loc[districts.district == name].iloc[0]
    st.markdown(f"#### {name.title()} · {row.province}")
    left, right = st.columns(2)
    left.markdown(f"""**Literacy and attainment**

{row.literate_5plus:,} of {row.population_5plus:,} people aged 5+ could read and write (**{row.literacy_pct:.2f}%**).

Female literacy was {row.female_literacy_pct:.2f}% and male literacy was {row.male_literacy_pct:.2f}%.

The attainment table records {row.graduate_count:,} graduates and {row.postgraduate_count:,} postgraduates among {row.attainment_total:,} records.""")
    right.markdown(f"""**Population and households**

{row.population:,} people · {row.male_population:,} male and {row.female_population:,} female.

| Age | People |
|---|---:|
| 0–14 | {row.population_0_14:,} |
| 15–64 | {row.population_15_64:,} |
| 65+ | {row.population_65plus:,} |

{row.households_with_absentee_abroad:,} of {row.total_households:,} households reported someone abroad (**{row.household_rate_pct:.2f}%**).""")
    st.caption("Literacy includes all people aged 5+ in its denominator. Attainment uses the separate total reported in individual Table 18. Household absence uses household Table 17.")
    st.download_button("Download all 77 district profiles", districts.to_csv(index=False),
                       "nepal_district_profiles_2021.csv", "text/csv")
