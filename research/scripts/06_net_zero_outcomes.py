#!/usr/bin/env python3
"""Net zero: what has actually happened to emissions so far.

This script does not judge any policy. It measures outcomes:

  H6a "Emissions are being cut."       - true for whom, by how much, and does the
                                         world total show it?
  H6b "Rich countries only moved their - compare emissions produced inside a country
       emissions abroad."                with emissions embodied in what it consumes.
  H6c "The cuts show up in the air."   - compare with measured CO2 growth, including
                                         the one sharp global drop on record (2020).

Emissions are reported statistics (energy use x emission factors) compiled by the
Global Carbon Budget; consumption-based figures add a trade model on top and are
less certain. What cannot be measured here is the counterfactual: what emissions
would have been without any climate policy.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"

o = pd.read_csv(RAW / "emissions" / "owid-co2-data.csv")
LAST = int(o.loc[o.country == "World", ["year", "co2"]].dropna().year.max())
world = o[o.country == "World"].set_index("year")
countries = o[o.iso_code.notna() & ~o.iso_code.str.startswith("OWID_", na=False)]
co2 = countries.pivot(index="year", columns="country", values="co2")           # MtCO2, produced inside the country
cons = countries.pivot(index="year", columns="country", values="consumption_co2")
gdp = countries.pivot(index="year", columns="country", values="gdp")
pop = countries.pivot(index="year", columns="country", values="population")
CONS_LAST = int(cons.dropna(how="all").index.max())
GDP_LAST = int(gdp.dropna(how="all").index.max())

# ---- world -------------------------------------------------------------------
w = world.co2
world_tbl = {int(y): round(float(w[y]) / 1000, 2) for y in (1990, 2000, 2010, 2015, 2019, 2020, 2021, LAST)}

# ---- every country: peak and what happened since -------------------------------
recent = co2.loc[LAST - 2:LAST].mean()                      # 3-year mean, to damp single odd years
big = recent[recent >= 5].index                             # at least 5 MtCO2/yr
rows = []
for c in big:
    s = co2[c].dropna()
    s = s[s.index >= 1950]
    peak_year = int(s.rolling(3, center=True, min_periods=2).mean().idxmax())
    peak = float(s.rolling(3, center=True, min_periods=2).mean().max())
    rows.append(dict(country=c, peak_year=peak_year, peak_mt=peak, recent_mt=float(recent[c]),
                     change_since_peak_pct=100 * (recent[c] / peak - 1),
                     change_1990_pct=100 * (recent[c] / co2.at[1990, c] - 1) if pd.notna(co2.at[1990, c]) and co2.at[1990, c] > 0 else np.nan,
                     change_2015_mt=float(co2.at[LAST, c] - co2.at[2015, c]),
                     per_capita_t=float(co2.at[LAST, c] * 1e6 / pop.at[LAST, c]) if pd.notna(pop.at[LAST, c]) else np.nan,
                     share_of_world_pct=100 * float(co2.at[LAST, c] / w[LAST])))
T = pd.DataFrame(rows).set_index("country")
T["status"] = np.where((T.change_since_peak_pct <= -10) & (T.peak_year <= LAST - 10), "falling (>=10% below a peak 10+ yrs ago)",
               np.where(T.peak_year >= LAST - 3, "still rising (peak in last 3 yrs)", "in between"))
T.round(2).to_csv(OUT / "emissions_by_country_peak.csv")
status = T.groupby("status").agg(countries=("recent_mt", "size"), share_of_world_pct=("share_of_world_pct", "sum")).round(1)

since2015 = T.change_2015_mt.dropna()
shipping_etc = float((w[LAST] - w[2015]) - since2015.sum())

# ---- produced vs consumed -------------------------------------------------------
keys = ["United Kingdom", "Germany", "France", "Poland", "United States", "Japan", "China", "India"]
eu = o[o.country == "European Union (27)"].set_index("year")
pc = []
for name, terr, con in [(k, co2[k], cons[k]) for k in keys] + [("European Union (27)", eu.co2, eu.consumption_co2)]:
    pc.append(dict(country=name, produced_1990=float(terr[1990]), produced_last=float(terr[CONS_LAST]),
                   produced_change_pct=100 * float(terr[CONS_LAST] / terr[1990] - 1),
                   consumed_1990=float(con[1990]), consumed_last=float(con[CONS_LAST]),
                   consumed_change_pct=100 * float(con[CONS_LAST] / con[1990] - 1),
                   net_imported_share_of_consumed_pct=100 * float(1 - terr[CONS_LAST] / con[CONS_LAST])))
PC = pd.DataFrame(pc).set_index("country")
PC.round(1).to_csv(OUT / "emissions_produced_vs_consumed.csv")

# ---- economy up, emissions down? --------------------------------------------------
y0 = 2005
ok = gdp.loc[y0].notna() & gdp.loc[GDP_LAST].notna() & co2.loc[y0].notna() & (co2.loc[y0] >= 5)
g = (gdp.loc[GDP_LAST, ok] / gdp.loc[y0, ok] - 1) * 100
e = (co2.loc[GDP_LAST, ok] / co2.loc[y0, ok] - 1) * 100
ec = (cons.loc[min(GDP_LAST, CONS_LAST), ok] / cons.loc[y0, ok] - 1) * 100
dec = pd.DataFrame({"gdp_change_pct": g, "produced_co2_change_pct": e, "consumed_co2_change_pct": ec})
dec.round(1).to_csv(OUT / "decoupling_2005_on.csv")
both = dec[(dec.gdp_change_pct > 0) & (dec.produced_co2_change_pct < 0)]
both_cons = both[both.consumed_co2_change_pct < 0]

# ---- does the air notice? -----------------------------------------------------------
gr = pd.read_csv(RAW / "co2" / "co2_gr_gl.csv", comment="#").set_index("year")["ann inc"]
covid = dict(fossil_2019_gt=round(float(w[2019]) / 1000, 2), fossil_2020_gt=round(float(w[2020]) / 1000, 2),
             drop_pct=round(100 * float(w[2020] / w[2019] - 1), 1),
             co2_growth_ppm={int(y): float(gr[y]) for y in range(2017, 2023)})
budget = pd.read_csv(OUT / "carbon_budget_annual.csv", index_col=0).loc[2015:2024].mean()
stabilise = dict(period="2015-2024", emitted_gtc=round(float(budget.emitted_gtc), 2),
                 absorbed_by_nature_gtc=round(float(budget.absorbed_by_nature_gtc), 2),
                 cut_needed_to_stop_co2_rising_now_pct=round(100 * float(budget.atm_growth_gtc / budget.emitted_gtc), 0))
decade = {f"{a}-{b}": round(float(gr.loc[a:b].mean()), 2) for a, b in ((1960, 1969), (1970, 1979), (1980, 1989), (1990, 1999), (2000, 2009), (2010, 2019), (2016, 2025))}

# ---- who has a target, and what their emissions did -----------------------------
# Status file: Net Zero Tracker via Our World in Data. It mixes net-zero targets with
# nearer reduction targets, so targets are split by horizon: a target year of 2040 or
# later is treated as long-term (net-zero-like). The file has no adoption date, so this
# shows what target-holders' emissions did, NOT that a target caused it.
FALLING = "falling (>=10% below a peak 10+ yrs ago)"
nz = pd.read_csv(RAW / "netzero" / "net-zero-targets.csv")
nz["kind"] = nz.net_zero_status.str.replace(r"\s*\(\d{4}\)$", "", regex=True)
nz["target_year"] = pd.to_numeric(nz.net_zero_status.str.extract(r"\((\d{4})\)$")[0])
horizon = pd.Series(np.where(nz.target_year >= 2040, "long-term (2040+)", "before 2040"), index=nz.index)
nz["group"] = np.where(nz.target_year.isna(), nz.kind, nz.kind + ", " + horizon)
nz["country"] = nz.code.map(countries.drop_duplicates("iso_code").set_index("iso_code").country)
nz = nz[nz.country.isin(co2.columns) & co2.loc[2015].reindex(nz.country).notna().values]
target_rows = {}
for grp, names in nz.groupby("group").country.apply(list).items():
    t = T.reindex(names)
    falling = t[t.status == FALLING]
    then, now = co2.loc[2015, names], co2.loc[LAST, names]
    top = now.idxmax()                                       # one country can carry a whole group
    target_rows[grp] = dict(
        countries=len(names), share_of_world_co2_pct=100 * float(co2.loc[LAST, names].sum() / w[LAST]),
        change_since_2015_mt=float(co2.loc[LAST, names].sum() - co2.loc[2015, names].sum()),
        change_since_2015_pct=100 * float(co2.loc[LAST, names].sum() / co2.loc[2015, names].sum() - 1),
        emissions_falling=int(len(falling)), emissions_still_rising=int((t.status == "still rising (peak in last 3 yrs)").sum()),
        median_peak_year_of_falling=float(falling.peak_year.median()) if len(falling) else None,
        tested_for_a_peak=int(t.status.notna().sum()), emitting_more_than_in_2015=int((now > then).sum()),
        largest=top, largest_share_of_group_pct=round(100 * float(now[top] / now.sum()), 1),
        change_without_largest_pct=round(100 * float(now.drop(top).sum() / then.drop(top).sum() - 1), 1) if len(names) > 1 else None)
targets = pd.DataFrame(target_rows).T
# the same groups year by year, so the page can draw them (MtCO2; long-term targets only)
GROUPS = {"In law, long-term (2040+)": "in_law", "In policy document, long-term (2040+)": "in_policy_document",
          "Declaration / pledge, long-term (2040+)": "pledge",
          "Proposed / in discussion, long-term (2040+)": "proposed", "No target": "no_target"}
missing = [g for g in GROUPS if not (nz.group == g).any()]
if missing:
    raise SystemExit(f"target groups not found in the status file: {missing}")
by_year = pd.DataFrame({short: co2.loc[1990:LAST, list(nz[nz.group == grp].country)].sum(axis=1)
                        for grp, short in GROUPS.items()})
by_year["world"] = w.loc[1990:LAST]
by_year.round(1).to_csv(OUT / "netzero_groups_annual_mt.csv")
law = T.reindex(nz[nz.group == "In law, long-term (2040+)"].country).dropna(subset=["peak_year"])
law_top = law.sort_values("recent_mt", ascending=False).head(12)[["peak_year", "change_since_peak_pct", "share_of_world_pct", "status"]]

# ---- how far along is anyone, and can the air tell? ------------------------------
# Net zero means emissions cut down to what removals can balance. Fossil CO2 per
# person shows how far a country still is from zero on the emissions side alone.
prog = T.join(nz.set_index("country")[["group"]]).rename(columns={"group": "target"})
prog["consumed_change_1990_pct"] = 100 * (cons.loc[CONS_LAST] / cons.loc[1990] - 1)
furthest = (prog[prog.recent_mt >= 20].sort_values("change_since_peak_pct").head(15)
            [["peak_year", "change_since_peak_pct", "consumed_change_1990_pct", "per_capita_t", "share_of_world_pct", "target"]])
declared = list(nz[nz.kind == "Achieved (self-declared)"].country)
self_declared = pd.DataFrame({"co2_2015_mt": co2.loc[2015, declared], "co2_last_mt": co2.loc[LAST, declared],
                              "per_capita_t": co2.loc[LAST, declared] * 1e6 / pop.loc[LAST, declared]})
# the cut made since 2015 by every country with a long-term target in law, turned into
# its effect on the yearly rise of CO2 in the air (1 ppm = 2.1247 GtC = 7.785 GtCO2;
# about half of what is emitted stays in the air)
law_all = list(nz[nz.group == "In law, long-term (2040+)"].country)
law_cut_mt = float(co2.loc[LAST, law_all].sum() - co2.loc[2015, law_all].sum())
stays_in_air = float(budget.atm_growth_gtc / budget.emitted_gtc)
progress = dict(
    furthest_below_peak_among_emitters_of_20mt_or_more=furthest.round(1).to_dict("index"),
    self_declared_net_zero=self_declared.round(2).to_dict("index"),
    world_per_capita_t=round(float(w[LAST] * 1e6 / world.population[LAST]), 2),
    effect_in_the_air=dict(
        in_law_group_change_since_2015_mt=round(law_cut_mt, 0),
        as_share_of_world_emissions_pct=round(100 * law_cut_mt / float(w[LAST]), 1),
        effect_on_yearly_co2_rise_ppm=round(law_cut_mt / 1000 / 3.664 / 2.1247 * stays_in_air, 3),
        yearly_co2_rise_last_10yr_mean_ppm=round(float(gr.loc[LAST - 9:LAST].mean()), 2),
        yearly_co2_rise_last_10yr_sd_ppm=round(float(gr.loc[LAST - 9:LAST].std()), 2)))

findings = dict(last_year=LAST, consumption_last_year=CONS_LAST, gdp_last_year=GDP_LAST,
                progress=progress,
                targets=dict(countries_matched=int(len(nz)), by_status_and_horizon={g: {k: round(v, 1) if isinstance(v, float) else v for k, v in r.items()} for g, r in target_rows.items()},
                             largest_emitters_with_long_term_target_in_law=law_top.round(1).to_dict("index"),
                             in_law_long_term_peak_before_2015=int((law.peak_year < 2015).sum()),
                             in_law_long_term_with_peak=int(len(law))),
                world_fossil_gtco2=world_tbl,
                world_change_since_2015_pct=round(100 * float(w[LAST] / w[2015] - 1), 1),
                status_counts=status.to_dict("index"),
                since_2015_mt=dict(sum_of_cuts=round(float(since2015[since2015 < 0].sum()), 0),
                                   sum_of_increases=round(float(since2015[since2015 > 0].sum()), 0),
                                   international_transport_and_residual=round(shipping_etc, 0),
                                   world_net=round(float(w[LAST] - w[2015]), 0)),
                biggest_cuts_since_2015=since2015.nsmallest(10).round(0).to_dict(),
                biggest_increases_since_2015=since2015.nlargest(10).round(0).to_dict(),
                produced_vs_consumed=PC.round(1).to_dict("index"),
                decoupling=dict(since=y0, to=GDP_LAST, countries_tested=int(ok.sum()),
                                gdp_up_and_produced_co2_down=int(len(both)),
                                of_which_consumed_co2_also_down=int(len(both_cons)),
                                their_share_of_world_co2_pct=round(100 * float(co2.loc[LAST, both.index].sum() / w[LAST]), 1)),
                covid_test=covid, stabilisation_arithmetic=stabilise, co2_growth_ppm_per_yr_by_decade=decade)
(OUT / "findings_net_zero.json").write_text(json.dumps(findings, indent=1), encoding="utf-8")

pd.set_option("display.width", 240); pd.set_option("display.max_columns", 30); pd.set_option("display.max_rows", 60)
print("world fossil CO2, GtCO2:", world_tbl, f"| since 2015: {findings['world_change_since_2015_pct']:+.1f}%")
print("\n--- countries emitting >=5 MtCO2/yr, by where they stand ---"); print(status)
print("\nsince 2015, MtCO2:", findings["since_2015_mt"])
print("biggest cuts:", findings["biggest_cuts_since_2015"])
print("biggest increases:", findings["biggest_increases_since_2015"])
cols = ["peak_year", "peak_mt", "recent_mt", "change_since_peak_pct", "change_1990_pct", "per_capita_t", "share_of_world_pct"]
print("\n--- the ten largest emitters + Poland ---")
print(T.loc[list(T.sort_values("recent_mt", ascending=False).head(10).index) + ["Poland"], cols].round(1).to_string())
print(f"\n--- produced inside the country vs embodied in what it consumes, 1990 -> {CONS_LAST} (MtCO2) ---"); print(PC.round(1).to_string())
print(f"\n--- GDP up and CO2 down, {y0}-{GDP_LAST} ---"); print(findings["decoupling"])
print("\n--- 2020: the only sharp global drop ---"); print(covid)
print("CO2 growth by decade, ppm/yr:", decade)
print("stabilisation arithmetic:", stabilise)
print(f"\n--- target status (Net Zero Tracker via OWID) against emissions, {len(nz)} countries ---")
print(targets.map(lambda v: round(v, 1) if isinstance(v, float) else v).to_string())
print(f"\n--- largest emitters with a long-term target in law (peak before 2015: {(law.peak_year < 2015).sum()} of {len(law)}) ---")
print(law_top.round(1).to_string())
print("\n--- furthest below their own peak (emitters of 20 Mt or more); world per person:", progress["world_per_capita_t"], "t ---")
print(furthest.round(1).to_string())
print("\n--- countries that declare net zero achieved ---"); print(self_declared.round(2).to_string())
print("\n--- what the 'in law' group's cuts mean for the air ---"); print(progress["effect_in_the_air"])
