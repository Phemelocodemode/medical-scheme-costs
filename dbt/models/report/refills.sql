-- For each chronic condition: months without medicine in the last three, and hospital stays for it in the next three.
with grid as (
    select r.member_no, r.condition, m.month, {{ region('m.province') }} as region, g.claim_no is not null as got, coalesce(s.stays, 0) as stays
    from {{ ref('stg_register') }} r join {{ ref('member_months') }} m using (member_no)
    left join (select member_no, condition, month, min(claim_no) as claim_no from {{ ref('stg_claims') }} where kind = 'Chronic medicine' group by all) g using (member_no, condition, month)
    left join (select member_no, condition, month, count(*) as stays from {{ ref('stg_claims') }} where kind = 'Chronic stay' group by all) s using (member_no, condition, month)
),
w as (
    select *, count(*) filter (not got) over p as missed, count(*) over p as seen, sum(stays) over f as next_stays, count(*) over f as ahead
    from grid window p as (partition by member_no, condition order by month rows between 2 preceding and current row),
        f as (partition by member_no, condition order by month rows between 1 following and 3 following)
)
select condition, region, missed, count(*) as people, sum(next_stays) as stays from w where seen = 3 and ahead = 3 group by all
