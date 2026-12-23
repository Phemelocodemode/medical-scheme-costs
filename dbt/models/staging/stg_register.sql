select r.member_no::int as member_no, i.condition
from read_csv('../data/raw/chronic_register.csv.gz', all_varchar = true) r
join {{ ref('icd10') }} i on i.code = replace(r.icd10, '.', '') and i.kind = 'Chronic medicine'
