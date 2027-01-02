# Lesson 10 · Where does geography enter the equation?

Open the interactive comparison (`research/econometric_results/index.html`) and [the notebook](../notebooks/03_spatial_econometrics.ipynb). The new analysis is local and separate from the dashboard. From the repository root run the following commands.

```sh
.venv/bin/python -m research.econometrics
.venv/bin/python -m unittest discover -s tests -p 'test_econometrics.py'
jupyter lab notebooks/03_spatial_econometrics.ipynb
```

The command checks the Gold and boundary fingerprints against lesson 9 and rebuilds the tables. If inputs change, review the source first, then regenerate lessons 8 and 9 with the same environment before rerunning this lesson. The notebook independently uses their saved exports.

## 1. Start with a district and a question

Arghakhanchi reports 42.03% household absence. OLS fits 33.53%. Its residual is +8.50 percentage points. If neighboring errors also tend to be positive, perhaps the model missed a regional feature. Alternatively, outcomes could be linked through networks. A map alone cannot distinguish these stories.

Every fit gives equal weight to the same 77 districts, with literacy among residents aged 5+, share aged 15–64, male minus female literacy and seven province intercepts. The district outcome is a household percentage. The 77 observations cannot establish an individual's migration history.

## 2. Keep OLS and change uncertainty

HC3 estimates uncertainty using leverage-adjusted residuals uᵢ/(1−hᵢ). The spatial HAC sensitivity uses the same adjustment and adds covariance terms between district pairs. In matrix form use U K Uᵀ, where U is the pseudoinverse of X with column i multiplied by that adjusted residual. K is identity for the HC3 baseline. For distances d below radius R, the spatial entry is (1−d/R)⁴(1+4d/R). It vanishes beyond R. This compact Wendland taper gives nearby pairs more weight.

The 75, 150 and 300 km radii are illustrative. District centers are polygon area centroids on an approximate equirectangular plane centered at 28° N, 84° E. Distances omit terrain and settlement patterns. With just 77 observations and province controls, these normal-approximation intervals are sensitivity checks. They do not measure census sampling error. See [Cameron and Miller on spatial HAC](https://cameron.econ.ucdavis.edu/research/Cameron_Miller_Spatial_April_2025.pdf).

## 3. Put dependence in the model

W averages neighbors. The primary graph uses shared borders. The alternative gives equal weight to every district one or two borders away, without self-links.

- OLS fits y = Xβ + ε.
- SEM fits y = Xβ + u where u = λWu + ε. Only the disturbance has spatial feedback.
- SAR fits y = ρWy + Xβ + ε. The neighboring outcomes are simultaneous, so adding Wy as an ordinary OLS predictor risks endogeneity.

For B = I − tW, SEM regresses By on BX. SAR regresses By on X. At each candidate t, estimate β using least squares and variance using the mean squared innovation. The Gaussian log likelihood is log|det B| − n/2 × [1 + log(2π × variance)]. Search within the stable interval (−1,1) using a grid then refine the best bracket. This is a transparent NumPy implementation for small data. See the PySAL lessons on [spatial errors](https://pysal.org/spreg/notebooks/15_ML_estimation_spatial_error.html) and [spatial lags](https://pysal.org/spreg/notebooks/13_ML_estimation_spatial_lag.html).

## 4. Compare the outputs

- models.csv (`research/econometric_results/models.csv`) gives likelihood and fit. AIC = 2k − 2 log likelihood. The conventional small-sample correction adds 2k(k+1)/(n−k−1), with k counting all slopes, province intercepts, variance and any spatial parameter. Treat AICc as a comparison heuristic in this spatial setting. It cannot identify the mechanism. Innovation I and mean error I always use the original border graph and are descriptive diagnostics without fitted-model p-values.
- coefficients.csv (`research/econometric_results/coefficients.csv`) reports raw parameters. Gaussian ML standard errors use inverse observed information after profiling out variance. They assume independent, constant-variance Gaussian innovations and a correctly specified model. uncertainty.csv (`research/econometric_results/uncertainty.csv`) separately reports OLS HC3 and spatial HAC checks.
- impacts.csv (`research/econometric_results/impacts.csv`) uses the SAR response matrix (I−ρW)⁻¹βⱼ. Its mean diagonal is the average direct response. Average row sum minus direct is the indirect response. Total is βⱼ/(1−ρ) because W rows sum to one. For OLS and SEM the indirect term is structurally zero. The intervals use the delta method and a 1.96 multiplier under the fitted Gaussian model.
- districts.csv (`research/econometric_results/districts.csv`) distinguishes the model mean from the filtered innovation. For SEM, the mean error can remain highly clustered by design. For SAR, the fitted mean solves the simultaneous equations using predictors only. All diagnostics are in sample.

## 5. Evaluate the limits

These linear models approximate bounded percentages. They assume common slopes, a fixed network and exogenous predictors. Household denominators vary, and the earlier adjustments for unequal variance do not transfer automatically to Gaussian spatial likelihoods. The census cannot establish temporal order. Plausible common causes include terrain, urbanization and labor-market access. The map package has not been independently certified as a historical boundary edition. Compare both graph definitions and avoid interpreting a fitted indirect response as evidence of actual transmission.
