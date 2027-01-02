-- Matching national totals alone would miss counts assigned to the wrong province.
with pooled as (
    select province_code, province, count(*) as districts,
           sum(total_households) as total_households,
           sum(households_with_absentee_abroad) as households_with_absentee_abroad,
           sum(people_abroad) as people_abroad, sum(male_abroad) as male_abroad,
           sum(female_abroad) as female_abroad
    from {{ source('silver','fact_absence_2021') }}
    join {{ source('silver','dim_district_2021') }} using (district_code)
    group by province_code, province
)
select * from pooled
except
select province_code, province, districts, total_households, households_with_absentee_abroad,
       people_abroad, male_abroad, female_abroad
from {{ ref('mart_province_absence_2021') }}
