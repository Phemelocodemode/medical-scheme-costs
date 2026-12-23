-- at_old_price: the same claims at the average price of 2025, so that a report can split price from use.
with k as (
    select m.year, {{ region('m.province') }} as region, m.age_band, {{ condition_group('m.') }} as conditions, c.kind, count(*) as claims, sum(c.amount) as amount
    from {{ ref('stg_claims') }} c join {{ ref('member_months') }} m using (member_no, month)
    where month(c.month) <= 11 group by all
)
select *, claims * (sum(amount) filter (year = 2025) over (partition by kind) / sum(claims) filter (year = 2025) over (partition by kind)) as at_old_price,
    region || age_band || conditions as group_key
from k
