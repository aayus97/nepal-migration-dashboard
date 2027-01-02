with rates as (
    select g.*, f.* exclude (district_code),
           100.0 * households_with_absentee_abroad / total_households as household_rate_pct
    from {{ ref('stg_census_2021_absence') }} f
    join {{ ref('dim_geography') }} g using (district_code)
)
select *,
       rank() over (partition by province order by household_rate_pct desc) as province_rank,
       household_rate_pct - 100.0 * sum(households_with_absentee_abroad) over ()
                                  / sum(total_households) over () as gap_vs_nepal_pp
from rates
