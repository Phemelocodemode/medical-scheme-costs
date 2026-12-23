with stay as (select member_no, month, count(*) as stays from {{ ref('stg_claims') }} where kind = 'Chronic stay' group by all),
who as (select member_no, in_programme from {{ ref('stg_members') }} m where (left_on is null or left_on > date '2026-01-01') and joined <= date '2026-01-01'
    and (in_programme or province <> 'Gauteng') and exists (from stay s where s.member_no = m.member_no and s.month < date '2026-01-01'))
select case when who.in_programme then 'In the programme' else 'Similar people, no programme' end as grp, mm.month, count(*) as people, coalesce(sum(s.stays), 0) as stays
from who join {{ ref('member_months') }} mm using (member_no) left join stay s using (member_no, month) group by who.in_programme, mm.month
