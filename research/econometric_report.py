"""Offline comparison of alternative geographic assumptions."""
def render(tables, source):
    payload = ",".join(key+":"+table.to_json(orient="records") for key,table in tables.items())
    return PAGE.replace("DATA_HERE",payload).replace("RELEASE_HERE",source["gold_release"][:12])


PAGE = """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Beyond Borders · Comparing spatial models</title>
<style>
*{box-sizing:border-box}body{margin:0 auto;max-width:1020px;padding:38px 5%;background:#faf9f5;color:#163345;font:16px/1.55 system-ui}
header{border-top:5px solid #087568;padding-top:16px}small{font-weight:700;letter-spacing:.1em;color:#086d62}
h1,h2{font:500 32px/1.1 Georgia,serif;margin:30px 0 10px}h1{font-size:clamp(35px,5vw,53px);margin-top:12px}
p{max-width:80ch}select{font:inherit;border:1px solid #98aaa7;border-radius:6px;padding:6px;background:white;color:inherit;max-width:100%}
label{display:inline-block;font-size:14px;font-weight:600;margin:4px 14px 10px 0}
.panel{padding:18px;background:white;border:1px solid #dbe5e1}.scroll{overflow:auto}
table{font-size:14px;width:100%;border-collapse:collapse}th,td{text-align:right;padding:9px;border-bottom:1px solid #dbe5e1;white-space:nowrap}
th:first-child,td:first-child{text-align:left}tr.best{background:#e0f1ed}strong{color:#086d62}
.line{display:grid;grid-template-columns:55px 1fr 54px;align-items:center;gap:12px;margin:10px 0}
.bar{height:14px;background:#087568;border-radius:2px}#modelNote{font-size:15px;margin:14px 0 0}
footer{margin:34px 0 0;color:#476576;font-size:13px}a{color:#086d62}
</style><header><small>BEYOND BORDERS &nbsp; / &nbsp; NEPAL 2021 &nbsp; / &nbsp; 77 DISTRICTS</small>
<h1>How much does geography change the model?</h1>
<p>Both spatial models fit better with immediate neighbors. The data give less guidance on whether districts share unmeasured conditions or whether their outcomes are linked directly.</p></header>
<h2>1. Change the neighborhood</h2>
<div class="panel"><label>Who counts as a neighbor?<br><select id="graph"><option value="Border">Shared border</option><option>Up to two borders</option></select></label>
<span id="links"></span>
<div class="scroll"><table><thead><tr><th>Model</th><th>Spatial parameter</th><th>AICc ↓</th><th>Δ AICc</th><th>Innovation I</th></tr></thead><tbody id="compare"></tbody></table></div>
<p id="modelNote" aria-live="polite"></p></div>
<p>OLS is the baseline. SEM lets unexplained deviations travel through the graph. SAR links each outcome to its neighbors’ outcomes. AICc rewards fit and penalizes complexity. A small gap gives little reason to prefer one model. All models include the same province intercepts.</p>
<h2>2. Compare the same quantity</h2>
<div class="panel">
<label>Predictor<br><select id="term"><option value="literacy_pct">Literacy, ages 5+</option><option value="age_15_64_pct">Share aged 15–64</option><option value="literacy_gap_pp">Male minus female literacy</option></select></label>
<label>Difference in percentage points<br><select id="size"><option>1</option><option>3</option><option>5</option></select></label>
<div class="scroll"><table><thead><tr><th>Model</th><th>Average direct</th><th>Average indirect</th><th>Total</th></tr></thead><tbody id="impact"></tbody></table></div>
<p id="meaning"></p></div>
<p>All entries are percentage points of household absence. The direct term averages own-district responses, including feedback. The indirect term adds modeled responses elsewhere. OLS and SEM set indirect responses to zero by construction. These are model contrasts, not estimates of policy effects.</p>
<h2>3. How uncertain is the OLS slope?</h2>
<div class="panel"><div id="bars"></div><p id="width"></p></div>
<p>Bars show standard errors for the selected predictor per one percentage point. HC3 allows unequal variance. The distance checks retain its leverage adjustment and include cross-district covariance with declining weights. Distances use approximate district centers. No single radius is known to be correct.</p>
<h2>4. Separate prediction errors from innovations</h2>
<div class="panel"><label>District · shared borders only<br><select id="district"></select></label><p id="actual"></p>
<div class="scroll"><table><thead><tr><th>Model</th><th>Fitted mean (%)</th><th>Observed − mean (pp)</th><th>Innovation (pp)</th></tr></thead><tbody id="diagnosis"></tbody></table></div></div>
<p>The fitted mean uses the measured predictors. Innovations remove the dependence assumed by each model. A smaller Moran’s I for innovations alone does not establish better prediction. The first table always evaluates innovations using immediate borders.</p>
<footer>Exploratory cross-section · Gold RELEASE_HERE · <a href="models.csv">Model data</a> · <a href="impacts.csv">Impacts and intervals</a> · <a href="uncertainty.csv">Spatial uncertainty</a></footer>
<script>
const data={DATA_HERE}, el=id=>document.getElementById(id), fmt=x=>x.toFixed(3);
const models=['OLS','SEM','SAR'];
function row(items,cls=''){return '<tr class="'+cls+'">'+items.map(x=>'<td>'+x+'</td>').join('')+'</tr>'}
function draw(){
 const graph=el('graph').value, term=el('term').value, change=+el('size').value;
 const fits=data.models.filter(r=>r.graph===graph);
 const sorted=[...fits].sort((a,b)=>a.aicc-b.aicc), best=sorted[0];
 el('links').textContent=best.links+' undirected pairs';
 el('compare').innerHTML=fits.map(r=>row([r.model,r.theta===null?'—':(r.model==='SEM'?'λ ':'ρ ')+fmt(r.theta),r.aicc.toFixed(2),(r.aicc-best.aicc).toFixed(2),fmt(r.innovation_I)],r===best?'best':'')).join('');
 el('modelNote').textContent=best.model+' leads by '+(sorted[1].aicc-best.aicc).toFixed(2)+' AICc points over '+sorted[1].model+'. OLS is '+(fits[0].aicc-best.aicc).toFixed(2)+' points above the minimum.';
 const selected=data.impacts.filter(r=>r.graph===graph&&r.term===term);
 el('impact').innerHTML=models.map(m=>row([m,...selected.filter(r=>r.model===m).map(r=>fmt(r.estimate*change))])).join('');
 const coeff=data.coefficients.find(r=>r.graph===graph&&r.model==='SAR'&&r.term===term);
 el('meaning').textContent='The raw SAR coefficient is '+fmt(coeff.beta)+' per point. Neighbor feedback changes the direct and total comparisons.';
 const se=data.uncertainty.filter(r=>r.term===term), max=Math.max(...se.map(r=>r.se));
 el('bars').innerHTML=se.map(r=>'<div class="line"><span>'+(r.radius_km?r.radius_km+' km':'HC3')+'</span><div class="bar" style="width:'+r.se/max*100+'%"></div><span>'+fmt(r.se)+'</span></div>').join('');
 el('width').textContent='OLS slope stays at '+fmt(se[0].slope)+'. At 150 km the approximate 95% interval runs from '+fmt(se[2].lower)+' to '+fmt(se[2].upper)+'.';
}
function inspect(){
 const d=data.districts.find(r=>r.district_code===+el('district').value);
 el('actual').textContent=d.province+' · Observed household absence '+d.household_rate_pct.toFixed(2)+'%';
 el('diagnosis').innerHTML=models.map(m=>row([m,d[m+'_mean'].toFixed(2),(d.household_rate_pct-d[m+'_mean']).toFixed(2),d[m+'_innovation'].toFixed(2)])).join('');
}
for(const d of [...data.districts].sort((a,b)=>a.district.localeCompare(b.district)))el('district').add(new Option(d.district,d.district_code));
el('district').value=51;el('district').onchange=inspect;
for(const id of ['graph','term','size'])el(id).onchange=draw;
draw();inspect();
</script></html>"""
