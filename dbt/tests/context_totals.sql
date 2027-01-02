-- Protect against repeated household counts and incompatible person denominators.
select count(*) as rows_found from {{ ref('mart_district_context_2021') }}
having count(*)<>77 or sum(total_households)<>6660841 or sum(households_with_absentee_abroad)<>1555961
    or sum(population)<>29164578 or sum(male_population)<>14253551 or sum(female_population)<>14911027
    or sum(population_5plus)<>26725295 or sum(literate_5plus)<>20377980
    or sum(attainment_total)<>20408124 or sum(graduate_count)<>930176 or sum(postgraduate_count)<>441585
    or count(*) filter(where population=population_0_14+population_15_64+population_65plus
        and population=male_population+female_population
        and population_5plus between literate_5plus and population
        and literacy_pct between 0 and 100 and male_literacy_pct between 0 and 100
        and female_literacy_pct between 0 and 100 and age_15_64_pct between 0 and 100
        and abs(literacy_pct-100.0*literate_5plus/population_5plus)<0.000001)<>77
