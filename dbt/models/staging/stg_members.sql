select m.member_no::int as member_no, strptime(m.born || '-01', '%Y-%m-%d')::date as born, m.sex, m.province,
    m.joined::date as joined, nullif(m.left_on, '')::date as left_on, p.member_no is not null as in_programme,
    coalesce(c.conditions, 0)::int as conditions
from read_csv('../data/raw/members.csv.gz', all_varchar = true) m
left join read_csv('../data/raw/care_programme.csv.gz', all_varchar = true) p using (member_no)
left join (select member_no, count(distinct icd10) as conditions from read_csv('../data/raw/chronic_register.csv.gz', all_varchar = true) group by 1) c using (member_no)
