"""Standalone offline district map, built from the exact analysis rings."""
import math
from pathlib import Path


def render(table, pairs, tests, rings, meta):
    points = [point for district in rings for ring in district for point in ring]
    lon, lat = zip(*points)
    west, north = min(lon), max(lat)
    scale = 950/(max(lon)-west)
    vertical = scale/math.cos(math.radians(sum([north,min(lat)])/2))
    height = round((north-min(lat))*vertical)+35
    def point(p):
        return f"{25+(p[0]-west)*scale:.1f},{16+(north-p[1])*vertical:.1f}"
    paths = []
    for row, polygon in zip(table.itertuples(), rings):
        path = "".join("M"+"L".join(map(point, ring))+"Z" for ring in polygon)
        paths.append(f'<path data-code="{row.district_code}" d="{path}"><title>{row.district.title()} · {row.household_rate_pct:.2f}%</title></path>')
    chosen = table[table.p_holm<=.05].sort_values("p_holm")
    rows = "".join(f'<tr><td>{r.district.title()}</td><td>{r.quadrant}</td><td>{r.household_rate_pct:.2f}%</td><td>{r.neighbor_rate_pct:.2f}%</td><td>{r.p_holm:.6f}</td></tr>' for r in chosen.itertuples())
    tests_html = "".join(f'<tr><td>{r.measure} · {r.weights.lower()}</td><td>{r.null}</td><td>{r.moran_i:.3f}</td><td>{r.null_mean:.3f}</td><td>{r.p_upper:.5f}</td></tr>' for r in tests.itertuples())
    return f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Nepal · Household absence across borders</title>
<style>
*{{box-sizing:border-box}}body{{margin:auto;padding:32px 4%;max-width:1160px;color:#152f3c;background:#faf9f5;font:16px/1.55 system-ui}}
h1,h2{{font:500 34px/1.1 Georgia;margin:28px 0 12px}}h1{{font-size:clamp(35px,5vw,58px);margin-top:14px}}
header{{border-top:5px solid #0a766e;padding-top:16px}}small{{font-weight:700;letter-spacing:.13em;color:#086961}}
p{{max-width:82ch}}.controls,#legend{{display:flex;flex-wrap:wrap;gap:8px;align-items:center}}
button,select{{font:inherit;color:inherit;border:1px solid #bccac7;border-radius:6px;background:white;padding:7px 11px;cursor:pointer}}
button[aria-pressed=true]{{background:#153843;color:white}}select{{max-width:100%}}
#legend{{font-size:13px;margin:12px 0}}i{{display:inline-block;width:13px;height:13px;margin:0 4px 0 8px;vertical-align:-1px}}
.map{{display:grid;grid-template-columns:2.4fr 1fr;gap:20px;align-items:center;background:#fff;border:1px solid #dde4df;padding:16px}}
svg{{width:100%}}path{{stroke:white;stroke-width:1;fill-rule:evenodd;cursor:pointer}}path:hover{{opacity:.7}}
aside{{font-size:14px}}aside h2{{margin:12px 0 3px;font-size:28px}}aside button{{padding:3px 6px;margin:2px;font-size:13px}}
.scroll{{overflow:auto}}table{{width:100%;border-collapse:collapse;font-size:14px}}th,td{{text-align:right;padding:9px 5px;border-bottom:1px solid #ccd8d6}}th:nth-child(-n+2),td:nth-child(-n+2){{text-align:left}}
footer{{font-size:13px;color:#43636b;margin-top:28px}}@media(max-width:760px){{.map{{grid-template-columns:1fr}}}}
</style><header><small>BEYOND BORDERS &nbsp; / &nbsp; NEPAL · 2021 CENSUS</small>
<h1>Do neighboring districts look alike?</h1>
<p>Household absence clusters geographically. Neighboring districts also tend to have similar errors in the model that accounts for literacy, age, the literacy gap and province.</p></header>
<div class="controls"><button data-mode="rate">Household absence</button><button data-mode="local">Local clusters</button><button data-mode="residual">Regression residuals</button></div>
<div id="legend"></div><div class="map"><svg viewBox="0 0 1000 {height}" aria-label="Nepal district map">{"".join(paths)}</svg>
<aside><label for="pick">Inspect a district</label><br><select id="pick"></select><div id="details" aria-live="polite"></div></aside></div>
<p id="note"></p>
<h2>How strong is the pattern?</h2>
<p>Moran’s I compares each district’s deviation from the district mean with its neighbors’ deviations. Under row weights each district has one vote. Under binary weights each border has one vote. Larger positive values indicate greater similarity.</p>
<div class="scroll"><table><tr><th>Measure · weights</th><th>Reference model</th><th>Observed I</th><th>Null mean</th><th>Upper-tail p</th></tr>{tests_html}</table></div>
<p>Each row uses {meta['simulations']:,} simulations. The smallest reportable upper-tail p is {1/(1+meta['simulations']):.5f}. Residuals use refitted simulations because province controls constrain the errors. These diagnostics cannot identify a causal mechanism.</p>
<h2>Which districts stand out locally?</h2>
<p>{(table.p_local<=.05).sum()} districts pass an unadjusted 5% screen. After Holm correction for 77 comparisons, {len(chosen)} remain. High and low refer to the unweighted district mean of {table.household_rate_pct.mean():.2f}%. The second label describes the average of adjacent districts.</p>
<div class="scroll"><table><tr><th>District</th><th>Pattern</th><th>Rate</th><th>Neighbors</th><th>Adjusted p</th></tr>{rows}</table></div>
<p>Each conditional test holds the selected district fixed and samples its number of neighbors from the other 76 districts {meta['local_simulations']:,} times. A gray district has insufficient evidence after correction. A neighbor of a highlighted district need not pass its own test.</p>
<footer>NSO Nepal · 2021 household Table 17 · Gold {meta['gold_release'][:12]} · nepal-geo-data {meta['geo_version']} · {meta['borders']} shared borders. Boundaries are from the project map package. Cross-border links outside Nepal are excluded.</footer>
<script>const rows={table.to_json(orient='records',double_precision=12)}, edges={pairs[['code_a','code_b']].to_json(orient='values')};""" + JS


JS = """
const places=new Map(rows.map(d=>[d.district_code,d])), $=id=>document.getElementById(id);
const layers={
 rate:[['#daefea','#97d5c6','#50afa5','#177970','#074640'],['<10%','10–<20%','20–<30%','30–<40%','40%+'],d=>Math.min(4,Math.floor(d.household_rate_pct/10)),
 'Rates measure households reporting at least one person abroad. Choose a district on the map or from the list, then follow a shared border using the district buttons.'],
 local:[['#dedfdb','#b34620','#25659b','#e5a644','#76b9c8'],['No detection','High–High','Low–Low','High–Low','Low–High'],d=>d.p_holm>.05?0:1+['High–High','Low–Low','High–Low','Low–High'].indexOf(d.quadrant),
 'Colors show only districts passing the adjusted 5% threshold. Labels in the detail panel show the descriptive pattern for every district.'],
 residual:[['#205987','#8abdd7','#ecece5','#e7aa82','#ab4027'],['Below −6','−6 to <−2','−2 to <2','2 to <6','6+ pp'],d=>[-6,-2,2,6].filter(k=>d.residual_pp>=k).length,
 'Residual = observed minus fitted household absence in percentage points. Orange means higher absence than the model predicted.']};
const title=s=>s.toLowerCase().replace(/\\b\\w/g,m=>m.toUpperCase());
function choose(id){
 const d=places.get(id); $('pick').value=id;
 const el=document.querySelector('path[data-code="'+id+'"]');el.parentNode.append(el);
 document.querySelectorAll('path').forEach(p=>{p.style.stroke=p===el?'#0d2233':'white';p.style.strokeWidth=p===el?3:1});
 $('details').innerHTML='<h2>'+title(d.district)+'</h2>'+d.province+'<p>Household absence <b>'+d.household_rate_pct.toFixed(2)+'%</b><br>Neighbor mean <b>'+d.neighbor_rate_pct.toFixed(2)+'%</b><br>Residual <b>'+d.residual_pp.toFixed(2)+' pp</b><br>Pattern <b>'+d.quadrant+'</b><br>Adjusted p <b>'+d.p_holm.toFixed(6)+'</b></p>'+d.neighbors+' neighbors<br>';
 for(const edge of edges.filter(e=>e.includes(id))){
   const other=edge.find(k=>k!==id), b=document.createElement('button');
   b.textContent=title(places.get(other).district);b.onclick=()=>choose(other);$('details').append(b)
 }
}
function paint(m){
 const [colors,labels,bin,note]=layers[m];
 document.querySelectorAll('[data-mode]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.mode===m));
 document.querySelectorAll('path').forEach(p=>{const d=places.get(+p.dataset.code);p.style.fill=colors[bin(d)];p.onclick=()=>choose(d.district_code)});
 $('legend').innerHTML=labels.map((l,i)=>'<span><i style="background:'+colors[i]+'"></i>'+l+'</span>').join('');
 $('note').textContent=note;
}
for(const d of [...rows].sort((a,b)=>a.district.localeCompare(b.district))) $('pick').add(new Option(title(d.district),d.district_code));
$('pick').onchange=()=>choose(+$('pick').value);
document.querySelectorAll('[data-mode]').forEach(b=>b.onclick=()=>paint(b.dataset.mode));
paint('rate');choose(51);
</script></html>"""
