-- Chronic members, month by month: medicine expected, medicine collected, and days in hospital for the condition.
with got as (select member_no, month, count(distinct condition) as collected from {{ ref('stg_claims') }} where kind = 'Chronic medicine' group by all),
stay as (select member_no, month, count(*) as stays, sum(amount) as stay_cost from {{ ref('stg_claims') }} where kind = 'Chronic stay' group by all),
cost as (select member_no, month, sum(amount) as cost from {{ ref('stg_claims') }} group by all)
select mm.member_no, mm.month, mm.province, mm.conditions, mm.age_band, mm.in_programme, coalesce(g.collected, 0) as collected,
    coalesce(s.stays, 0) as stays, coalesce(s.stay_cost, 0) as stay_cost, coalesce(c.cost, 0) as cost
from {{ ref('member_months') }} mm
left join got g using (member_no, month) left join stay s using (member_no, month) left join cost c using (member_no, month)
where mm.conditions > 0
