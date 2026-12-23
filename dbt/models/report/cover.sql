-- Months of cover, January to November of both years, so that the years compare.
-- Small provinces are one group and "2" means 2 or more conditions: no group is small enough to point at a person.
select *, region || age_band || conditions as group_key from (
select year, {{ region() }} as region, age_band, {{ condition_group() }} as conditions, count(*) as member_months, count(distinct member_no) as members
from {{ ref('member_months') }} where month(month) <= 11 group by all
)
