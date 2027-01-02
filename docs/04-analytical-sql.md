# Lesson 4 · Ask questions of the 2021 census

From the project root, run `.venv/bin/python scripts/practice_sql.py 1`. At the sql> prompt type `schema` to see the columns. End a query with a semicolon. You can enter several lines. Use `hint`, `reset`, `answer` or `quit` on their own lines. To move on, quit and run the command with the next number. Append `--answer` to print a worked example directly.

The checker compares values and order with the [worked queries](../sql/analytical.sql) on this database. It ignores column labels. A match on one snapshot does not prove a query works for every dataset. You can run smaller exploratory queries along the way. A difference from the final target is expected.

## Start with one row

A row in district_migration_2021 describes a district in 2021. A column describes one attribute or measurement. Try this in exercise 1.

```sql
SELECT district, total_households, households_with_absentee_abroad, household_rate_pct
FROM district_migration_2021
WHERE district = 'ARGHAKHANCHI';
```

Check that 20,364 divided by 48,449 gives 42.03% after multiplying by 100. The rate column is already on a 0–100 scale. A household with three absent members contributes one household and three people. Choose your unit before writing SQL.

## 1 · Which districts have the highest rates?

Start with this query. Predict which changes will alter the rows returned.

```sql
SELECT district, province, round(household_rate_pct, 2) AS pct
FROM district_migration_2021
ORDER BY household_rate_pct DESC, district
LIMIT 3;
```

FROM finds the source. SELECT chooses output columns. AS names a result. ORDER BY sorts the full rate from largest to smallest, using district name to break ties. LIMIT keeps the first rows. Change 3 to 10. Dhanusa should appear last at 34.45%. Sorting on a rounded value could create artificial ties.

## 2 · Which districts exceed 30%?

Remove LIMIT. Insert `WHERE household_rate_pct > 30` after FROM and before ORDER BY. A filter tests each row independently. Predict whether the ten previous districts will all qualify. Expect 16 districts. Mahottari is the last at 30.78%. Try changing > to >=. Even if both return the same rows today, consider what happens to a district at exactly 30%.

## 3 · How many people were abroad from each province?

Begin with one row for all of Nepal.

```sql
SELECT count(*) AS districts, sum(people_abroad) AS people
FROM district_migration_2021;
```

You should see 77 and 2,190,592. Now put province first in SELECT, add GROUP BY province after FROM and sort by people descending. The seven groups should sum back to the national counts. Lumbini leads with 420,906 people. Gandaki leads on a different measure, the share of households reporting absence. Counts depend on population size and can include several people per household.

## 4 · Which districts exceed Nepal's rate?

Compute the benchmark first.

```sql
SELECT 100.0 * sum(households_with_absentee_abroad) / sum(total_households)
FROM district_migration_2021;
```

This returns one value, about 23.359828. In exercise 2 replace 30 with the entire query above in parentheses, omitting its inner semicolon. This is a scalar subquery. Use full precision for comparison. Expect 31 districts, ending with Salyan at 23.41%. AVG(household_rate_pct) gives every district equal weight and answers a different question.

## 5 · How far above Nepal?

A common table expression (CTE) gives a query a temporary name using WITH. Name the previous calculation national and the result column national_pct. CROSS JOIN pairs every district with the one benchmark row. Check the benchmark returns one row first, since two rows would double the result. Subtract national_pct from household_rate_pct before rounding. For Arghakhanchi the gap is 18.67 percentage points.

## 6 · Which district leads each province?

GROUP BY condenses rows. A window calculation keeps each row and adds information about its peers. Try this first.

```sql
SELECT province, district, household_rate_pct,
       rank() OVER (PARTITION BY province ORDER BY household_rate_pct DESC) AS position
FROM district_migration_2021
ORDER BY province, position;
```

Watch the rank restart at each province. Use QUALIFY to keep rank 1, and return only province, district and the rounded rate. Order by province, then district. Expect seven rows today. If two districts tied for first, RANK would preserve both. LIMIT 7 on the national ranking would answer a different question.
