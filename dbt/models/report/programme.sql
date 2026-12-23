-- The care programme took Gauteng members who were in hospital for a chronic condition in 2025. Similar members in
-- other provinces got nothing, so they show what would have happened anyway. January to November in both years.
with stay as (select member_no, month, condition, amount from {{ ref('stg_claims') }} where kind = 'Chronic stay'),
who as (
    select member_no, in_programme from {{ ref('stg_members') }} m
    where (left_on is null or left_on > date '2026-01-01') and joined <= date '2026-01-01'
        and (in_programme or province <> 'Gauteng') and exists (from stay s where s.member_no = m.member_no and s.month < date '2026-01-01')
),
each as (
    select w.in_programme, w.member_no, count(*) filter (s.month <= date '2025-11-01') as b, count(*) filter (s.month >= date '2026-01-01') as a
    from who w left join stay s using (member_no) group by all
),
total as (select in_programme, count(*) as people, sum(b) as before, sum(a) as after from each group by 1)
select case when t.in_programme then 'In the programme' else 'Similar people, no programme' end as grp, t.people, t.before, t.after, t.after / t.before as left_over,
    (select sum(pow(e.a / t.after - e.b / t.before, 2)) from each e where e.in_programme = t.in_programme) as log_var,
    (select avg(amount) from stay where month >= date '2026-01-01') as stay_price
from total t
