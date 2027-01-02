"""Run from the root with .venv/bin/python -m research.spatial."""
from collections import defaultdict
from itertools import combinations
from importlib.metadata import version
from pathlib import Path
import hashlib
import json

import numpy as np
import pandas as pd
from nepal_geo_data import get_geojson
from dashboard_gold import load_gold, DISTRICT
from .districts import prepare, fit, X, Y

OUT = Path(__file__).resolve().parent / "spatial_results"
SEED, B, LOCAL_B = 202101, 19999, 199999
ALIASES = {"KAVREPALANCHOWK":"KAVREPALANCHOK", "NAWALPUR":"NAWALPARASI EAST",
           "PARASI":"NAWALPARASI WEST", "EASTERN RUKUM":"RUKUM EAST", "WESTERN RUKUM":"RUKUM WEST"}


def boundaries(d, geo):
    """Order polygon rings by the same census codes as the numeric arrays."""
    if not d.map_key.is_unique:
        raise ValueError("Duplicate district key")
    shapes = {}
    for feature in geo["features"]:
        props, geom = feature["properties"], feature["geometry"]
        key = props["DISTRICT"].strip().upper()
        key = ALIASES.get(key, key)
        if key in shapes or geom["type"] != "Polygon":
            raise ValueError(f"Review polygon for {key}")
        shapes[key] = (int(props["province_code"]), geom["coordinates"])
    if set(shapes) != set(d.map_key):
        raise ValueError("Boundary and Gold names differ")
    rings = []
    for row in d.itertuples():
        province, shape = shapes[row.map_key]
        if province != row.province_code:
            raise ValueError(f"Wrong province for {row.map_key}")
        rings.append(shape)
    return rings


def graph(rings):
    """Rook uses shared nonzero line segments. Queen also accepts shared vertices."""
    edges, vertices = defaultdict(set), defaultdict(set)
    for i, polygon in enumerate(rings):
        for ring in polygon:
            points = list(map(tuple, ring))
            if len(points)<4 or points[0] != points[-1]:
                raise ValueError("Open or incomplete boundary")
            for a, b in zip(points, points[1:]):
                vertices[a].add(i)
                if a != b:
                    edges[tuple(sorted((a,b)))].add(i)
    def matrix(groups):
        result = np.zeros((len(rings),len(rings)), dtype=int)
        for members in groups.values():
            for i,j in combinations(members,2):
                result[i,j] = result[j,i] = 1
        return result
    return matrix(edges), matrix(vertices)


def weights(a):
    if not np.array_equal(a,a.T) or a.diagonal().any() or (a.sum(1)==0).any():
        raise ValueError("Check symmetry, self-links or isolated districts")
    seen, pending = set(), [0]
    while pending:
        i = pending.pop()
        if i not in seen:
            seen.add(i)
            pending.extend(np.flatnonzero(a[i]))
    if len(seen)!=len(a):
        raise ValueError("Disconnected district graph")
    return a/a.sum(1,keepdims=True)


def moran(values, w):
    """Vectorized over rows, including the n/S0 factor for binary weights."""
    x = np.asarray(values, dtype=float)
    z = x - x.mean(axis=-1,keepdims=True)
    ss = (z*z).sum(axis=-1)
    if np.any(ss==0) or not np.isfinite(ss).all():
        raise ValueError("Moran's I requires finite, varying data")
    return len(w)/w.sum() * (z*(z@w.T)).sum(axis=-1)/ss


def holm(p):
    order = np.argsort(p)
    corrected = np.empty(len(p))
    corrected[order] = np.minimum(1,np.maximum.accumulate(p[order]*np.arange(len(p),0,-1)))
    return corrected


def local_stats(x, w, rng, draws):
    """Hold the focal value fixed and sample its k neighbors without replacement."""
    z = (x-x.mean())/x.std(ddof=0)
    lag = w@z
    local = z*lag
    p = []
    for i, k in enumerate((w>0).sum(1)):
        pool = np.delete(z,i)
        # Partial Fisher-Yates shuffles for an independent subset in each draw.
        center = -z[i]**2/(len(x)-1)
        extreme = 0
        for start in range(0, draws, 10000):
            batch = min(10000, draws-start)
            indices = np.tile(np.arange(len(pool)), (batch,1))
            rows = np.arange(batch)
            for j in range(k):
                chosen = rng.integers(j,len(pool),size=batch)
                indices[:,j], indices[rows,chosen] = indices[rows,chosen], indices[:,j].copy()
            simulated = z[i]*pool[indices[:,:k]].mean(axis=1)
            extreme += np.count_nonzero(abs(simulated-center)>=abs(local[i]-center)-1e-12)
        p.append((1+extreme)/(draws+1))
    p = np.array(p)
    return pd.DataFrame(dict(z=z, lag_z=lag, local_i=local, p_local=p, p_holm=holm(p),
        quadrant=[("High" if a>0 else "Low")+"–"+("High" if b>0 else "Low")
                  if a*b!=0 else "On mean" for a,b in zip(z,lag)]))


def analyze(d, rings, draws=B, seed=SEED, local_draws=LOCAL_B):
    a,q = graph(rings)
    w = weights(a)
    x = d[Y].to_numpy()
    _, e, h = fit(d,X,province=True)
    design = np.column_stack([d[X],pd.get_dummies(d.province,dtype=float)])
    # Project each simulated outcome onto the same residual space as the fitted model.
    residualizer = np.eye(len(x)) - design@np.linalg.pinv(design)
    if not np.allclose(residualizer@x,e):
        raise ValueError("Regression design differs from the EDA model")
    perm, normal, wild, local = [np.random.default_rng(s) for s in np.random.SeedSequence(seed).spawn(4)]
    shuffled = perm.permuted(np.tile(x,(draws,1)),axis=1)
    errors = normal.standard_normal((draws,len(x))) @ residualizer.T
    signs = wild.choice([-1.,1.],size=errors.shape)
    bootstrap = (signs * (e/np.sqrt(1-h))) @ residualizer.T
    tests = []
    for measure, kind, values, simulated, null in [
        ("Absence","Row",x,shuffled,"Random district labels"),
        ("Absence","Binary",x,shuffled,"Random district labels"),
        ("Residual","Row",e,errors,"Independent Gaussian errors, refitted"),
        ("Residual","Row",e,bootstrap,"HC2 sign bootstrap, refitted"),
    ]:
        matrix = a if kind=="Binary" else w
        observed, sims = moran(values,matrix), moran(simulated,matrix)
        tests.append(dict(measure=measure,weights=kind,null=null,moran_i=observed,
                          null_mean=sims.mean(),null_q025=np.quantile(sims,.025),
                          null_q975=np.quantile(sims,.975),
                          p_upper=(1+np.count_nonzero(sims>=observed-1e-12))/(draws+1)))
    table = d[["district_code","district","province",Y]].reset_index(drop=True).copy()
    table["neighbors"] = a.sum(1)
    table["neighbor_rate_pct"] = w@x
    table["residual_pp"] = e
    table["neighbor_residual_pp"] = w@e
    table = table.join(local_stats(x,w,local,local_draws))
    pairs = pd.DataFrame([(d.iloc[i].district_code,d.iloc[j].district_code,
                           d.iloc[i].district,d.iloc[j].district)
                          for i,j in zip(*np.where(np.triu(a)))],
                         columns=["code_a","code_b","district_a","district_b"])
    return table, pairs, pd.DataFrame(tests), np.array_equal(a,q)


def main():
    from .spatial_report import render
    raw, _, manifest, release, _ = load_gold()
    d = prepare(raw)
    geo = get_geojson()
    rings = boundaries(d,geo)
    table, pairs, tests, same = analyze(d,rings)
    digest = lambda b: hashlib.sha256(b).hexdigest()
    meta = dict(gold_release=release, districts_sha256=manifest["files"][DISTRICT],
                geo_version=version("nepal-geo-data"), numpy=np.__version__, seed=SEED, simulations=B, local_simulations=LOCAL_B,
                geometry_sha256=digest(json.dumps(rings,separators=(",",":")).encode()),
                rook_equals_queen=bool(same), borders=len(pairs), districts=len(d),
                code={f.name:digest(f.read_bytes()) for f in Path(__file__).parent.glob("*.py")})
    html = render(table,pairs,tests,rings,meta)
    OUT.mkdir(exist_ok=True)
    for name,frame in [("districts",table),("borders",pairs),("global",tests)]:
        frame.to_csv(OUT/f"{name}.csv",index=False)
    (OUT/"run.json").write_text(json.dumps(meta,indent=2)+"\n")
    (OUT/"index.html").write_text(html,encoding="utf-8")
    print(tests.round(6).to_string(index=False))
    print("Holm-adjusted local detections:", (table.p_holm<=.05).sum())
    print(OUT/"index.html")


if __name__=="__main__":
    main()
