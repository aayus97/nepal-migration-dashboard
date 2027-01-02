select d.district_code
from {{ ref('mart_district_absence_2021') }} d
where abs(d.gap_vs_nepal_pp - (d.household_rate_pct - 100.0 * 1555961 / 6660841)) > 0.000001
   or d.province_rank is null
   or d.province_rank <> 1 + (
       select count(*) from {{ ref('mart_district_absence_2021') }} other
       where other.province = d.province and other.household_rate_pct > d.household_rate_pct
   )
