"""Write the monthly claim files the way four different systems would send them, with the usual mess.

hospital   rands, ISO dates, ICD-10 codes without the dot
doctors    rands, day first, short type codes
pharmacy   cents, dates as one number, chronic medicine has its condition code
All of them: some claims are sent twice, some are paid and then taken back (reversed), and some arrive a month late.
"""
import gzip
import json
import shutil
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.csv as pc

import world

ROOT = Path(__file__).resolve().parent.parent
RAW, TRUTH = ROOT / "data" / "raw", ROOT / "data" / "truth"
CODE = {"GP": "GP", "Specialist": "SPEC", "Blood test": "PATH"}


def save(df, name):
    with gzip.GzipFile(RAW / name, "wb", compresslevel=1, mtime=0) as f:
        pc.write_csv(pa.Table.from_pandas(df, preserve_index=False), f)


def main():
    for d in (RAW, TRUTH):
        shutil.rmtree(d, ignore_errors=True)
        d.mkdir(parents=True)
    m, has, e, truth = world.build()
    rng = np.random.default_rng(world.SEED + 1)
    number = 100_000 + rng.permutation(900_000)[:world.N]                   # membership numbers say nothing about the person
    e["amount"] = e.amount.round(2)
    truth.update(claims=len(e), amount=round(float(e.amount.sum()), 2), by_kind=e.groupby("kind").amount.sum().round(2).to_dict())

    e["claim"] = rng.permutation(len(e)) + 10_000_000
    e["sent"], e["cents"] = e.t, (e.amount * 100).round().astype("int64")
    wrong = e.sample(frac=.012, random_state=1).copy()                      # wrong claims: paid, then taken back
    wrong["claim"] = np.arange(len(wrong)) + 20_000_000
    wrong["cents"] = (wrong.cents * rng.uniform(1.1, 3, len(wrong))).astype("int64")
    back = wrong.copy()
    back["cents"] *= -1
    back["sent"] += rng.integers(0, 2, len(back))
    e.loc[rng.random(len(e)) < .06, "sent"] += 1                            # late
    twice = e.sample(frac=.008, random_state=2).copy()
    twice["sent"] += rng.integers(0, 2, len(twice))
    a = pd.concat([e, wrong, back, twice], ignore_index=True)
    a["sent"] = a.sent.clip(upper=len(world.MONTHS) - 1)
    truth.update(reversed=len(wrong), sent_twice=len(twice))
    a["member_no"] = number[a.member]
    a["date"] = np.array([p.start_time.to_datetime64() for p in world.MONTHS])[a.t] + pd.to_timedelta(a.day - 1, unit="D")
    group = np.select([a.kind.isin(CODE), a.kind.str.contains("edicine")], ["doctors", "pharmacy"], "hospital")
    for t, month in enumerate(world.MONTHS):
        for g in ("hospital", "doctors", "pharmacy"):
            x = a[(group == g) & (a.sent == t)].sample(frac=1, random_state=t)
            rand = x.cents / 100
            if g == "hospital":
                d = pd.DataFrame(dict(claim_no=x.claim, member_no=x.member_no, admitted=x.date.dt.strftime("%Y-%m-%d"), icd10=x.icd.str.replace(".", ""), amount=rand))
            elif g == "doctors":
                d = pd.DataFrame(dict(claim_no=x.claim, member_no=x.member_no, service_date=x.date.dt.strftime("%d/%m/%Y"), type=x.kind.map(CODE), icd10=x.icd, amount=rand))
            else:
                d = pd.DataFrame(dict(claim_no=x.claim, member_no=x.member_no, dispensed=x.date.dt.strftime("%Y%m%d"), chronic=np.where(x.condition != "", "Y", "N"), icd10=x.icd, amount_cents=x.cents))
            save(d, f"{g}_{month}.csv.gz")

    first = np.array([str(p.start_time.date()) for p in world.MONTHS])
    born = 2025 - m.age
    save(pd.DataFrame(dict(member_no=number, born=(born.astype(int).astype(str) + "-" + (1 + (born % 1 * 12).astype(int)).astype(str).str.zfill(2)), sex=m.sex, province=m.province,
                           joined=first[m["join"]], left_on=[first[x] if x < len(first) else None for x in m["leave"]])).sort_values("member_no"), "members.csv.gz")
    r, c = np.nonzero(has)
    save(pd.DataFrame(dict(member_no=number[r], icd10=[list(world.CONDITIONS.values())[k][4] for k in c])).sort_values(["member_no", "icd10"]), "chronic_register.csv.gz")
    save(pd.DataFrame(dict(member_no=number[m.enrolled], started="2026-01-01")).sort_values("member_no"), "care_programme.csv.gz")
    truth["price_rise"] = {**{k: v[2] for k, v in world.CARE.items()}, "Chronic medicine": world.CHRONIC_RISE, "Chronic stay": world.STAY_RISE}
    (TRUTH / "truth.json").write_text(json.dumps(truth, indent=1))
    files = list(RAW.iterdir())
    print(f"generate: {len(files)} files, {sum(f.stat().st_size for f in files) / 1e6:.0f} MB, {len(a):,} claim lines")


if __name__ == "__main__":
    main()
