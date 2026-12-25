#!/usr/bin/env python3
"""Where does the emitted carbon go? A budget built from measurements.

Claim under test (H1): "there are enough trees to absorb the CO2 we emit".
What H1 predicts: CO2 in the air stops rising, i.e. atmospheric growth ~ 0.
What would refute it: CO2 in the air keeps rising by a large share of emissions.

Three independent inputs:
  1. CO2 in the air       - measured (NOAA GML flask / in-situ network)
  2. O2 in the air        - measured (Scripps O2 Program), used to split the
                            uptake between land plants and the ocean
  3. emissions            - reported fossil-fuel statistics by fuel, plus a
                            MODELLED land-use-change term (flagged as such)

The O2 split follows Keeling & Shertz (1992) / Manning & Keeling (2006):
burning consumes O2 in a fixed ratio per fuel, plants growing release O2,
and CO2 dissolving in the ocean does not touch O2 at all. So

    dCO2 = F - O - B          (F fossil carbon, O ocean uptake, B net land uptake)
    dO2  = -sum(a_fuel * F_fuel) + a_B * B + Z

The ratios are combustion stoichiometry, not climate modelling:
CH4 + 2 O2 -> CO2 + 2 H2O gives 2.0 for pure methane, C + O2 -> CO2 gives 1.0
for pure carbon; real fuels sit in between (Keeling 1988).
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"
OUT.mkdir(parents=True, exist_ok=True)

MOL_AIR = 1.769e20          # mol of dry air in the atmosphere
GTC_PER_PPM = MOL_AIR * 1e-6 * 12.011 / 1e15   # = 2.125 GtC per ppm CO2
X_O2 = 0.2094               # O2 mole fraction used by the Scripps O2 scale
MOL_O2_PER_MEG = X_O2 * 1e-6 * MOL_AIR
GTCO2_PER_GTC = 44.009 / 12.011
MOL_PER_GTC = 1e15 / 12.011
# O2 consumed per CO2 produced (mol/mol)
ALPHA = dict(coal_co2=1.17, oil_co2=1.44, gas_co2=1.95, flaring_co2=1.98,
             cement_co2=0.0, other_industry_co2=0.0)
ALPHA_B = 1.10              # land biosphere


def noaa_csv(name):
    return pd.read_csv(RAW / "co2" / name, comment="#")


MIN_MONTHS = 9              # a yearly O2 mean needs readings in at least this many months


def scripps_o2(station):
    """Annual means of the seasonally adjusted readings, measured months only.

    The file also has columns whose gaps are filled from the publisher's fitted curve.
    They are not used: a filled month is not a measurement (until 25 December 2026 they were).
    """
    path = RAW / "o2" / f"monthly_o2_{station}.csv"
    lines = [ln for ln in path.read_text(encoding="utf-8", errors="replace").splitlines()
             if ln[:4].strip().isdigit()]
    df = pd.DataFrame([[x.strip() for x in ln.split(",")] for ln in lines]).iloc[:, :10]
    df.columns = ["yr", "mn", "xl", "date", "o2", "o2_sa", "fit", "fit_sa", "o2_fill", "o2_sa_fill"]
    df = df.apply(pd.to_numeric, errors="coerce")
    last_obs = df.loc[df.o2.notna(), "date"].max()          # the file extrapolates the fit past this
    df = df[df.date <= last_obs]
    n_obs = df.groupby("yr").o2_sa.count()
    ann = df.groupby("yr").o2_sa.mean()
    full = (df.groupby("yr").mn.count() == 12) & (n_obs >= MIN_MONTHS)
    return ann[full], n_obs[full]


def seasonal_amplitude(df, value, lo, hi):
    """Mean peak-to-trough swing of the detrended monthly cycle between years lo..hi."""
    s = df.set_index(pd.to_datetime(dict(year=df.year, month=df.month, day=15)))[value]
    detr = s - s.rolling(12, center=True, min_periods=12).mean()
    sub = detr[(detr.index.year >= lo) & (detr.index.year <= hi)].dropna()
    cyc = sub.groupby(sub.index.month).mean()
    return float(cyc.max() - cyc.min()), int(cyc.idxmax()), int(cyc.idxmin())


# ---------------------------------------------------------------- emissions
owid = pd.read_csv(RAW / "emissions" / "owid-co2-data.csv")
w = owid[owid.country == "World"].set_index("year")
fuels = list(ALPHA)
em = pd.DataFrame({
    "fossil_gtc": w.co2 / 1000 / GTCO2_PER_GTC,
    "luc_gtc_modelled": w.land_use_change_co2 / 1000 / GTCO2_PER_GTC,
})
assert abs(w.loc[2000:2024, fuels].sum(axis=1) - w.loc[2000:2024, "co2"]).max() < 1, "fuel parts must sum to total"

# ---------------------------------------------------------------- CO2 in the air
gl_ann = noaa_csv("co2_annmean_gl.csv").set_index("year")["mean"]
gl_gr = noaa_csv("co2_gr_gl.csv").set_index("year")["ann inc"]
budget = em.join(gl_gr.rename("atm_growth_ppm"), how="inner")
budget["atm_growth_gtc"] = budget.atm_growth_ppm * GTC_PER_PPM
budget["emitted_gtc"] = budget.fossil_gtc + budget.luc_gtc_modelled
budget["absorbed_by_nature_gtc"] = budget.emitted_gtc - budget.atm_growth_gtc
budget["airborne_fraction"] = budget.atm_growth_gtc / budget.emitted_gtc
budget["airborne_fraction_fossil_only"] = budget.atm_growth_gtc / budget.fossil_gtc
budget.round(4).to_csv(OUT / "carbon_budget_annual.csv")

periods = [(1960, 1969), (1970, 1979), (1980, 1989), (1990, 1999), (2000, 2009), (2010, 2019), (2015, 2024)]
dec = pd.DataFrame([budget.loc[a:b].mean().rename(f"{a}-{b}") for a, b in periods])
dec.round(3).to_csv(OUT / "carbon_budget_by_period.csv")

# ---------------------------------------------------------------- O2 split
stations = {s: scripps_o2(s) for s in ("alt", "ljo", "cgo", "mlo", "spo")}
o2 = pd.DataFrame({s: v[0] for s, v in stations.items()})
o2["global3"] = o2[["alt", "ljo", "cgo"]].mean(axis=1, skipna=False)   # Scripps' own global proxy
o2.round(2).to_csv(OUT / "o2_annual_per_meg.csv")
o2_trend = {s: round(float(np.polyfit(o2[s].dropna().index, o2[s].dropna(), 1)[0]), 2) for s in o2}


def o2_partition(a, b, z_mol_per_yr=0.0, alpha_b=ALPHA_B, scale_f=1.0):
    """Mean fluxes between the annual means of year a and year b (GtC/yr)."""
    yrs = b - a
    wgt = pd.Series(1.0, index=range(a, b + 1)); wgt[a] = wgt[b] = 0.5      # mid-year to mid-year
    f_mol = (w.loc[a:b, fuels].mul(wgt, axis=0) / 1000 / GTCO2_PER_GTC * MOL_PER_GTC * scale_f).sum()
    o2_burn = sum(ALPHA[k] * f_mol[k] for k in fuels)
    d_o2 = (o2.global3[b] - o2.global3[a]) * MOL_O2_PER_MEG
    d_co2 = (gl_ann[b] - gl_ann[a]) * 1e-6 * MOL_AIR
    land = (d_o2 + o2_burn - z_mol_per_yr * yrs) / alpha_b
    ocean = f_mol.sum() - d_co2 - land
    g = lambda mol: mol / MOL_PER_GTC / yrs
    return dict(fossil=g(f_mol.sum()), atm=g(d_co2), net_land=g(land), ocean=g(ocean),
                d_o2_per_meg_yr=(o2.global3[b] - o2.global3[a]) / yrs,
                o2_drop_vs_burn=-d_o2 / o2_burn)


split = {}
for a, b in [(1991, 2000), (2000, 2010), (2010, 2020), (2015, 2025)]:
    if a not in o2.global3.dropna().index or b not in o2.global3.dropna().index:
        continue
    base = o2_partition(a, b)
    lands = [o2_partition(a, b, z, ab, sf)["net_land"]
             for z in (0.0, 0.5e14, 1.0e14) for ab in (1.05, 1.10) for sf in (0.95, 1.0, 1.05)]
    base["net_land_range"] = [min(lands), max(lands)]
    base["luc_modelled"] = float(em.luc_gtc_modelled.loc[a + 1:b].mean())
    split[f"{a}-{b}"] = {k: (np.round(v, 2).tolist() if isinstance(v, list) else round(float(v), 3))
                         for k, v in base.items()}

# ---------------------------------------------------------------- the planet breathing
mlo = noaa_csv("co2_mm_mlo.csv").rename(columns={"average": "v"})
insitu = {}
for code in ("brw", "spo"):
    d = pd.read_csv(RAW / "co2" / f"co2_{code}_surface-insitu_1_ccgg_MonthlyData.txt", comment="#", sep=r"\s+")
    d = d[d.value > 0]
    insitu[code] = d.rename(columns={"value": "v"})
breath = {}
for name, d, lat in (("Utqiagvik (Barrow) 71N", insitu["brw"], 71.3), ("Mauna Loa 20N", mlo, 19.5),
                     ("South Pole 90S", insitu["spo"], -90.0)):
    row = {}
    for lo, hi in ((1976, 1985), (2015, 2024)):
        amp, mx, mn = seasonal_amplitude(d, "v", lo, hi)
        row[f"{lo}-{hi}"] = dict(swing_ppm=round(amp, 2), peak_month=mx, trough_month=mn)
    breath[name] = row

# ---------------------------------------------------------------- report
last = int(budget.index.max())
ten = budget.loc[2015:2024].mean()
findings = dict(
    constants=dict(gtc_per_ppm=round(GTC_PER_PPM, 4), mol_o2_per_per_meg=MOL_O2_PER_MEG),
    co2_ppm=dict(first_year=int(gl_ann.index.min()), first=float(gl_ann.iloc[0]),
                 last_year=int(gl_ann.index.max()), last=float(gl_ann.iloc[-1])),
    mean_2015_2024=ten.round(5).to_dict(),
    latest_year={"year": last, **budget.loc[last].round(3).to_dict()},
    years_with_falling_co2=int((budget.atm_growth_ppm <= 0).sum()),
    years_total=int(len(budget)),
    by_period=dec.round(3).to_dict("index"),
    o2_trend_per_meg_per_year=o2_trend,
    o2_station_years={s: [int(v[0].index.min()), int(v[0].index.max())] for s, v in stations.items()},
    o2_split_gtc_per_year=split,
    seasonal_breathing=breath,
)
(OUT / "findings_carbon_budget.json").write_text(json.dumps(findings, indent=1), encoding="utf-8")

pd.set_option("display.width", 220); pd.set_option("display.max_columns", 30)
print(f"1 ppm CO2 = {GTC_PER_PPM:.4f} GtC")
print(f"CO2 global mean: {gl_ann.index.min()} {gl_ann.iloc[0]:.2f} ppm -> {gl_ann.index.max()} {gl_ann.iloc[-1]:.2f} ppm")
print(f"years with CO2 falling or flat: {findings['years_with_falling_co2']} of {len(budget)} ({budget.index.min()}-{last})")
print("\n--- budget by period (GtC/yr; LUC term is modelled) ---")
print(dec[["fossil_gtc", "luc_gtc_modelled", "emitted_gtc", "atm_growth_gtc", "absorbed_by_nature_gtc",
           "airborne_fraction", "airborne_fraction_fossil_only"]].round(2))
print("\n--- last 6 years ---")
print(budget.loc[last - 5:, ["fossil_gtc", "luc_gtc_modelled", "atm_growth_ppm", "atm_growth_gtc",
                              "absorbed_by_nature_gtc", "airborne_fraction"]].round(2))
print("\n--- O2 trend by station (per meg / yr) ---"); print(o2_trend, {s: findings["o2_station_years"][s] for s in o2_trend if s != "global3"})
print("\n--- O2-based split (GtC/yr), Z=0, alpha_B=1.10 ---")
print(pd.DataFrame(split).T)
print("\n--- seasonal swing of CO2 (ppm) ---")
for k, v in breath.items():
    print(f"  {k:24s}", v)
