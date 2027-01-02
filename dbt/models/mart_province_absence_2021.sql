select province_code, province, count(*) as districts,
       sum(total_households) as total_households,
       sum(households_with_absentee_abroad) as households_with_absentee_abroad,
       sum(people_abroad) as people_abroad,
       sum(male_abroad) as male_abroad, sum(female_abroad) as female_abroad,
       100.0 * sum(households_with_absentee_abroad) / sum(total_households) as household_rate_pct
from {{ ref('mart_district_absence_2021') }}
group by province_code, province
