-- 1. Look up the two values behind one percentage.
SELECT district, households_with_absentee_abroad, total_households,
       round(household_rate_pct, 2) AS pct
FROM district_migration_2021
WHERE district = 'ARGHAKHANCHI';

-- 2. Change the grain from one row per district to one row per province.
SELECT province, count(*) AS districts,
       round(100.0 * sum(households_with_absentee_abroad) / sum(total_households), 2) AS pct
FROM district_migration_2021
GROUP BY province
ORDER BY pct DESC;

-- 3. How much does the choice of weighting matter?
SELECT round(avg(household_rate_pct), 2) AS equal_district_weight,
       round(100.0 * sum(households_with_absentee_abroad) / sum(total_households), 2)
           AS equal_household_weight
FROM district_migration_2021;
