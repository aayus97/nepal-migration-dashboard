-- Summarize each multi-row source BEFORE joining to household counts.
with ages as (
    select district_code,
           sum(population) filter (where category between 1 and 3) as population_0_14,
           sum(population) filter (where category between 4 and 13) as population_15_64,
           sum(population) filter (where category between 14 and 20) as population_65plus
    from {{ source('silver','age_2021') }} group by district_code
), literacy as (
    select district_code,
           max(population_5plus) filter (where category=0) as population_5plus,
           max(literate) filter (where category=0) as literate_5plus,
           max(100.0*literate/population_5plus) filter (where category=1) as male_literacy_pct,
           max(100.0*literate/population_5plus) filter (where category=2) as female_literacy_pct
    from {{ source('silver','literacy_2021') }} group by district_code
)
select d.*, p.population, p.male_population, p.female_population,
       a.population_0_14, a.population_15_64, a.population_65plus,
       100.0*a.population_15_64/p.population as age_15_64_pct,
       l.population_5plus, l.literate_5plus,
       100.0*l.literate_5plus/l.population_5plus as literacy_pct,
       l.male_literacy_pct, l.female_literacy_pct,
       e.attainment_total, e.g_graduat as graduate_count, e.h_pgraduat as postgraduate_count
from {{ ref('mart_district_absence_2021') }} d
join {{ source('silver','population_2021') }} p using(district_code)
join ages a using(district_code)
join literacy l using(district_code)
join {{ source('silver','attainment_2021') }} e using(district_code)
