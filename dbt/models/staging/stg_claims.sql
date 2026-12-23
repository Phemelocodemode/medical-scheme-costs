-- One row for every claim that stands: three layouts made the same, repeats dropped, reversed claims taken out.
with lines as (
    select claim_no, member_no, cast(admitted as date) as service_date, replace(icd10, '.', '') as code,
        'HOSP' as type, round(cast(amount as decimal(12, 2)) * 100)::bigint as cents
    from read_csv('../data/raw/hospital_*.csv.gz', all_varchar = true)
    union all
    select claim_no, member_no, strptime(service_date, '%d/%m/%Y')::date, replace(icd10, '.', ''), type,
        round(cast(amount as decimal(12, 2)) * 100)::bigint
    from read_csv('../data/raw/doctors_*.csv.gz', all_varchar = true)
    union all
    select claim_no, member_no, strptime(dispensed, '%Y%m%d')::date, replace(icd10, '.', ''),
        case chronic when 'Y' then 'CHRONIC' else 'ACUTE' end, amount_cents::bigint
    from read_csv('../data/raw/pharmacy_*.csv.gz', all_varchar = true)
),
once as (select distinct * from lines),                               -- sent twice: every column is the same
standing as (                                                         -- a reversal has the same number and a minus amount
    select claim_no, any_value(member_no) as member_no, any_value(service_date) as service_date, any_value(code) as code,
        any_value(type) as type, sum(cents) as cents
    from once group by claim_no having sum(cents) <> 0
)
select s.claim_no::bigint as claim_no, s.member_no::int as member_no, s.service_date, date_trunc('month', s.service_date)::date as month,
    case s.type when 'GP' then 'GP' when 'SPEC' then 'Specialist' when 'PATH' then 'Blood test' when 'ACUTE' then 'Medicine' else i.kind end as kind,
    i.condition, s.cents / 100.0 as amount
from standing s
left join {{ ref('icd10') }} i on i.code = s.code and s.type in ('HOSP', 'CHRONIC')
