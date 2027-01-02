"""A standalone HTML lesson. Plotly is embedded once for offline use."""
import numpy as np
import plotly.graph_objects as go
from plotly.io import to_html
from .districts import Y, X, LIT, NAMES

INK, GREEN, GOLD = "#162e3c", "#08796e", "#b54929"
COLORS = ["#3763aa", "#07806e", "#b85037", "#764fa3", "#ba8207", "#ad467a", "#408caa"]


def plot(fig, name, height=350):
    fig.update_layout(template="plotly_white", font=dict(family="Arial", size=13, color=INK),
                      margin=dict(t=14,b=50,l=55,r=18), height=height, hovermode="closest",
                      legend=dict(orientation="h", y=1.03, yanchor="bottom"))
    return to_html(fig, full_html=False, include_plotlyjs=name == "distribution",
                   div_id=name, config={"responsive": True, "displayModeBar": False})


def render(d, results, release):
    rate = d[Y]
    national = np.average(rate, weights=d.total_households)
    hist = go.Figure(go.Histogram(x=rate, xbins=dict(start=0,end=45,size=5),
                                  marker_color=GREEN, hovertemplate="%{y} districts<extra></extra>"))
    hist.update_layout(bargap=.07, xaxis_title="Households reporting someone abroad (%)",
                       yaxis_title="Districts")
    hist.add_vline(x=national, line_color=GOLD, line_dash="dot",
                   annotation_text=f"Nepal {national:.2f}%",annotation_position="top right")
    scatter = go.Figure()
    buttons = []
    for j, col in enumerate(X):
        for color, (province, part) in zip(COLORS, d.groupby("province")):
            scatter.add_scatter(x=part[col], y=part[Y], text=part.district.str.title(), name=province,
                                visible=j==0, mode="markers", marker=dict(size=10, color=color, opacity=.82),
                                hovertemplate="<b>%{text}</b><br>"+NAMES[col]+" %{x:.2f}<br>Absence %{y:.2f}%<extra>%{fullData.name}</extra>")
        slope, intercept = np.polyfit(d[col], d[Y], 1)
        ends = np.array([d[col].min(), d[col].max()])
        scatter.add_scatter(x=ends,y=intercept+slope*ends,mode="lines",visible=j==0,
                            name="All districts",line=dict(color=INK,dash="dot"),hoverinfo="skip")
        buttons.append(dict(label=NAMES[col], method="update", args=[
            {"visible":[i//8==j for i in range(24)]},{"xaxis.title.text":NAMES[col]}]))
    scatter.update_layout(xaxis_title=NAMES[LIT],yaxis_title=NAMES[Y],
                          updatemenus=[dict(buttons=buttons,x=0,y=-.18,xanchor="left",yanchor="top")])
    scatter.update_yaxes(rangemode="tozero")
    corr = results["correlations"].rename(index=NAMES,columns={"pearson":"Pearson r","spearman":"Spearman ρ"})
    models = results["models"]
    slopes = models[models.term==LIT]
    final = models[models.model=="Within province"].set_index("term")
    beta = final.loc[LIT,"slope"]
    forest = go.Figure(go.Scatter(x=slopes.slope,y=slopes.model,mode="markers",
                         marker=dict(color=GREEN,size=11),error_x=dict(array=1.96*slopes.hc3_se,color=GREEN),
                         hovertemplate="%{y}<br>Slope %{x:.3f}<extra></extra>"))
    forest.update_yaxes(autorange="reversed",automargin=True)
    forest.add_vline(x=0,line_color=INK,line_width=1)
    forest.update_xaxes(title="Absence points per literacy point")
    omitted=results["omissions"]
    prov=omitted[omitted.omit=="province"].sort_values(LIT)
    dist=omitted[omitted.omit=="district"]
    def table(frame):
        return '<div class="scroll">'+frame.to_html(float_format=lambda x:f"{x:.3f}",border=0)+'</div>'
    return f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Literacy and household absence in Nepal</title>
<style>
body{{margin:auto;max-width:900px;padding:40px 5%;font:17px/1.6 system-ui;color:{INK};background:white}}
h1,h2{{font-family:Georgia,serif;font-weight:500;line-height:1.12}}h1{{font-size:clamp(37px,6vw,62px);margin:15px 0}}h2{{font-size:31px;margin:36px 0 12px}}
header{{border-top:6px solid {GREEN};padding-top:18px}}small{{color:{GREEN};letter-spacing:.09em;font-weight:650}}
section{{border-bottom:1px solid #cfdedb;padding-bottom:18px}}.scroll{{overflow:auto}}
table{{border-collapse:collapse;width:100%;font-size:15px}}th,td{{padding:8px;text-align:right;border-bottom:1px solid #dde7e5}}
th:first-child{{text-align:left}}aside{{background:#eef6f3;padding:16px 20px;border-left:4px solid {GREEN}}}
a{{color:{GREEN}}}footer{{font-size:14px;margin-top:28px;overflow-wrap:anywhere}}
</style><header><small>BEYOND BORDERS &nbsp; / &nbsp; NEPAL 2021 &nbsp; / &nbsp; 77 DISTRICTS</small>
<h1>Literacy and household absence abroad</h1>
<p>Districts with higher literacy tended to report higher household absence. The estimated difference depends on which districts we compare.</p></header>
<section><h2>1. What does a typical district look like?</h2>
<p>The median district had {rate.median():.2f}% of households reporting at least one person abroad. The middle half ranged from {rate.quantile(.25):.2f}% to {rate.quantile(.75):.2f}%.</p>
{plot(hist,"distribution",285)}
<p>Give every district the same weight and the mean is {rate.mean():.2f}%. Give every household the same weight and it becomes {national:.2f}%. Each bar counts districts in a five-point interval.</p></section>
<section><h2>2. Which measures move together?</h2>
<p>Choose a horizontal axis below the chart. Hover over a point for the district. Each dot carries equal weight. The dotted line fits all 77 districts even when you hide a province in the legend.</p>
{plot(scatter,"relationships",550)}
{table(corr)}
<p>Pearson measures straight-line association. Spearman compares ranks. Both run from −1 to +1. The literacy gap is male minus female literacy, in percentage points. Literacy uses people aged five and older. Age share uses all residents.</p></section>
<section><h2>3. Why does adjustment change the slope?</h2>
<p>A five-point literacy difference corresponds to {5*slopes.slope.iloc[0]:.2f} points of fitted household absence in the simple model. The estimate is {5*beta:.2f} points when comparing districts in the same province at the same age share and literacy gap.</p>
{plot(forest,"slopes",320)}
<p>The first three models add predictors in sequence. The fourth adds a separate baseline for each province. The last repeats the fourth with household counts as weights. Age share and literacy are positively correlated (r = {d[LIT].corr(d[X[1]]):.2f}), and age share has a negative adjusted slope. This helps explain the larger literacy slope after adjustment.</p>
<h3>Within-province model</h3>
{table(final[["slope","lower","upper"]].rename(index=NAMES, columns={"slope":"Slope","lower":"Lower 95%","upper":"Upper 95%"}))}
<p>R² = {final.r2.iloc[0]:.3f} for the entire model, including province differences. The intervals and whiskers are approximate model-based 95% intervals using HC3 standard errors and a normal multiplier of 1.96. They allow unequal residual variance but assume independent districts. Nearby districts may share shocks.</p></section>
<section><h2>4. Does one place drive the result?</h2>
<p>Refitting the fourth model while dropping one district at a time gives literacy slopes from {dist[LIT].min():.2f} to {dist[LIT].max():.2f}. Omitting whole provinces gives a wider range. Each row below uses the remaining districts.</p>
{table(prov.set_index("name")[["retained",*X]].rename(columns={"retained":"Districts",LIT:"Literacy",X[1]:"Age share",X[2]:"Literacy gap"}).rename_axis("Excluded province"))}
<p>The literacy slope stays positive. The gap slope changes sign. These ranges describe sensitivity to the included places.</p></section>
<h2>Interpretation limits</h2><aside>All districts are observed in a single census. Sampling uncertainty about these 77 observed rates is not what the model intervals measure. Household absence is a census snapshot, and the education measures describe residents. We cannot infer who migrated, whether literacy preceded migration, or what would happen under a policy change.</aside>
<footer>Source · <a href="https://censusresults.nsonepal.gov.np/downloads/census-dataset">Nepal NSO 2021 census</a> · Household 17 and individual 01, 04, 17. Individual 18 counts are available in the dataset but excluded from the models because coverage differs.<br>Gold release · {release}</footer></html>"""
