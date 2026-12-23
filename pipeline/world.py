"""A made-up medical scheme: 150,000 members, January 2025 to November 2026. Nobody and nothing in here is real.

Built into it, for the pipeline to find:
  1. In 2026 prices rise, members use more care, and the scheme gets older and sicker. All three push costs up.
  2. Members who stop collecting their chronic medicine land in hospital far more often.
  3. A care programme starts in Gauteng in January 2026, for people who were in hospital in 2025. It helps, but far less
     than a before-and-after comparison says, because most of them would have had a better year anyway.
"""
import numpy as np
import pandas as pd

SEED = 6106
N = 150_000
MONTHS = pd.period_range("2025-01", "2026-11", freq="M")
START = 12                                                  # the programme starts in this month (January 2026)
PROVINCES = {"Gauteng": .38, "Western Cape": .17, "KwaZulu-Natal": .17, "Eastern Cape": .08, "Mpumalanga": .06,
             "Limpopo": .05, "North West": .04, "Free State": .04, "Northern Cape": .01}
#             share at 45  hospital stays a year  price of a stay  medicine a month  ICD-10 (medicine)  ICD-10 (stay)
CONDITIONS = {"Hypertension":     (.24, .085, 88_000, 310, "I10",   "I63.9"),
              "Diabetes":         (.10, .170, 56_000, 520, "E11.9", "E11.1"),
              "Asthma":           (.07, .140, 31_000, 390, "J45.9", "J46"),
              "High cholesterol": (.12, .060, 97_000, 230, "E78.5", "I21.9")}
#         per member per month, price, price rise in 2026, extra use in 2026, ICD-10
CARE = {"GP":         (.230,    510, .055, .02, "Z00.0"),
        "Specialist": (.060,  1_280, .055, .09, "Z03.9"),
        "Blood test": (.120,    690, .050, .08, "Z01.7"),
        "Medicine":   (.330,    270, .045, .02, "J06.9"),
        "Childbirth": (.0011, 41_000, .070, .00, "O80.9"),
        "Injury":     (.0018, 47_000, .070, .00, "S82.9"),
        "Surgery":    (.0024, 74_000, .070, .07, "M17.9"),
        "Infection":  (.0022, 39_000, .070, .00, "J18.9")}
CHRONIC_RISE, STAY_RISE = .045, .070
PROGRAMME = .70                                             # what the programme does to the chance of a chronic stay


def members(rng):
    age = np.clip(rng.gamma(4.2, 9.2, N) - 4, 0, 92)
    new = rng.random(N) < .13                               # joins during the two years, on average older
    age[new] = np.clip(age[new] * 1.15 + 4, 0, 92)
    join = np.where(new, rng.integers(1, 23, N), 0)
    leave = np.where(rng.random(N) < .10, rng.integers(3, 23, N), 99)     # first month without cover
    leave = np.where(leave <= join, 99, leave)
    young_leaver = (leave < 99) & (age > 55)
    leave[young_leaver & (rng.random(N) < .6)] = 99         # older people hold on to their cover
    has = np.column_stack([rng.random(N) < np.clip(s * (age / 45) ** 2.1, 0, .72) * (age > (4 if c == "Asthma" else 22))
                           for c, (s, *_) in CONDITIONS.items()])
    return pd.DataFrame(dict(member=np.arange(N), age=age, sex=rng.choice(["F", "M"], N, p=[.52, .48]),
                             province=rng.choice(list(PROVINCES), N, p=list(PROVINCES.values())), join=join, leave=leave,
                             frail=rng.gamma(.40, 1 / .40, N), habit=rng.beta(2.2, 1.3, N))), has


def build():
    rng = np.random.default_rng(SEED)
    m, has = members(rng)
    n_chronic = has.sum(1)
    on = rng.random(N) < .55 + .45 * m.habit.to_numpy()     # takes the medicine
    stays_2025 = np.zeros(N, int)
    enrolled = np.zeros(N, bool)
    out, expect, off_total, on_total = [], [], 0, 0
    names = list(CONDITIONS)
    for t in range(len(MONTHS)):
        rise = t >= 12
        here = (m["join"].to_numpy() <= t) & (m["leave"].to_numpy() > t)
        age = m.age.to_numpy() + t / 12
        if t == START:
            chosen = here & (stays_2025 > 0)
            enrolled = chosen & (m.province == "Gauteng").to_numpy()
        was_on = on.copy()
        u = rng.random(N)
        habit = m.habit.to_numpy()
        on = np.where(on, u > .012 + .11 * (1 - habit), u < .10 + .25 * habit)
        day = lambda k: rng.integers(1, MONTHS[t].days_in_month + 1, k)

        def add(who, kind, price, icd, cond=""):
            amount = np.round(price * rng.lognormal(-.02, .20, len(who)), 2)
            out.append(pd.DataFrame(dict(member=who, t=t, day=day(len(who)), kind=kind, condition=cond, icd=icd, amount=amount)))

        need = .62 + .38 * (age / 40) ** 1.1 + .28 * n_chronic
        for kind, (rate, price, up, more, icd) in CARE.items():
            f = need if rate > .01 else {"Childbirth": ((m.sex == "F") & (age > 18) & (age < 42)).to_numpy() * 3.6,
                                         "Surgery": (age / 38) ** 1.6}.get(kind, .6 + .4 * (age / 38) ** 1.5)
            lam = rate * f * (1 + more * rise) * here
            if kind == "GP":
                lam = lam * np.where(enrolled, 1.25, 1)
            who = np.repeat(np.arange(N), rng.poisson(lam))
            add(who, kind, price * (1 + up * rise), icd)
        for c, name in enumerate(names):
            _, stay, price, med, icd_m, icd_s = CONDITIONS[name]
            ill = has[:, c] & here
            add(np.flatnonzero(ill & on & (rng.random(N) < .975)), "Chronic medicine", med * (1 + CHRONIC_RISE * rise), icd_m, name)
            p = stay / 12 * m.frail.to_numpy() * (age / 58) ** .8 * np.where(was_on, .72, 2.5) * ill
            u = rng.random(N)
            hit = u < p * np.where(enrolled, PROGRAMME, 1)
            on_total += (hit & enrolled).sum()
            off_total += ((u < p) & enrolled).sum()         # the same people and the same luck, with no programme
            who = np.flatnonzero(hit)
            add(who, "Chronic stay", price * (1 + STAY_RISE * rise), icd_s, name)
            if t < START:
                np.add.at(stays_2025, who, 1)
    e = pd.concat(out, ignore_index=True)
    truth = dict(stays_with_programme=int(on_total), stays_without=int(off_total), enrolled=int(enrolled.sum()))
    m["enrolled"] = enrolled
    return m, has, e, truth


if __name__ == "__main__":
    m, has, e, tr = build()
    print(len(e), tr)
    here = lambda y: sum(((m["join"] <= t) & (m["leave"] > t)).sum() for t in range(12 * y, 12 * y + 11))
    for y in (0, 1):
        k = e[(e.t >= 12 * y) & (e.t < 12 * y + 11)]
        print(2025 + y, here(y), (k.groupby("kind").amount.sum() / here(y) * 12).round(0).to_dict(), round(k.amount.sum() / here(y) * 12))
    c = e[e.t < 12].groupby("member").amount.sum().sort_values(ascending=False)
    print("top 5% share", round(c.iloc[:7500].sum() / c.sum(), 3), "chronic", (has.sum(1) > 0).mean().round(3))
    s = e[e.kind == "Chronic stay"]; ill = set(s[s.t < 12].member)
    for g in (m.province == "Gauteng", m.province != "Gauteng"):
        ids = m[g & m.member.isin(ill) & (m["leave"] > 12)].member; k = s[s.member.isin(ids)]
        print(len(ids), (k.t < 11).sum(), ((k.t >= 12)).sum())
