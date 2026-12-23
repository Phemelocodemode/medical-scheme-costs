-- 100 equal groups of members, the most expensive first, and what each group cost in 2026.
with cost as (select m.member_no, coalesce(sum(c.amount), 0) as cost
    from (select distinct member_no from {{ ref('member_months') }} where year = 2026) m
    left join {{ ref('stg_claims') }} c on c.member_no = m.member_no and c.month >= date '2026-01-01' group by 1),
ranked as (select *, ntile(100) over (order by cost desc, member_no) as pill from cost)
select pill, count(*) as members, sum(cost) as amount, sum(cost) / sum(sum(cost)) over () as share from ranked group by pill
