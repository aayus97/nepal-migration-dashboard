"""Predict missing 2021 outcomes on a known graph. Run python -m research.cross_validation."""
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

from .districts import X, Y
from .econometrics import inputs
from .spatial import weights

OUT = Path(__file__).resolve().parent / "cv_results"
SEED, REPEATS = 202107, 20
RANDOM, REGION, BUFFER = "Random", "Province", "Province + buffer"


def folds(d, a, repeats=REPEATS, seed=SEED):
    """Each repeat holds out every district once. Match the seven province sizes."""
    groups = [(p, np.flatnonzero(d.province.to_numpy() == p)) for p in sorted(d.province.unique())]
    rng = np.random.default_rng(seed)
    n = len(d)
    cuts = np.cumsum([len(g) for _, g in groups])[:-1]
    for repeat in range(1,repeats+1):
        for k, test in enumerate(np.split(rng.permutation(n),cuts),1):
            yield RANDOM,repeat,str(k),np.setdiff1d(np.arange(n),test),np.sort(test)
    for p,test in groups:
        train = np.setdiff1d(np.arange(n),test)
        yield REGION,1,p,train,test
        yield BUFFER,1,p,train[~a[train][:,test].any(axis=1)],test


def spatial_fit(x, observed, train, w, kind):
    """Exact marginal Gaussian ML on observed outcomes, conditional mean for all missing.

    For B=I-tW, the innovation is B_o y_o + B_m y_m - D beta.
    Least squares over [beta, y_m] minimizes its squared norm. Integrating y_m
    adds -0.5 log det(B_m' B_m) to the log likelihood. No missing y is an input.
    """
    if kind not in ("SAR","SEM"):
        raise ValueError("Expected SEM or SAR")
    n, k = x.shape
    missing = np.setdiff1d(np.arange(n),train)
    eye = np.eye(n)
    def trial(t):
        b = eye-t*w
        bm = b[:,missing]
        design = b@x if kind=="SEM" else x
        target = b[:,train]@observed
        mat = np.column_stack((design,-bm))
        coef,_,rank,_ = np.linalg.lstsq(mat,target,rcond=None)
        if rank != mat.shape[1]:
            raise ValueError("Unidentified fold")
        e = target-mat@coef
        logdet = np.linalg.slogdet(b)[1] - np.log(np.diag(np.linalg.cholesky(bm.T@bm))).sum()
        score = logdet - len(train)/2*np.log(e@e/len(train))
        return score,coef

    grid = np.linspace(-.999,.999,41)
    i = int(np.argmax([trial(t)[0] for t in grid]))
    lo,hi = grid[max(0,i-1)],grid[min(len(grid)-1,i+1)]
    for _ in range(32):
        step = .38196601125*(hi-lo)
        if trial(lo+step)[0] < trial(hi-step)[0]:
            lo += step
        else:
            hi -= step
    t = (hi+lo)/2
    if abs(t)>.99899:
        raise ValueError("Review spatial parameter at search boundary")
    _, coef = trial(t)
    return t,coef[:k],missing,coef[k:]


def predict(x, y_train, train, test, w):
    """Only training outcomes enter here. Covariates and borders are known everywhere."""
    if len(train)!=len(y_train) or len(set(train))!=len(train) or np.intersect1d(train,test).size:
        raise ValueError("Invalid split")
    beta,_,rank,_ = np.linalg.lstsq(x[train],y_train,rcond=None)
    if rank!=x.shape[1]:
        raise ValueError("Singular training design")
    predictions = {"Mean": (np.full(len(test),y_train.mean()),None),
                   "OLS": (x[test]@beta,None)}
    for name in ["SEM","SAR"]:
        theta,_,missing,means = spatial_fit(x,y_train,train,w,name)
        predictions[name] = (means[np.searchsorted(missing,test)],theta)
    return predictions


def score(frame, keys):
    residual = frame.predicted - frame.observed
    grouped = frame.assign(ae=residual.abs(),sq=residual**2,bias=residual).groupby(keys,sort=False)
    result = grouped.agg(n_predictions=("ae","size"),mae=("ae","mean"),mse=("sq","mean"),
                         bias=("bias","mean")).reset_index()
    result["rmse"] = np.sqrt(result.pop("mse"))
    return result


def evaluate(d,a,repeats=REPEATS,seed=SEED):
    x = np.column_stack([np.ones(len(d)),d[X].to_numpy(float)])
    y = d[Y].to_numpy(float)
    w = weights(a)
    records, members = [], []
    for scheme,repeat,fold,train,test in folds(d,a,repeats,seed):
        predicted = predict(x,y[train],train,test,w)
        excluded = np.setdiff1d(np.arange(len(d)),np.r_[train,test])
        members.append(dict(scheme=scheme,repeat=repeat,fold=fold,n_train=len(train),
                            n_test=len(test),n_buffer=len(excluded),
                            buffer_codes=" ".join(map(str,d.district_code.iloc[excluded]))))
        for model,(values,t) in predicted.items():
            for i,est in zip(test,values):
                records.append((scheme,repeat,fold,model,d.district_code.iat[i],d.district.iat[i],
                                d.province.iat[i],y[i],est,est-y[i],t))
    detail = pd.DataFrame(records, columns=["scheme","repeat","fold","model","district_code",
                                           "district","province","observed","predicted","error_pp","theta"])
    if not np.isfinite(detail.predicted).all() or detail.duplicated(["scheme","repeat","model","district_code"]).any():
        raise ValueError("Invalid predictions")
    by_repeat = score(detail, ["scheme","repeat","model"])
    if not by_repeat.n_predictions.eq(len(d)).all():
        raise ValueError("Incomplete district coverage")
    bounded = score(detail.assign(predicted=detail.predicted.clip(0,100)),["scheme","model"])
    bounded["outside_range"] = (~detail.predicted.between(0,100)).groupby(
        [detail.scheme,detail.model],sort=False).sum().to_numpy()
    return {"bounded_scores":bounded,"predictions":detail,"splits":pd.DataFrame(members),
            "scores":score(detail,["scheme","model"]),"repeats":by_repeat,
            "folds":score(detail,["scheme","repeat","fold","model"])}


def main():
    from .cv_report import render
    d,_,a,rings,meta = inputs()
    outputs = evaluate(d,a)
    html = render(outputs,d,rings,meta["gold_release"])
    OUT.mkdir(exist_ok=True)
    for name,frame in outputs.items():
        frame.to_csv(OUT/(name+".csv"),index=False)
    info = {k:meta[k] for k in ["gold_release","districts_sha256","geometry_sha256","geo_version"]}
    info.update(seed=SEED,random_repeats=REPEATS,predictors=X,intercept="common",
                numpy=np.__version__,pandas=pd.__version__,
                code={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(OUT.parent.glob("*.py"))})
    (OUT/"run.json").write_text(json.dumps(info,indent=2)+"\n")
    (OUT/"index.html").write_text(html,encoding="utf-8")
    print(outputs["scores"].round(3).to_string(index=False))
    print(OUT/"index.html")


if __name__=="__main__":
    main()
