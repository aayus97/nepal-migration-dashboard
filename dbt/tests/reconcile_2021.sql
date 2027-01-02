-- A singular dbt test fails if this query returns any rows.
{% for level, n in [('district', 77), ('province', 7)] %}
select '{{ level }}' as failed_level
from {{ ref('mart_' ~ level ~ '_absence_2021') }}
having count(*) <> {{ n }} or count(distinct province) <> 7
    or sum(total_households) <> 6660841
    or sum(households_with_absentee_abroad) <> 1555961
    or sum(people_abroad) <> 2190592
    or sum(male_abroad) <> 1799675 or sum(female_abroad) <> 390917
    or count(*) filter (where total_households > 0
        and households_with_absentee_abroad between 0 and total_households
        and male_abroad + female_abroad = people_abroad
        and abs(household_rate_pct - 100.0 * households_with_absentee_abroad / total_households) < 0.0001
    ) <> {{ n }}
{% if not loop.last %} union all {% endif %}
{% endfor %}
