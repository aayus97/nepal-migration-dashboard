"""Run from the project root with .venv/bin/python -m research.districts."""
import hashlib
import json
from pathlib import Path
import platform
import numpy as np
import pandas as pd
import plotly
from dashboard_gold import load_gold, DISTRICT

OUT = Path(__file__).resolve().parent / "results"
Y = "household_rate_pct"
LIT, AGE, GAP = "literacy_pct", "age_15_64_pct", "literacy_gap_pp"
X = [LIT, AGE, GAP]
NAMES = {Y: "Household absence (%)", LIT: "Literacy, ages 5+ (%)",
         AGE: "Ages 15–64 (%)", GAP: "Male minus female literacy (pp)"}
SPECS = [
    ("Literacy alone", [LIT], False),
    ("Literacy + age", [LIT, AGE], False),
    ("Literacy + age + gap", X, False),
    ("Within province", X, True),
]


def prepare(frame):
    d = frame.copy()
    d[GAP] = d.male_literacy_pct - d.female_literacy_pct
    if len(d) != 77 or d.district_code.nunique() != 77 or d.province.nunique() != 7:
        raise ValueError("Expected 77 distinct district codes and seven provinces")
    for col, numerator, denominator in [
        (Y, "households_with_absentee_abroad", "total_households"),
        (LIT, "literate_5plus", "population_5plus"),
        (AGE, "population_15_64", "population"),
    ]:
        if not (d[denominator] > 0).all() or not np.allclose(
            d[col], 100 * d[numerator] / d[denominator], atol=1e-6, rtol=0
        ):
            raise ValueError(f"Check numerator and denominator for {col}")
    for col in [Y, LIT, AGE, "male_literacy_pct", "female_literacy_pct"]:
        if not d[col].between(0, 100).all():
            raise ValueError(f"Invalid or missing rate in {col}")
    return d.sort_values("district_code").reset_index(drop=True)


def fit(d, terms, province=False, weighted=False):
    """OLS or household-weighted least squares. Scale is percentage points."""
    design = d[terms].copy()
    design.insert(0, "intercept", 1.0)
    if province:
        design = design.join(pd.get_dummies(d.province, drop_first=True, dtype=float))
    x, y = design.to_numpy(float), d[Y].to_numpy(float)
    w = d.total_households.to_numpy(float) if weighted else np.ones(len(d))
    a = x * np.sqrt(w[:, None])
    b, _, rank, _ = np.linalg.lstsq(a, y * np.sqrt(w), rcond=None)
    if rank != x.shape[1]:
        raise ValueError("Predictors are linearly dependent")
    residual = y - x @ b
    # HC3 uses the residual divided by (1 - leverage) for each district.
    inverse = np.linalg.pinv(a)
    h = np.sum(a * inverse.T, axis=1)
    if np.any(h >= 1 - 1e-10):
        raise ValueError("No residual information for an isolated observation")
    influence = inverse * (np.sqrt(w) * residual / (1 - h))
    se = np.sqrt(np.sum(influence**2, axis=1))
    r2 = 1 - np.sum(w * residual**2) / np.sum(w * (y - np.average(y, weights=w))**2)
    result = pd.DataFrame({"term": design.columns, "slope": b, "hc3_se": se,
                           "lower": b - 1.96*se, "upper": b + 1.96*se, "r2": r2})
    return result.set_index("term").loc[terms], residual, h


def analyze(d):
    v = d[[Y, *X]]
    corr = pd.DataFrame({m: v.corr(method=m)[Y].loc[X] for m in ("pearson", "spearman")})
    models = []
    for name, terms, within in SPECS + [("Household weighted", X, True)]:
        coef, res, leverage = fit(d, terms, within, name == "Household weighted")
        models.append(coef.reset_index().assign(model=name))
        if name == "Within province":
            diagnostics = d[["district_code","district","province",Y,*X]].copy()
            diagnostics["fitted"] = d[Y] - res
            diagnostics["residual_pp"] = res
            diagnostics["leverage"] = leverage
    sensitivity = []
    for unit in ["province", "district"]:
        for label, group in d.groupby(unit):
            others = d.drop(group.index)
            slopes = fit(others, X, True)[0].slope.to_dict()
            sensitivity.append(dict(omit=unit, name=label, retained=len(others), **slopes))
    return {"summary": v.describe().T, "correlations": corr, "models": pd.concat(models, ignore_index=True),
            "omissions": pd.DataFrame(sensitivity), "districts": diagnostics}


def main():
    from .report import render
    raw, _, manifest, release, local = load_gold()
    d = prepare(raw)
    results = analyze(d)
    html = render(d, results, release)
    OUT.mkdir(exist_ok=True)
    for name, frame in results.items():
        frame.to_csv(OUT / (name + ".csv"), index=name in ("summary", "correlations"), index_label="measure")
    meta = {"gold_release": release, "district_sha256": manifest["files"][DISTRICT],
            "source": "local" if local else "bundled", "python": platform.python_version(),
            "numpy": np.__version__, "pandas": pd.__version__, "plotly": plotly.__version__,
            "code_sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                            for p in sorted(OUT.parent.glob("*.py"))}}
    (OUT / "run.json").write_text(json.dumps(meta, indent=2)+"\n")
    (OUT / "index.html").write_text(html, encoding="utf-8")
    print(results["models"].round(3).to_string(index=False))
    print(OUT / "index.html")


if __name__ == "__main__":
    main()
