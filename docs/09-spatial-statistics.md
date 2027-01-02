# Lesson 9 · Are nearby districts similar?

Start in the repository root. The existing project environment contains the map package. Reproduce with nepal-geo-data 0.3.3 and the package versions in run metadata (`research/spatial_results/run.json`).

```sh
.venv/bin/python -m research.spatial
.venv/bin/python -m unittest discover -s tests -p 'test_spatial.py'
```

Open the interactive map (`research/spatial_results/index.html`) offline. It uses the same Gold input as the dashboard and recomputes the earlier equal-district regression. It does not change Streamlit or any Gold files.

## 1. Choose the neighborhood before interpreting outcomes

The analysis identifies an internal border when two polygon rings contain the same nonzero segment in either direction. This is a rook graph for this shared-coordinate file. Under queen adjacency a shared vertex also counts. They yield the same 189 pairs here. Every district has 2–10 neighbors and the graph is connected. Borders outside Nepal are excluded. These are the project’s map boundaries, not a separately certified 2021 boundary edition. A new map with differently sampled borders requires fresh validation. Geographic adjacency cannot stand in for travel times or social networks.

Find Arghakhanchi in borders.csv (`research/spatial_results/borders.csv`) in either column. Its neighbors are Pyuthan, Gulmi, Palpa, Rupandehi, Kapilbastu and Dang. In a binary adjacency matrix A, a 1 means sharing a border. Divide each row by its sum to obtain W. Arghakhanchi gives each neighbor one sixth. The spatial lag W times the vector of district rates is the average next door, 32.29% for Arghakhanchi. It is not a time lag.

## 2. Measure global autocorrelation

Let z equal each district rate minus the district mean, divided by the population standard deviation across districts. The mean is 22.57%, because districts are our observations. A high district beside high neighbors contributes a positive product. Low beside low does too. Opposite signs contribute negative products.

For row-standardized weights, I = sum(z × Wz) / sum(z²). It is also the slope of a regression of the spatial lag of z on z. For binary weights multiply the ratio by n divided by the sum of all weights. The binary analysis gives more influence to districts with more borders. I is not a percentage or a measure of causality.

Shuffle rates over fixed locations 19,999 times. Under unrestricted random labeling the expected I is −1/76. The reported one-sided p tests positive clustering using (1 + simulations at least as large as observed) / 20,000. A value of 0.00005 means no draw reached the observation. It does not mean the null has probability 0.00005. Random labeling assumes geographic exchangeability and does not model different household denominators. The null quantiles in global.csv are reference limits, not confidence intervals for I.

## 3. Ask where the pattern appears

Local I here is z times Wz, using the population variance convention. Its mean equals global I. The first high/low label describes the focal district. The second describes its neighbors' mean. A quadrant is descriptive. For each district hold its value fixed and sample its number of neighbors without replacement from the other 76. The two-sided statistic is distance from the conditional mean −z²/76. We used 199,999 draws for every district after a preliminary run of 19,999 gave a borderline result. The seed and draw counts are in run.json.

Holm adjustment orders the 77 local p-values, multiplies them by successively smaller family sizes and enforces monotonicity. It controls the familywise error rate under valid individual tests. The 5% threshold is exploratory. Check Pyuthan’s adjusted p near 0.054 alongside its neighbors. The cutoff is a convention and simulation introduces noise. No detection is not proof of a spatially random district.

## 4. Check the earlier model

Residual = observed minus fitted absence rate in percentage points. Positive means the model underpredicts. The regression includes literacy, share aged 15–64, the male–female literacy gap and province intercepts. Fitting it constrains residuals within each province. Shuffling the fitted residuals freely would discard these constraints.

For the reference test simulate independent standard Gaussian errors at the fixed design. For a sensitivity check independently flip the signs of observed residuals divided by sqrt(1−leverage), an HC2 wild bootstrap. In both cases project each draw through the regression residual maker, equivalent to adding the draw to the fitted outcome and refitting the model. The Gaussian null assumes constant variance. The second reference allows unequal spread but relies on an approximate independent-error resampling model. The two diagnostics are related.

The remaining clustering questions the independence assumption behind the earlier HC3 intervals. Coefficients remain descriptive. Unmeasured regional conditions, nonlinearity or varying rates across space could all contribute. A residual diagnostic cannot select a causal mechanism or justify a particular spatial regression by itself.

## Further reading

[GeoDa on global autocorrelation](https://geodacenter.github.io/workbook/5a_global_auto/lab5a.html) explains the Moran scatter plot and randomization. [GeoDa on local autocorrelation](https://geodacenter.github.io/workbook/6a_local_auto/lab6a.html) covers conditional inference and cluster maps. Tail definitions and variance conventions may differ across implementations.
