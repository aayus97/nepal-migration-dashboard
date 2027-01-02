# Data dictionary and provenance

## Input contracts

| Input | Unit retained | Source and coverage |
| --- | --- | --- |
| raw/census_table17_absent_households.csv | District totals and national check | [NSO household 17](https://censusresults.nsonepal.gov.np/downloads/census-dataset), 2021. Original download time unknown. |
| raw/Indv01_PopulationBySex.csv | District | Resident population by sex |
| raw/Indv04_PopulationByFiveYear.csv | District × age band | Twenty disjoint bands excluding the aggregate |
| raw/Indv17_PopulationByLiteracyStatus.csv | District × sex category | People aged 5+, total and two sex categories |
| raw/Indv18_PopulationByEduLevel.csv | District | Attainment counts for the reported universe |
| processed/district_migration_2021.csv | District | Independent local regression fixture derived from household 17 |
| processed/nepal_remittances_pct_gdp.csv | Calendar year | [World Bank BX.TRF.PWKR.DT.GD.ZS](https://data.worldbank.org/indicator/BX.TRF.PWKR.DT.GD.ZS?locations=NP), 1993–2025 snapshot. Original fetch time unknown. |

[Individual source registry](individual_sources.json) records exact URLs, acquisition times and hashes. [Boundary fingerprint](boundaries.json) describes the ordered polygon rings from nepal-geo-data 0.3.3. Historical boundary correspondence needs independent confirmation. Preserve CSV bytes when copying. The pre-existing raw/census_individual_table01_population.csv actually describes housing ownership and is excluded.

## Gold fields

The [district analysis table](dashboard_gold/district_analysis_2021.csv) has one record per district. Codes are specific to the 2021 geography.

| Column or group | Meaning |
| --- | --- |
| district_code, province_code | Census identifiers |
| district, province, map_key | Census district, current province label and normalized boundary key |
| total_households, households_with_absentee_abroad | All Table 17 households and the subset with at least one member absent abroad |
| people_abroad, male_abroad, female_abroad | Absent individuals and the sex breakdown |
| household_rate_pct | 100 × reporting households / total households |
| province_rank | Descending unrounded rate within province, ties share rank |
| gap_vs_nepal_pp | District rate minus pooled national household rate in percentage points |
| population, male_population, female_population | Individual 01 counts |
| population_0_14, population_15_64, population_65plus | Mutually exclusive age counts |
| age_15_64_pct | 100 × population aged 15–64 / total population |
| population_5plus, literate_5plus | People aged 5+ including unstated literacy status, and those able to read and write |
| literacy_pct, male_literacy_pct, female_literacy_pct | Percentages using each corresponding age-eligible population |
| attainment_total, graduate_count, postgraduate_count | Individual 18 reported total and two completed-level counts |

The [province table](dashboard_gold/province_absence_2021.csv) pools counts across each province and adds districts, the number of contributing districts. The [eight-column export](dashboard_gold/district_migration_2021.csv) preserves the original dashboard schema. The [manifest](dashboard_gold/manifest.json) ties exports to source fingerprints.

## Interpretation and updates

Household 17 reports 6,660,841 households and individual 01 reports 6,666,937. Absence uses the former. Literacy and attainment totals are 26,725,295 and 20,408,124. Keep their universes separate until the differences are explained. A census absence count is a snapshot. It cannot measure annual departures.

Run `make sources` to download the four individual tables into the ignored local cache and verify their hashes. Existing files are checked without downloading or overwriting them. A deliberate source revision requires reviewing definitions, the registry, expected totals, downstream comparisons and bundled exports together. The optional World Bank downloader replaces the processed CSV after validation. Review its diff and record the extraction date when updating. Confirm source redistribution terms before republishing.
