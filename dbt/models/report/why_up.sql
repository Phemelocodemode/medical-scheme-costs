-- Why does a member cost more in 2026? The rise splits into three parts that add up exactly:
--   people   the members got older or sicker (same care for each group, new mix of groups)
--   use      each group used more care (at the old prices)
--   price    the same care costs more
with w as (select year, region, age_band, conditions, member_months, member_months / sum(member_months) over (partition by year) as share from {{ ref('cover') }}),
price as (select year, kind, sum(amount) / sum(claims) as price from {{ ref('costs') }} group by all),
cell as (
    select k.kind, w0.share as w0, w1.share as w1, coalesce(c0.claims, 0) / w0.member_months * 11 as n0, coalesce(c1.claims, 0) / w1.member_months * 11 as n1, p0.price as p0, p1.price as p1
    from w w0 join w w1 using (region, age_band, conditions)
    cross join (select distinct kind from price) k
    join price p0 on p0.kind = k.kind and p0.year = 2025 join price p1 on p1.kind = k.kind and p1.year = 2026
    left join {{ ref('costs') }} c0 on c0.year = 2025 and (c0.region, c0.age_band, c0.conditions, c0.kind) = (w0.region, w0.age_band, w0.conditions, k.kind)
    left join {{ ref('costs') }} c1 on c1.year = 2026 and (c1.region, c1.age_band, c1.conditions, c1.kind) = (w0.region, w0.age_band, w0.conditions, k.kind)
    where w0.year = 2025 and w1.year = 2026
)
select kind, sum(w0 * n0 * p0) as cost_2025, sum((w1 - w0) * n0 * p0) as people, sum(w1 * (n1 - n0) * p0) as use, sum(w1 * n1 * (p1 - p0)) as price, sum(w1 * n1 * p1) as cost_2026
from cell group by kind
