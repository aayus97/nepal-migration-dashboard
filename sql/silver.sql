-- Step 1. Retain one geographic level. Names and counts come from Bronze.
CREATE TEMP TABLE districts AS
SELECT prov AS province_code, dist AS district_code, trim(dname) AS district,
       TotHhld AS total_households, absntHhld AS households_with_absentee_abroad,
       total AS people_abroad, male AS male_abroad, female AS female_abroad
FROM census
WHERE prov > 0 AND dist > 0 AND gapa = 0;

-- Step 2. Preserve the census spelling alongside the dashboard's map key.
CREATE TABLE dim_district_2021 (
    district_code INTEGER PRIMARY KEY CHECK (district_code BETWEEN 1 AND 77),
    province_code INTEGER NOT NULL,
    province VARCHAR NOT NULL,
    district VARCHAR NOT NULL,
    map_key VARCHAR UNIQUE NOT NULL,
    UNIQUE (province, district)
);

INSERT INTO dim_district_2021
SELECT district_code, province_code, province, district,
       CASE district
           WHEN 'CHITAWAN' THEN 'CHITWAN'
           WHEN 'KAPILBASTU' THEN 'KAPILVASTU'
           WHEN 'TERHATHUM' THEN 'TEHRATHUM'
           WHEN 'RUKUM (EAST)' THEN 'RUKUM EAST'
           WHEN 'RUKUM (WEST)' THEN 'RUKUM WEST'
           WHEN 'NAWALPARASI (BARDAGHAT SUSTA EAST)' THEN 'NAWALPARASI EAST'
           WHEN 'NAWALPARASI (BARDAGHAT SUSTA WEST)' THEN 'NAWALPARASI WEST'
           ELSE district
       END
FROM districts LEFT JOIN provinces USING (province_code);

-- Step 3. Keep counts as whole numbers, linked to the district they describe.
CREATE TABLE fact_absence_2021 (
    district_code INTEGER PRIMARY KEY REFERENCES dim_district_2021(district_code),
    total_households BIGINT NOT NULL CHECK (total_households > 0),
    households_with_absentee_abroad BIGINT NOT NULL
        CHECK (households_with_absentee_abroad BETWEEN 0 AND total_households),
    people_abroad BIGINT NOT NULL,
    male_abroad BIGINT NOT NULL CHECK (male_abroad >= 0),
    female_abroad BIGINT NOT NULL CHECK (female_abroad >= 0),
    CHECK (male_abroad + female_abroad = people_abroad)
);

INSERT INTO fact_absence_2021
SELECT district_code, total_households, households_with_absentee_abroad,
       people_abroad, male_abroad, female_abroad
FROM districts;

-- Step 4. Save the calculation as a query. Round only for display.
CREATE VIEW district_migration_2021 AS
SELECT d.district, d.province, f.* EXCLUDE (district_code),
       100.0 * households_with_absentee_abroad / total_households AS household_rate_pct
FROM fact_absence_2021 f JOIN dim_district_2021 d USING (district_code);
