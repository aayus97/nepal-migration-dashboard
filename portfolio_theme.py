"""Presentation-only theme for Beyond Borders — Nepal Migration Explorer.

This module deliberately contains no census processing, filtering, API requests,
GeoJSON matching, or chart-building code. It can be removed without affecting
any of the underlying project analysis.
"""

from copy import deepcopy

import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st

GITHUB_URL = "https://github.com/aayus97/nepal-migration-dashboard"
CENSUS_URL = "https://censusresults.nsonepal.gov.np/downloads/census-dataset"
WORLD_BANK_URL = (
    "https://data.worldbank.org/indicator/"
    "BX.TRF.PWKR.DT.GD.ZS?locations=NP"
)

# Keep these tokens in one place so the UI and Plotly use a consistent palette.
NAVY = "#123A49"
TEAL = "#16877E"
GOLD = "#D59A45"
SLATE = "#506877"


STYLES = r"""
<style>
:root {
  --bb-navy: #123A49;
  --bb-teal: #16877E;
  --bb-gold: #D59A45;
  --bb-ink: #193544;
  --bb-muted: #526B78;
  --bb-line: #DCE8E5;
  --bb-card: #FFFFFF;
  --bb-mist: #F5F8F6;
}
.stApp {
  background: #F5F8F6;
}
[data-testid="stHeader"] {
  background: rgba(245, 248, 246, .85);
}
.block-container {
  max-width: 1260px;
  padding-top: 1.3rem !important;
  padding-bottom: 4rem !important;
}
h1, h2, h3 {
  color: #123A49 !important;
  letter-spacing: -0.025em;
}
h2 { padding-top: .65rem; }
/* High-level introduction */
.bb-hero {
  background: linear-gradient(117deg, #113746 0%, #175768 58%, #16877E 100%);
  border-radius: 22px;
  padding: clamp(1.5rem, 3vw, 2.8rem);
  margin: .15rem 0 1.4rem;
  color: #F7FBFA;
  box-shadow: 0 18px 36px rgba(13, 52, 62, .12);
  position: relative;
  overflow: hidden;
}
.bb-hero:after {
  content: "";
  position: absolute;
  width: 290px;
  height: 290px;
  right: -130px;
  top: -180px;
  border: 1px solid rgba(255,255,255,.18);
  border-radius: 50%;
  box-shadow: 0 0 0 56px rgba(255,255,255,.025), 0 0 0 112px rgba(255,255,255,.018);
  pointer-events: none;
}
.bb-eyebrow {
  color: #B8E4D9;
  font-weight: 750;
  font-size: .74rem;
  letter-spacing: .14em;
  text-transform: uppercase;
  margin-bottom: .65rem;
}
.bb-hero-grid {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 210px;
  gap: 1.5rem;
  align-items: end;
}
.bb-hero h1 {
  font-size: clamp(2rem, 4.5vw, 3.65rem);
  line-height: 1.08;
  letter-spacing: -.047em;
  font-weight: 850;
  color: #FFFFFF !important;
  padding: 0;
  margin: 0 0 1rem;
}
.bb-hero h1 span {
  display: block;
  color: #B5EADB;
}
.bb-description {
  max-width: 740px;
  color: #E2F2EF;
  line-height: 1.65;
  font-size: 1rem;
  margin: 0;
}
.bb-hero-panel {
  background: rgba(255,255,255,.10);
  border: 1px solid rgba(255,255,255,.20);
  border-radius: 15px;
  padding: 1rem 1.1rem;
  backdrop-filter: blur(6px);
}
.bb-hero-panel strong {
  display: block;
  color: #FFFFFF;
  font-size: 2.45rem;
  letter-spacing: -.04em;
  line-height: 1.1;
}
.bb-hero-panel small {
  display: block;
  color: #CBEAE5;
  line-height: 1.5;
  margin-top: .4rem;
}
.bb-hero-tags {
  display: flex;
  gap: .5rem;
  flex-wrap: wrap;
  margin-top: 1.6rem;
}
.bb-hero-tags span {
  border: 1px solid rgba(255,255,255,.26);
  border-radius: 99px;
  padding: .36rem .7rem;
  font-size: .74rem;
  color: #F0F8F7;
  background: rgba(255,255,255,.065);
}
/* Metric cards: visual-only styling of Streamlit's actual st.metric widgets */
[data-testid="stMetric"] {
  background: var(--bb-card);
  border: 1px solid var(--bb-line);
  border-radius: 16px;
  padding: 1.1rem 1.2rem;
  box-shadow: 0 5px 18px rgba(14, 56, 59, .035);
  min-height: 120px;
}
[data-testid="stMetricLabel"] { color: var(--bb-muted); }
[data-testid="stMetricLabel"] p { font-weight: 650; font-size: .87rem; }
[data-testid="stMetricValue"] { color: var(--bb-navy); }
[data-testid="stMetricValue"] > div { font-weight: 760; letter-spacing: -.04em; }
/* Tabs + containers */
button[role="tab"] {
  font-weight: 650;
  border-radius: 8px 8px 0 0;
  padding-left: 1rem;
  padding-right: 1rem;
}
button[role="tab"][aria-selected="true"] { color: var(--bb-teal) !important; }
[data-testid="stPlotlyChart"] {
  background: #FFFFFF;
  border: 1px solid var(--bb-line);
  border-radius: 16px;
  padding: .5rem;
  margin: .35rem 0 .5rem;
}
[data-testid="stDataFrame"] {
  border: 1px solid var(--bb-line);
  border-radius: 12px;
  overflow: hidden;
}
[data-testid="stSidebar"] {
  background: #EEF4F2;
  border-right: 1px solid var(--bb-line);
}
[data-testid="stSidebar"] h3 { padding-top: .4rem; }
[data-testid="stAlert"] { border-radius: 12px; }
[data-testid="stDownloadButton"] button,
[data-testid="stLinkButton"] a {
  border-radius: 11px;
  font-weight: 700;
}
.bb-footer {
  margin-top: 3.4rem;
  padding: 1.25rem 0 0;
  border-top: 1px solid var(--bb-line);
  color: var(--bb-muted);
  display: flex;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: .6rem;
  font-size: .84rem;
}
.bb-footer a { color: var(--bb-teal); text-decoration: none; font-weight: 650; }
@media(max-width: 700px) {
  .block-container { padding-top: .75rem !important; }
  .bb-hero-grid { grid-template-columns: 1fr; }
  .bb-hero-panel { max-width: 250px; }
  .bb-hero { border-radius: 16px; }
  .bb-hero h1 { font-size: 2.25rem; }
}
</style>
"""


def apply_portfolio_theme() -> None:
    """Set cohesive Plotly defaults and inject presentation-only CSS."""
    # This only changes chart presentation. Existing px.* data arguments,
    # choropleth GeoJSON joins, colorscale, and Streamlit widgets stay untouched.
    chart_layout = go.layout.Template(
        layout=go.Layout(
            font=dict(family="Arial, Helvetica, sans-serif", color=NAVY, size=13),
            colorway=[TEAL, "#D59A45", "#4A7291", "#A07AA9", "#93AFA4", "#BF6B5E", "#4C8194"],
            paper_bgcolor="#FFFFFF",
            plot_bgcolor="#FFFFFF",
            xaxis=dict(gridcolor="#E8EFEC", zeroline=False, automargin=True),
            yaxis=dict(gridcolor="#E8EFEC", zeroline=False, automargin=True),
            legend=dict(title_text="", bgcolor="rgba(0,0,0,0)"),
            margin=dict(l=40, r=22, t=55, b=40),
        )
    )
    template = deepcopy(pio.templates["plotly_white"])
    template.layout.update(chart_layout.layout)
    pio.templates["beyond_borders"] = template
    pio.templates.default = "beyond_borders"
    st.markdown(STYLES, unsafe_allow_html=True)


def render_hero() -> None:
    """Display a static editorial cover while retaining native app tabs."""
    st.markdown(
        """
<div class="bb-hero">
  <div class="bb-eyebrow">🇳🇵 &nbsp; A data story about Nepal</div>
  <div class="bb-hero-grid">
    <div>
      <h1>Beyond Borders<span>Nepal Migration Explorer</span></h1>
      <p class="bb-description">
        Where are households with members abroad concentrated? Explore
        district-level migration patterns from the 2021 census alongside
        Nepal's changing remittance economy.
      </p>
    </div>
    <div class="bb-hero-panel">
      <strong>77</strong>
      <small>Districts represented in the 2021 census analysis</small>
    </div>
  </div>
  <div class="bb-hero-tags">
    <span>2021 Population Census</span>
    <span>World Bank remittances</span>
    <span>Python + Plotly + Streamlit</span>
  </div>
</div>
""",
        unsafe_allow_html=True,
    )


def render_sidebar() -> None:
    """Add provenance and navigational context without changing tab state."""
    with st.sidebar:
        st.markdown("### 🇳🇵 Beyond Borders")
        st.caption("Nepal migration and remittance analytics")
        st.link_button("↗ GitHub source code", GITHUB_URL, use_container_width=True)
        st.divider()
        st.markdown("**Explore the dashboard**")
        st.markdown("📈 **Remittance trends**  \n1993–2025, as available in the World Bank data")
        st.markdown("🗺️ **District explorer**  \n2021 census, 77 district-level records")
        st.markdown("📚 **Sources & methods**  \nDefinitions and research limitations")
        st.divider()
        st.markdown("**Data sources**")
        st.markdown(f"[National Statistics Office, Nepal]({CENSUS_URL})")
        st.markdown(f"[World Bank remittance indicator]({WORLD_BANK_URL})")
        st.divider()
        st.caption(
            "Household figures are a 2021 census snapshot. Remittances are "
            "economic flows. Neither measures annual migration departures."
        )


def render_footer() -> None:
    st.markdown(
        f"""
<div class="bb-footer">
  <span>© Beyond Borders · An open, reproducible Nepal data portfolio project</span>
  <span><a href="{GITHUB_URL}" target="_blank" rel="noopener noreferrer">View code on GitHub ↗</a></span>
</div>
""",
        unsafe_allow_html=True,
    )
