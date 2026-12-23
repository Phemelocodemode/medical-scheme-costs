-- One row for every member and month with cover.
with months as (select unnest(generate_series(date '2025-01-01', date '2026-11-01', interval 1 month))::date as month)
select m.member_no, d.month, year(d.month) as year, m.province, m.conditions, m.in_programme,
    case when a < 20 then '0-19' when a < 40 then '20-39' when a < 55 then '40-54' when a < 70 then '55-69' else '70+' end as age_band
from months d
join {{ ref('stg_members') }} m on m.joined <= d.month and (m.left_on is null or m.left_on > d.month)
cross join lateral (select date_diff('month', m.born, d.month) / 12.0 as a)
