# Lesson 8 · Literacy, age and household absence

Start in the repository root. No database rebuild is needed. The [analysis](../research/districts.py) uses the same verified Gold release as Streamlit. It stops if a rate fails to match its counts. The household, literacy and age denominators are different.

```sh
.venv/bin/python -m research.districts
.venv/bin/python -m unittest discover -s tests -p 'test_research.py'
```

Open the offline HTML report (`research/results/index.html`) in a browser. Use the menu under the scatter plot to switch indicators. For the guided exercises, run `jupyter lab notebooks/01_district_eda.ipynb` with a Python kernel containing pandas, NumPy and Plotly. Work from top to bottom. The report and notebook share the same functions.

## 1. Define the observation and the question

The 77 observations are Nepal’s districts in 2021. The outcome is the percentage of households reporting at least one person absent abroad. Each district counts once in the main analysis. The national household rate instead weights each district proportionally to its household count. Neither measure is an annual departure rate.

Our three predictors are literacy among people aged five or older, the share of residents aged 15–64, and male minus female literacy in percentage points. A larger positive gap means male literacy is higher. Overall literacy and the gap share underlying data. Interpret their conditional slopes carefully. Attainment counts have separate coverage and are excluded.

## 2. Examine the data before modelling

Read summary.csv for the center, spread and extremes. The middle half of districts lies between the first and third quartiles. The national rate need not equal the median. Use correlations.csv to compare Pearson's linear association with Spearman's association between ranks. Neither detects every possible pattern.

## 3. State precisely what is held fixed

For each model, the dependent variable and the predictors are in percentage points. A slope of 0.4 predicts a two-point difference for a five-point predictor contrast. It does not mean a 40% change. The first model gives the unadjusted slope. The second holds age share fixed. The third also holds the literacy gap fixed. The fourth fits an intercept for each province plus common slopes. The final sensitivity model uses the same predictors and household weights.

A common slope pools information across provinces. There is no guarantee that all provinces share the same relationship. The tests independently recover these slopes by subtracting province means. The adjusted result can differ from the raw association because the predictors vary together. Age composition may itself be affected by migration. Treat adjustment as a different descriptive comparison.

## 4. Inspect uncertainty and sensitivity

The model table omits intercepts for readability. R² includes province intercepts where applicable. Ordinary least squares minimizes squared residuals. A residual is the observed rate minus its fitted value. A large leverage value means an unusual combination of predictors. Neither is sufficient reason to discard a district.

The HC3 calculation divides each residual by one minus its leverage before calculating a robust covariance estimate. Reported 95% intervals use a normal approximation and assume independent observations. The data cover the entire observed set of districts. These intervals describe hypothetical model variability, not uncertainty about the arithmetic census totals. Shared local conditions may induce residual dependence. The omission checks describe stability and do not correct spatial dependence.

## 5. Reproduce and critique

- Model coefficients (`research/results/models.csv`) contain slope, HC3 standard error, approximate interval and R².
- Omission checks (`research/results/omissions.csv`) contain 77 district and seven province exclusions.
- District diagnostics (`research/results/districts.csv`) contain fitted values, residuals and leverage for the equal-weight within-province model.
- Run metadata (`research/results/run.json`) records the exact release, input and code hashes and package versions. Rebuilding overwrites the results directory files. Archive a copy before comparing releases.

Before drawing causal conclusions, consider omitted factors such as local labor markets, access to migration networks and urbanization. The 2021 snapshot cannot establish time order or connect an individual’s education with their absence. The model choices were made during exploration. Any follow-up confirmatory analysis should specify its hypotheses and validation design separately.
