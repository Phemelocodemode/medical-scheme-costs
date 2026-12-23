-- Why does a member cost more in 2026? | Kind of care | 2025, a year | Members older or sicker | More care used | Higher prices | 2026, a year | Rise
with a as (from report.why_up union all select 'Everything', sum(cost_2025), sum(people), sum(use), sum(price), sum(cost_2026) from report.why_up)
select kind, format('R{:,.0f}', cost_2025), format('R{:,.0f}', people), format('R{:,.0f}', use), format('R{:,.0f}', price), format('R{:,.0f}', cost_2026), format('{:.1f}%', 100 * (cost_2026 / cost_2025 - 1))
from a order by kind = 'Everything', cost_2026 - cost_2025 desc;

-- How much do the most expensive members cost? | Members | Share of all costs in 2026
select 'Top ' || n || ' of 100', format('{:.0f}%', 100 * sum(share)) from report.pills cross join (select unnest([1, 5, 10, 50]) as n) where pill <= n group by n order by n;

-- What happens when people stop collecting their medicine? | Months without medicine, out of 3 | Hospital stays for it in the next 3 months, per 1,000 | High cholesterol | Hypertension | Asthma | Diabetes
select missed, format('{:.1f}', 1000 * sum(stays) / sum(people)), format('{:.1f}', 1000 * sum(stays) filter (condition = 'High cholesterol') / sum(people) filter (condition = 'High cholesterol')),
    format('{:.1f}', 1000 * sum(stays) filter (condition = 'Hypertension') / sum(people) filter (condition = 'Hypertension')), format('{:.1f}', 1000 * sum(stays) filter (condition = 'Asthma') / sum(people) filter (condition = 'Asthma')),
    format('{:.1f}', 1000 * sum(stays) filter (condition = 'Diabetes') / sum(people) filter (condition = 'Diabetes'))
from report.refills group by missed order by missed;

-- Who should a nurse phone? | How to pick | Calls a month | Of 100 phoned, went to hospital within 3 months | Share of all stays found
select method, calls, format('{:.1f}', 100 * sum(found) / sum(phoned)), format('{:.1f}%', 100 * sum(found) / sum(all_hits)) from report.lists group by all order by calls, sum(found) desc;

-- Did the care programme work? | Group | People | Stays in 2025 | Stays in 2026 | Change
select grp, people, before::int, after::int, format('{:.0f}%', 100 * (left_over - 1)) from report.programme order by grp;

-- What did it really do? | Real effect on stays | Likely between | Stays avoided | Stays it seemed to avoid | Hospital cost avoided
with p as (select * from report.programme where grp = 'In the programme'), o as (select * from report.programme where grp <> 'In the programme'),
r as (select p.left_over / o.left_over as ratio, sqrt(p.log_var + o.log_var) as se, p.before * o.left_over - p.after as avoided, p.before - p.after as seemed, p.stay_price from p, o)
select format('{:.0f}%', 100 * (ratio - 1)), format('{:.0f}% and {:.0f}%', 100 * (ratio * exp(-1.96 * se) - 1), 100 * (ratio * exp(1.96 * se) - 1)), round(avoided)::int, seemed::int, format('R{:.1f} million', avoided * stay_price / 1e6) from r;
