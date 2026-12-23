# Medical scheme costs: why they rise, who needs a call, and did the care programme work?

A pipeline and Power BI report for a made-up South African medical scheme: 150,000 members and 3.6 million claim lines
from hospitals, doctors and pharmacies, January 2025 to November 2026. Built with Python, **DuckDB**, **dbt** and
**Power BI**.

**The data is synthetic.** `pipeline/world.py` invents every member, illness and claim. No real person or scheme is
involved. Built with AI assistance (Claude Code).

![Power BI: why did costs go up](docs/report-page-1.png)

## The main findings

**1. Half of the rise is prices.** A member costs 13% more than a year ago. Of every R100 extra, R50 is higher prices, R33
is older or sicker members, and R17 is more care. The three parts add up exactly.

**2. Medicine left behind is a warning, but not enough on its own.** People who go three months without their chronic
medicine land in hospital 2.7 times as often. A list that also looks at past stays, age and the number of conditions finds
18 coming hospital patients in every 100 calls. Phoning the most expensive members finds 13, and phoning anyone finds 3.

**3. The care programme works, but far less than it seems.** Hospital stays fell by 71% after people joined. Similar people
with no programme fell by 58%, because a bad year is often followed by a normal one. The programme's own effect is **31%**
(likely between 22% and 40%). It looks like it saved R94 million. It really saved R17 million.

All results: [analysis/results.md](analysis/results.md). The questions in SQL: [analysis/queries.sql](analysis/queries.sql)

## How it works

```
72 claim and member files -> staging (one clean claims table) -> marts (member months) -> report tables -> Power BI
```

| Part | What it does |
|---|---|
| `pipeline/generate.py` | Writes the files with the usual mess: cents and rands, three date styles, ICD-10 codes with and without a dot, claims sent twice, claims paid and then taken back |
| `dbt/models/staging` | Makes the layouts the same, drops repeats, and removes reversed claims |
| `dbt/models/report` | The three answers in SQL, only in groups |
| `dbt/tests` | Among others: the reasons add up, nobody has care without cover, and no group is small enough to point at a person |
| `pipeline/check_results.py` | Compares the answers with what the generator knows |

Three parts worth a look:

- **[`why_up.sql`](dbt/models/report/why_up.sql)** splits a cost rise into price, use and members, with nothing left over.
- **[`lists.sql`](dbt/models/report/lists.sql)** learns the risk from 2025 only and is tested on 2026.
- **[`programme.sql`](dbt/models/report/programme.sql)** compares the programme with similar people elsewhere. The
  generator can replay 2026 with the same people and the same luck, but no programme. That gives a true effect of 32%, and
  the pipeline finds 31%.

## The Power BI report

[`powerbi/MedicalScheme.pbip`](powerbi/) has three pages, and clicking a bar filters the page. The packs, pills and capsules
are drawn by DAX measures, with no custom visuals.

![Power BI: who needs a call](docs/report-page-2.png)
![Power BI: did the programme work](docs/report-page-3.png)

## Limits

- I wrote the data generator, so the patterns are cleaner than in real life.
- The programme's saving counts hospital stays only. Members in it also visit a GP more often, and that cost is left out.
- The programme's monthly fee is made up. The report lets you change it.
- The list shows who is at risk. It doesn't prove that a phone call prevents a hospital stay.

## Run it

Tested with Python 3.13 on Windows and Linux.

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python run.py
```

To open the report, set the `DataFolder` parameter in Power BI to the full path of your `data\report` folder.
