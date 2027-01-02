-- 1. Sort by the original rate before rounding for display.
SELECT district, province, round(household_rate_pct, 2) AS pct
FROM district_migration_2021
ORDER BY household_rate_pct DESC, district
LIMIT 10;

-- 2. A threshold can return any number of districts.
SELECT district, province, round(household_rate_pct, 2) AS pct
FROM district_migration_2021
WHERE household_rate_pct > 30
ORDER BY household_rate_pct DESC, district;

-- 3. One group produces one row. Count districts and sum people.
SELECT province, count(*) AS districts, sum(people_abroad) AS people
FROM district_migration_2021
GROUP BY province
ORDER BY people DESC, province;

-- 4. Run the inner SELECT alone first. It returns one number for Nepal.
SELECT district, province, round(household_rate_pct, 2) AS pct
FROM district_migration_2021
WHERE household_rate_pct > (
    SELECT 100.0 * sum(households_with_absentee_abroad) / sum(total_households)
    FROM district_migration_2021
)
ORDER BY household_rate_pct DESC, district;

-- 5. A named intermediate query (CTE) lets us reuse the benchmark.
WITH national AS (
    SELECT 100.0 * sum(households_with_absentee_abroad) / sum(total_households) AS national_pct
    FROM district_migration_2021
)
SELECT district, round(household_rate_pct - national_pct, 2) AS gap_pp
FROM district_migration_2021 CROSS JOIN national
WHERE household_rate_pct > national_pct
ORDER BY household_rate_pct DESC, district;

-- 6. Rank within each province. Keep all tied leaders.
SELECT province, district, round(household_rate_pct, 2) AS pct
FROM district_migration_2021
QUALIFY rank() OVER (PARTITION BY province ORDER BY household_rate_pct DESC) = 1
ORDER BY province, district;
