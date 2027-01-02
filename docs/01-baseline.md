# Lesson 1 · Can we trust the district map?

Start with the question behind one tooltip. In 2021, what percentage of households in Arghakhanchi reported at least one member absent abroad?

## 1. Decide what counts once

A household with three members abroad contributes **one household** to the numerator and **three people** to the absent population. Only the first count answers our question.

Find ARGHAKHANCHI in [Table 17](../data/raw/census_table17_absent_households.csv). Its district total has 48,449 households, 20,364 households reporting absence and 29,934 people abroad. Divide 20,364 by 48,449 and multiply by 100. You should get **42.03%**. Compare that with the first record in the [district CSV](../data/processed/district_migration_2021.csv). The CSV keeps extra decimal places so we can round only when displaying the result.

## 2. Decide what one row represents

Data engineers call this the **grain**. Table 17 lists the same households at several geographic levels. Adding a district total to its municipalities counts those households twice. The [preparation script](../scripts/prepare_district_migration.py) selects rows with positive province and district codes and a zero local code (`gapa`). That gives one row per district. The all-zero row is Nepal's total, which we can use as a separate check.

## 3. Choose who gets equal weight

Imagine two districts. One has 1 of 2 households reporting absence, the other has 0 of 98. Averaging 50% and 0% gives 25%. Counting households gives 1 out of 100, or 1%. Both calculations are meaningful, but they answer different questions.

| Question | Calculation on the 77 rows | Result |
| --- | --- | --- |
| What is the average district percentage? | Sum district percentages and divide by 77 | 22.57% |
| What share of Nepal's households reported absence? | 100 × 1,555,961 ÷ 6,660,841 | 23.36% |

The dashboard already uses the second calculation for Nepal. This census snapshot cannot tell us how many people left in 2021.

## 4. Try to break the check

From the project root, run these commands with Python 3.9 or newer. Both use only the standard library.

```sh
python3 scripts/validate_baseline.py
python3 -m unittest discover -s tests -p 'test_baseline.py' -v
```

The [validator](../scripts/validate_baseline.py) checks each district's five counts against Table 17, recalculates percentages within 0.0001 percentage points, and checks national totals. It also checks the separate remittance series for duplicate years, gaps in 1993–2025 and values outside the expected range for this snapshot.

**Predict before reading the [tests](../tests/test_baseline.py).** Swap the names of Arghakhanchi and Pyuthan while leaving their numbers in place. Does the national percentage change? Would the map still be right?

The sum stays the same, so a national check alone passes. Matching each province and district to its raw counts catches the swap. The tests make this change in a temporary copy. A passing test means the validator rejected the bad input as expected.

## 5. Understand what a pass proves

Open `data/quality_reports/baseline_validation.json` after running the validator. It records the latest result. A failed check exits with code 1 so an automated job can stop. Each SHA-256 value in a passing report identifies the file contents. Even a line-ending change can change that value.

These checks establish consistency with the local snapshot. They cannot verify where the files were downloaded or whether the World Bank has revised a value. The next lesson is to record the original source, file fingerprint and known acquisition details. Keep an unknown download date explicit. The census year and the time we ran validation are different facts.
