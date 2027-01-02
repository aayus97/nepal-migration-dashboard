"""Offline fold explorer. Only completed predictions are used to draw the page."""
import math
import json


def render(results,d,rings,release):
    coords = [p for polygon in rings for ring in polygon for p in ring]
    lon,lat=zip(*coords)
    scale=950/(max(lon)-min(lon))
    vertical=scale/math.cos(math.radians(28))
    west,north=min(lon),max(lat)
    paths=[]
    for row, polygon in zip(d.itertuples(),rings):
        path="".join("M"+"L".join(f"{25+(p[0]-west)*scale:.1f},{18+(north-p[1])*vertical:.1f}" for p in ring)+"Z" for ring in polygon)
        paths.append(f'<path data-code="{row.district_code}" d="{path}"><title>{row.district.title()}</title></path>')
    records={k:v.to_dict("records") for k,v in results.items() if k in ("scores","bounded_scores")}
    records["splits"]=results["splits"].query("scheme != 'Random'").to_dict("records")
    records["predictions"]=results["predictions"].query("scheme != 'Random'").drop(columns="theta").to_dict("records")
    records["provinces"]=sorted(d.province.unique())
    data=json.dumps(records,allow_nan=False)
    return (TEMPLATE.replace("@DATA@",data).replace("@RELEASE@",release[:12])
            .replace("@MAP@","".join(paths)).replace("@HEIGHT@",str(round((north-min(lat))*vertical)+36)))


TEMPLATE = """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Beyond Borders · Predicting hidden districts</title>
<style>
*{box-sizing:border-box}body{margin:auto;max-width:1060px;padding:32px 4%;color:#19384a;background:#f8f8f4;font:16px/1.55 system-ui}
header{border-top:5px solid #09766a;padding-top:18px}small{color:#096458;font-weight:700;letter-spacing:.1em}
h1,h2{font:500 32px/1.13 Georgia;margin:30px 0 12px}h1{font-size:clamp(35px,5vw,55px);margin-top:12px}
p{max-width:83ch} .panel{background:white;border:1px solid #dae4de;padding:18px;margin:14px 0}
select{font:inherit;background:white;padding:6px 8px;border:1px solid #a4b8b5;border-radius:5px;color:inherit}
label{display:inline-block;margin:0 12px 9px 0;font-weight:600;font-size:14px}
table{width:100%;border-collapse:collapse;font-size:14px}th,td{padding:9px 7px;border-bottom:1px solid #dde5e4;text-align:right;white-space:nowrap}
th:first-child,td:first-child{text-align:left}.win{background:#def3ee;color:#045e55;font-weight:bold}.scroll{overflow:auto}
.map{display:grid;grid-template-columns:2fr 1fr;gap:20px;align-items:center}
svg{width:100%}path{stroke:white;stroke-width:1;fill-rule:evenodd}path:hover{stroke:#183448;stroke-width:2}
i{display:inline-block;width:12px;height:12px;margin:0 4px 0 8px}aside{font-size:15px}
strong{color:#06685f}#metric{font:40px Georgia;color:#06685f}
footer{color:#506776;font-size:13px;margin-top:26px}a{color:#08695f}
@media(max-width:710px){.map{grid-template-columns:1fr}th,td{padding:6px}}
</style>
<header><small>BEYOND BORDERS &nbsp; / &nbsp; NEPAL 2021 &nbsp; / &nbsp; 77 DISTRICTS</small>
<h1>Can we predict an unseen province?</h1>
<p>When nearby outcomes are available, the spatial error model has the smallest average error. When we also hide the neighboring districts, the average of the training districts wins.</p></header>
<h2>1. Compare the prediction tasks</h2>
<div class="panel"><label>Error measure <select id="measure"><option value="mae">Mean absolute error</option><option value="rmse">Root mean squared error</option></select></label>
<label><input type="checkbox" id="clip"> Limit predictions to 0–100%</label>
<div class="scroll"><table><thead><tr><th>Model</th><th>Random</th><th>Province</th><th>Province + buffer</th></tr></thead><tbody id="scores"></tbody></table></div>
<p id="caption"></p></div>
<p>Random hides scattered districts in 20 repetitions of seven folds. Province hides all districts in a province. The buffer additionally hides every external district sharing its border. Only the province itself is scored. Lower errors are better. Each district carries equal weight.</p>
<h2>2. Inspect a held-out province</h2>
<div class="panel"><label>Province<br><select id="region"></select></label>
<label>Model<br><select id="model"><option>SEM</option><option>SAR</option><option>OLS</option><option>Mean</option></select></label>
<label><input id="buffer" type="checkbox"> Hide adjacent districts</label>
<div class="map"><svg aria-label="Training, buffer and test districts" viewBox="0 0 1000 @HEIGHT@">@MAP@</svg>
<aside aria-live="polite"><div id="metric"></div><div id="fold"></div></aside></div>
<div class="scroll"><table><thead><tr><th>Test district</th><th>Observed %</th><th>Predicted %</th><th>Error (pp)</th></tr></thead><tbody id="districts"></tbody></table></div>
<p>Rows are ordered by absolute error. Positive errors mean the model predicted too high. Predictions are computed before the observed values are used for scoring.</p></div>
<h2>3. Read the result carefully</h2>
<p>Mean predicts the training average. OLS uses literacy, the literacy gap and the share aged 15–64. SEM models correlated disturbances. SAR links district outcomes through the border network. All regressions use a common intercept because a missing province has no data for estimating its own baseline.</p>
<p>We assume borders and predictor values are available for all districts. This is a missing-outcome exercise within 2021. It cannot establish accuracy in a future census or identify causes. Buffering changes both training size and location. Seven provinces give limited evidence about small performance differences.</p>
<footer>Gold @RELEASE@ · <a href="scores.csv">Pooled scores</a> · <a href="folds.csv">Fold scores</a> · <a href="predictions.csv">All predictions</a> · <a href="splits.csv">Split audit</a></footer>
<script>
const data=@DATA@, el=id=>document.getElementById(id), models=['Mean','OLS','SEM','SAR'], tasks=['Random','Province','Province + buffer'];
const cell=s=>'<td>'+s+'</td>', title=s=>s.toLowerCase().replace(/\\b\\w/g,x=>x.toUpperCase());
for(const p of data.provinces) el('region').add(new Option(p,p));
el('region').value='Gandaki';
function update(){
 const m=el('measure').value, clip=el('clip').checked, chosen=clip?data.bounded_scores:data.scores;
 const best=tasks.map(s=>Math.min(...chosen.filter(r=>r.scheme===s).map(r=>r[m])));
 el('scores').innerHTML=models.map(name=>'<tr>'+cell(name)+tasks.map((s,j)=>{
 const n=chosen.find(r=>r.model===name&&r.scheme===s)[m];
 return '<td class="'+(n===best[j]?'win':'')+'">'+n.toFixed(2)+'</td>'}).join('')+'</tr>').join('');
 const outside=data.bounded_scores.reduce((n,r)=>n+r.outside_range,0);
 el('caption').textContent='Errors in percentage points. Green marks the lowest error in each column. '+outside+' raw predictions fell outside 0–100% across all runs.';
 const scheme=el('buffer').checked?tasks[2]:tasks[1], region=el('region').value;
 const split=data.splits.find(r=>r.scheme===scheme&&r.fold===region);
 const buffer=split.buffer_codes.split(' ').map(Number);
 const rows=data.predictions.filter(r=>r.fold===region&&r.scheme===scheme&&r.model===el('model').value).map(r=>{
 const pred=clip?Math.max(0,Math.min(100,r.predicted)):r.predicted;
 return {...r,pred,err:pred-r.observed}}).sort((a,b)=>Math.abs(b.err)-Math.abs(a.err));
 const test=rows.map(r=>r.district_code), colors=['#a9c6ca','#eaae4f','#087364'];
 document.querySelectorAll('path').forEach(p=>{const code=+p.dataset.code;p.style.fill=colors[test.includes(code)?2:buffer.includes(code)?1:0]});
 const v=rows.reduce((sum,r)=>sum+(m==='mae'?Math.abs(r.err):r.err*r.err),0)/rows.length;
 el('metric').textContent=(m==='mae'?v:Math.sqrt(v)).toFixed(2)+' pp';
 el('fold').innerHTML=region+' · '+m.toUpperCase()+'<br><br>'+['Training','Buffer','Test'].map((s,j)=>'<i style="background:'+colors[j]+'"></i>'+s+' · '+[split.n_train,split.n_buffer,split.n_test][j]).join('<br>');
 el('districts').innerHTML=rows.map(r=>'<tr>'+cell(title(r.district))+cell(r.observed.toFixed(2))+cell(r.pred.toFixed(2))+cell(r.err.toFixed(2))+'</tr>').join('');
}
document.querySelectorAll('select,input').forEach(e=>e.onchange=update);update();
</script></html>"""
