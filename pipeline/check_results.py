"""Compare the pipeline's answers with what the generator knows, write analysis/results.md and the files for Power BI."""
import json
import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
truth = json.loads((ROOT / "data" / "truth" / "truth.json").read_text())
con = duckdb.connect(str(ROOT / "data" / "scheme.duckdb"), read_only=True)
one = lambda sql: con.sql(sql).fetchall()[0]
bad = 0


def check(name, ok):
    global bad
    bad += not ok
    print("ok   " if ok else "FAIL ", name)


n, total = one("select count(*), sum(amount) from staging.stg_claims")
check(f"all {truth['claims']:,} real claims are there, once", n == truth["claims"])
check("the rands add up to the cent", abs(float(total) - truth["amount"]) < .005)
kinds = dict(con.sql("select kind, sum(amount) from staging.stg_claims group by 1").fetchall())
check("every claim is the right kind of care", all(abs(float(kinds[k]) - v) < .01 for k, v in truth["by_kind"].items()) and len(kinds) == len(truth["by_kind"]))
raw = one("select count(*) - count(distinct (claim_no, amount)) from read_csv('" + (ROOT / "data/raw/hospital_*.csv.gz").as_posix() + "')")[0]
check("the raw files really do hold repeats", raw > 0)
rise = dict(con.sql("select a.kind, (b.amount / b.claims) / (a.amount / a.claims) - 1 from (select kind, year, sum(amount) amount, sum(claims) claims from report.costs group by all) a join (select kind, year, sum(amount) amount, sum(claims) claims from report.costs group by all) b on a.kind = b.kind and a.year = 2025 and b.year = 2026").fetchall())
for k, v in truth["price_rise"].items():
    if k != "Chronic stay":                                             # its mix of conditions changes, so it has no single price
        check(f"price rise, {k}: found {rise[k]:.1%}, true {v:.1%}", abs(rise[k] - v) < .02)
p = {g: (b, a, lo, v) for g, b, a, lo, v in con.sql("select grp, before, after, left_over, log_var from report.programme").fetchall()}
mine, other = p["In the programme"], p["Similar people, no programme"]
found, true, seemed = 1 - mine[2] / other[2], 1 - truth["stays_with_programme"] / truth["stays_without"], 1 - mine[2]
check(f"care programme: found {found:.0%} fewer stays, true {true:.0%}. Before and after says {seemed:.0%}", abs(found - true) < .06 and seemed - true > .3)

lines = ["# Results", "", "Written by `pipeline/check_results.py` from `analysis/queries.sql`.", ""]
for part in (ROOT / "analysis" / "queries.sql").read_text(encoding="utf-8").split(";\n"):
    if part.strip():
        head, sql = part.strip().split("\n", 1)
        title, *cols = [x.strip() for x in head.removeprefix("--").split("|")]
        rows = con.sql(sql).fetchall()
        lines += [f"## {title}", "", "| " + " | ".join(cols) + " |", "|" + "---|" * len(cols), *("| " + " | ".join(str(v).replace("R-", "-R") for v in r) + " |" for r in rows), ""]
(ROOT / "analysis" / "results.md").write_text("\n".join(lines), encoding="utf-8", newline="\n")
out = ROOT / "data" / "report"
out.mkdir(exist_ok=True)
for (t,) in con.sql("select table_name from information_schema.tables where table_schema = 'report' order by 1").fetchall():
    cols = con.sql(f"select column_name, data_type from information_schema.columns where table_schema = 'report' and table_name = '{t}' order by ordinal_position").fetchall()
    pick = ", ".join(f"{c}::double as {c}" if ty.startswith(("DECIMAL", "HUGEINT")) else c for c, ty in cols)      # types that Power BI reads
    con.sql(f"copy (select {pick} from report.{t}) to '{(out / t).as_posix()}.parquet' (format parquet)")
print("results: analysis/results.md written")
sys.exit(bad > 0)
