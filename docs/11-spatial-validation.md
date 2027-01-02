# Lesson 11 · Test predictions where outcomes are hidden

Start with the interactive report (`research/cv_results/index.html`), then follow the [notebook](../notebooks/04_spatial_validation.ipynb). From the root run these commands to refresh the results and verify the implementation.

```sh
.venv/bin/python -m research.cross_validation
.venv/bin/python -m unittest discover -s tests -p 'test_cross_validation.py'
jupyter lab notebooks/04_spatial_validation.ipynb
```

## 1. Decide what will be known

This is interpolation over Nepal's fixed 77-district network in 2021. The border graph and literacy, share aged 15–64 and male minus female literacy are available everywhere. Only the household absence rate is hidden. The code verifies the current Gold release and the pinned boundary fingerprint from lesson 10 and the same immediate-border geography. Input validation checks census consistency, but predictors exclude all outcomes, absence counts, ranks, national gaps and earlier fitted values.

All four methods use only observed training rates. Mean uses the average district rate. OLS, SEM and SAR use the three predictors and one common intercept. The earlier province intercepts cannot be estimated for an unseen province, so we remove them for every scheme. The results apply to these refitted specifications. They do not evaluate the old full-sample coefficients.

## 2. Change where information is missing

- Random uses 20 seeded repetitions of seven disjoint folds with the same sizes as the seven provinces. It approximates gaps among known districts.
- Province tests a whole province once and learns from the six others.
- Province + buffer additionally withholds every external district sharing a border with that province. The buffer is neither training nor test data. Longer paths remain in the known graph. Training data become both more distant and less plentiful.

A randomly selected district may be surrounded by training outcomes. This is appropriate if those outcomes will really be available. Such a split can be optimistic for a new region. See [Roberts et al. on choosing validation blocks](https://uni-freiburg.de/enr-biometry/wp-content/uploads/sites/386/Roberts_et_al-2017-Ecography.pdf).

## 3. Refit without exposing the answers

[The implementation](../research/cross_validation.py) passes only y_train into prediction. It estimates each spatial parameter anew. Computing Wy once from all 77 outcomes would expose the test rates. Dropping hidden nodes and renormalizing would instead change the network.

For a fixed parameter t, let B = I − tW, with columns split between observed O and missing M. Set D = BX for SEM or X for SAR. Gaussian innovations equal B_O y_O + B_M y_M − Dβ. Least squares on [D, −B_M] against B_O y_O simultaneously finds β and the conditional mean for missing outcomes. The marginal log likelihood integrates missing outcomes out. Up to constants its profiled value is

    log|det B| − ½ log det(B_MᵀB_M) − n_O/2 × log(SSE/n_O).

The second determinant matters. Without it the procedure treats filled-in outcomes as observations. The search checks a grid inside (−1,1), then refines the best bracket. The [tests](../tests/test_cross_validation.py) independently reconstruct the conditional predictions from covariance blocks and check the fitted likelihood locally. This is a Gaussian model on percentages, so raw fitted values can fall outside the valid range.

## 4. Read the scorecard

Signed error is prediction minus observation. MAE averages its absolute size. RMSE takes the square root after averaging squared errors. Bias averages the signed errors. All use percentage points. The main comparison pools test rows, giving every district equal weight. It does not give provinces equal weight. The pooled RMSE is not the mean of fold RMSEs.

Use scores (`research/cv_results/scores.csv`) for overall errors, folds (`research/cv_results/folds.csv`) for geographic variation, repeats (`research/cv_results/repeats.csv`) for random split variability and predictions (`research/cv_results/predictions.csv`) for every district. Splits (`research/cv_results/splits.csv`) lists buffer district codes. Subtract the test codes and buffer codes from the universe to recover training membership. Bounded scores (`research/cv_results/bounded_scores.csv`) clip predictions after fitting. Run metadata (`research/cv_results/run.json`) pins the data, code, packages and random seed.

## 5. Interpret the comparison

Switch the report to Gandaki and SEM, then toggle the buffer. The same 11 districts score differently because nine nearby outcomes are withheld. Repeat for Karnali. Evaluate against the training mean even when a sophisticated model won the in-sample comparison. Seven overlapping training sets are not independent replications. No winner is guaranteed on a new region or year. Model families were explored using this census earlier, so this is internal validation. Reserve independent data for confirmation and use nested spatial folds if tuning predictors or weights in future.
