select m.month, sum(m.n) as members, sum(c.amount) as amount
from (select month, count(*) as n from {{ ref('member_months') }} group by 1) m
join (select month, sum(amount) as amount from {{ ref('stg_claims') }} group by 1) c using (month) group by 1
