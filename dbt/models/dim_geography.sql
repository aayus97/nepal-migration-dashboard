select district_code, province_code, province, district, map_key
from {{ source('silver', 'dim_district_2021') }}
