select district_code, total_households, households_with_absentee_abroad,
       people_abroad, male_abroad, female_abroad
from {{ source('silver', 'fact_absence_2021') }}
