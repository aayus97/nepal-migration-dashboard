"""Spatial econometrics for the Nepal district lesson. Run as a module."""
from pathlib import Path
import hashlib
import json
import numpy as np
import pandas as pd
from dashboard_gold import load_gold, DISTRICT
from .districts import X, Y, prepare, fit
from .spatial import boundaries, get_geojson, graph, weights, moran

BASE = Path(__file__).resolve().parent
OUT = BASE / "econometric_results"


def inputs():
    raw, _, manifest, release, _ = load_gold()
    d = prepare(raw)
    rings = boundaries(d, get_geojson())
    meta = json.loads((BASE.parent/"data/boundaries.json").read_text())
    digest = hashlib.sha256(json.dumps(rings,separators=(",",":")).encode()).hexdigest()
    if meta["geometry_sha256"] != digest:
        raise ValueError("Review changed boundaries before updating data/boundaries.json")
    meta.update(gold_release=release, districts_sha256=manifest["files"][DISTRICT])
    a, _ = graph(rings)
    if a.sum() != 2*meta["borders"]:
        raise ValueError("Different border count")
    # Seven province intercepts span the intercept plus six dummy variables.
    design = d[X].join(pd.get_dummies(d.province, dtype=float))
    return d, design, a, rings, meta


def centers(rings):
    """Approximate area centroids in a local equirectangular projection, km."""
    points = []
    for polygon in rings:
        if len(polygon) != 1:
            raise ValueError("Review polygons with interior rings")
        xy = np.radians(np.asarray(polygon[0]) - [84.,28.]) * [6371*np.cos(np.radians(28)),6371]
        a,b = xy[:-1], xy[1:]
        cross = a[:,0]*b[:,1] - b[:,0]*a[:,1]
        points.append(((a+b)*cross[:,None]).sum(0)/(3*cross.sum()))
    return np.array(points)


def spatial_se(x, residual, h, distance, radius):
    """Leverage-adjusted spatial HAC. At zero radius this reduces to HC3."""
    u = np.linalg.pinv(x) * (residual/(1-h))
    if radius:
        # Compact Wendland C2 taper gives a PSD kernel on planar coordinates.
        t = distance/radius
        kernel = np.maximum(1-t,0)**4 * (1+4*t)
    else:
        kernel = np.eye(len(x))
    return np.sqrt(np.diag(u @ kernel @ u.T))


def profile(theta, x, y, w, kind):
    """Gaussian log likelihood after fitting beta and sigma squared at theta."""
    if kind not in ("SEM","SAR","OLS") or abs(theta)>=1 or (kind=="OLS" and theta):
        raise ValueError("Unknown model or inadmissible spatial parameter")
    b = np.eye(len(y)) - theta*w
    transformed = b@x if kind=="SEM" else x
    target = b@y
    beta, _, rank, _ = np.linalg.lstsq(transformed,target,rcond=None)
    if rank!=x.shape[1]:
        raise ValueError("Singular design")
    innovation = target - transformed@beta
    s2 = innovation@innovation/len(y)
    sign, logdet = np.linalg.slogdet(b)
    if sign <= 0 or s2<=0:
        raise ValueError("Invalid spatial transformation")
    ll = logdet - len(y)/2*(np.log(2*np.pi*s2)+1)
    return ll, beta, innovation


def estimate(x,y,w,kind):
    """Find the best grid bracket, then refine by golden-section search."""
    def value(t):
        return profile(t,x,y,w,kind)[0]
    theta = 0.
    if kind!="OLS":
        grid = np.linspace(-.999,.999,101)
        i = int(np.argmax([value(t) for t in grid]))
        if i in (0,len(grid)-1):
            raise ValueError("Likelihood maximum near stability boundary")
        low,high = grid[i-1],grid[i+1]
        for _ in range(40):
            step = .38196601125*(high-low)
            if value(low+step) < value(high-step):
                low += step
            else:
                high -= step
        theta = (low+high)/2
    ll,beta,e = profile(theta,x,y,w,kind)
    n,k = x.shape
    # Observed information for beta and theta after profiling out variance.
    b = np.eye(n)-theta*w
    multiplier = np.linalg.solve(b,np.eye(n))
    v = e@e/n
    if kind=="OLS":
        cov = v*np.linalg.inv(x.T@x)
    else:
        j = -(b@x if kind=="SEM" else x)
        g = -w@(y-x@beta if kind=="SEM" else y)
        cross = j.T@g
        if kind=="SEM":
            cross += (w@x).T@e
        z = multiplier@w
        curvature = np.trace(z@z)+(g@g-2*(e@g)**2/(e@e))/v
        info = np.block([[j.T@j/v, cross[:,None]/v],
                         [cross[None,:]/v, np.array([[curvature]])]])
        np.linalg.cholesky(info)
        cov = np.linalg.inv(info)
    # SEM changes the covariance, while SAR also changes the conditional mean.
    mean_map = multiplier if kind=="SAR" else np.eye(n)
    fitted = mean_map@x@beta
    params = k+1+int(kind!="OLS")
    aic = 2*params-2*ll
    return dict(theta=theta, ll=ll, beta=beta, innovation=e, fitted=fitted, cov=cov,
                response=mean_map, aic=aic, aicc=aic+2*params*(params+1)/(n-params-1))


def impacts(model,w,kind,j):
    """Mean diagonal, mean off-diagonal row sum and mean row sum. Delta-method SEs."""
    s = model["response"]
    derivative = s@w@s if kind=="SAR" else np.zeros_like(s)
    def averages(m):
        direct = np.trace(m)/len(m)
        total = m.sum(1).mean()
        return np.array([direct,total-direct,total])
    gradient = np.zeros((3,len(model["cov"])))
    gradient[:,j] = averages(s)
    if kind=="SAR":
        gradient[:,-1] = model["beta"][j]*averages(derivative)
    variances = np.diag(gradient@model["cov"]@gradient.T)
    return model["beta"][j]*averages(s), np.sqrt(np.maximum(variances,0))


def run():
    d, design, a, rings, meta = inputs()
    x,y = design.to_numpy(float), d[Y].to_numpy()
    baseline,e,h = fit(d,X,True)
    xy = centers(rings)
    distance = np.linalg.norm(xy[:,None]-xy[None,:],axis=2)
    errors = []
    for cutoff in [0,75,150,300]:
        se = spatial_se(x,e,h,distance,cutoff)
        for j,name in enumerate(X):
            beta = baseline.loc[name,"slope"]
            errors.append(dict(term=name, radius_km=cutoff, slope=beta, se=se[j],
                               lower=beta-1.96*se[j],upper=beta+1.96*se[j]))
    results, effects, parameters = [],[],[]
    diag = d[["district_code","district","province",Y]].copy()
    first = weights(a)
    two = ((a+a@a)>0).astype(int)
    np.fill_diagonal(two,0)
    for scheme,w in [("Border", first),("Up to two borders",weights(two))]:
        for name in ["OLS","SEM","SAR"]:
            model = estimate(x,y,w,name)
            innovations = model["innovation"]
            results.append(dict(graph=scheme,model=name,links=int((w>0).sum()/2),
                theta=model["theta"] if name!="OLS" else None,
                theta_se=np.sqrt(model["cov"][-1,-1]) if name!="OLS" else None,
                loglik=model["ll"],aic=model["aic"],aicc=model["aicc"],
                innovation_I=moran(innovations,first),mean_error_I=moran(y-model["fitted"],first)))
            if scheme=="Border":
                diag[name+"_mean"] = model["fitted"]
                diag[name+"_innovation"] = innovations
            for j,term in enumerate(design.columns):
                parameters.append(dict(graph=scheme,model=name,term=term,beta=model["beta"][j],
                                       ml_se=np.sqrt(model["cov"][j,j])))
                if term in X:
                    vals,ses = impacts(model,w,name,j)
                    for label,val,se in zip(["direct","indirect","total"],vals,ses):
                        effects.append(dict(graph=scheme,model=name,term=term,impact=label,
                            estimate=val,ml_se=se,lower=val-1.96*se,upper=val+1.96*se))
    return {name:pd.DataFrame(data) for name,data in [
        ("models",results),("impacts",effects),("coefficients",parameters),
        ("uncertainty",errors),("districts",diag)]},meta


def main():
    from .econometric_report import render
    tables,source = run()
    html = render(tables,source)
    OUT.mkdir(exist_ok=True)
    for name, table in tables.items():
        table.to_csv(OUT/(name+".csv"), index=False)
    info = {k:source[k] for k in ["gold_release","districts_sha256","geo_version","geometry_sha256"]}
    info.update(numpy=np.__version__,pandas=pd.__version__,n=len(tables["districts"]),
                code={p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(BASE.glob("*.py"))})
    (OUT/"run.json").write_text(json.dumps(info,indent=2)+"\n")
    (OUT/"index.html").write_text(html,encoding="utf-8")
    print(tables["models"].round(4).to_string(index=False))
    print(OUT/"index.html")


if __name__=="__main__":
    main()
