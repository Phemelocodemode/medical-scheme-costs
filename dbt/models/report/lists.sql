-- Who should a nurse phone this month? Four ways to pick, tested on 2026. The risk table only learns from stays up to December 2025.
with w as (
    select *, 3 - count(*) filter (collected > 0) over p3 as missed, count(*) over p6 as seen, sum(stays) over p6 as past_stays,
        sum(cost) over p6 as past_cost, sum(stays) over f as next_stays, count(*) over f as ahead
    from {{ ref('pill_months') }}
    window p3 as (partition by member_no order by month rows between 2 preceding and current row),
        p6 as (partition by member_no order by month rows between 5 preceding and current row),
        f as (partition by member_no order by month rows between 1 following and 3 following)
),
x as (select *, least(past_stays, 2) as ps, least(conditions, 3) as k, (next_stays > 0)::int as hit from w where seen = 6 and ahead = 3),
learn as (
    select missed, ps, k, age_band, (sum(hit) + 100 * (select avg(hit) from x where month <= date '2025-09-01')) / (count(*) + 100) as risk
    from x where month <= date '2025-09-01' group by all
),
ranked as (
    select x.month, x.hit, row_number() over (partition by month order by coalesce(l.risk, 0) desc, hash(member_no)) as r_list,
        row_number() over (partition by month order by past_cost desc, member_no) as r_cost,
        row_number() over (partition by month order by missed desc, hash(member_no)) as r_missed,
        row_number() over (partition by month order by hash(member_no, 7)) as r_any
    from x left join learn l using (missed, ps, k, age_band) where month >= date '2026-01-01'
),
long as (unpivot ranked on r_list, r_cost, r_missed, r_any into name method value r),
total as (select month, sum(hit) as all_hits from ranked group by 1)
select case method when 'r_list' then 'Risk list' when 'r_cost' then 'Most expensive members' when 'r_missed' then 'Stopped collecting' else 'Anyone' end as method,
    month, calls, count(*) as phoned, sum(hit) as found, any_value(all_hits) as all_hits
from long join total using (month) cross join (select unnest([250, 500, 1000, 2000]) as calls) where r <= calls group by method, month, calls
