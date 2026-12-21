#!/usr/bin/env python3
"""What clearing forest does to the temperature of that spot - satellite, by latitude.

Source: Duveiller, Hooker & Cescatti 2018 (JRC). This is the authors' DERIVED
product, not raw pixels: they compared neighbouring 0.05-degree MODIS pixels
that share the same background climate but differ in vegetation, and published
the difference per 1-degree cell and month for 2008-2012. So this script
re-summarises one published estimate; it does not test it against raw data. A transition code is "origin class, destination class": 13 is
forest -> crops and grasses, 12 forest -> shrubland, 14 forest -> savanna.
A positive value means the cleared surface is warmer than the forest.

What this is and is not:
  * land SURFACE temperature (the skin of the ground or canopy), not the 2 m
    air temperature a weather station reads; surface contrasts are larger
  * clear-sky only: the satellite sees the surface when there is no cloud
  * the local, direct effect of swapping the vegetation on a ~5 km patch. It
    contains no CO2 effect and no effect on the wider atmosphere.
  * the numbers describe converting a whole patch, not what happened to an
    average country

The published figures from Li et al. 2015 are listed only as a claim to test.
They rest on the same satellite sensor (MODIS Aqua) over different years with a
different method, so agreement is a reproduction, not an independent instrument.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.io import netcdf_file

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw" / "landsurface"
OUT = ROOT / "data" / "processed"
TRANSITIONS = {13: "forest -> crops/grass", 12: "forest -> shrubland", 14: "forest -> savanna"}
BANDS = [("north of 50N", 50, 90), ("20N-50N", 20, 50), ("20S-20N", -20, 20), ("20S-50S", -50, -20)]
SEASONS = {"annual": range(1, 13), "dec_feb": (12, 1, 2), "jun_aug": (6, 7, 8)}


def load(name):
    f = netcdf_file(RAW / f"{name}_IGBPgen.nc", "r", mmap=False)
    delta = f.variables[f"Delta_{name}"].data.astype("f8")  # (transition, month, lat, lon), K
    samples = f.variables[f"N_Delta_{name}"].data.astype("f8")  # 0.05-degree pixel pairs behind each value
    codes = [int(c) for c in f.variables["iTr"].data]
    lat, months = f.variables["lat"].data.copy(), [int(m) for m in f.variables["mon"].data]
    f.close()
    return delta, samples, codes, lat, months


day, n_day, codes, lat, months = load("LSTday")
night, n_night, codes_n, lat_n, _ = load("LSTnight")
assert codes == codes_n and (lat == lat_n).all(), "day and night files must share one grid"
assert months == list(range(1, 13))
fields = {"day": day, "night": night, "daily_mean": (day + night) / 2}  # NaN where either is missing
samples = {"day": n_day, "night": n_night, "daily_mean": np.fmin(n_day, n_night)}
area = np.cos(np.radians(lat))[:, None] * np.ones(day.shape[-1])       # relative cell area


def season_mean(x, wanted):
    """Mean over the wanted months, only for cells that have every one of them.

    Averaging whatever months happen to exist would turn a snowbound cell's
    "annual" value into a summer value.
    """
    sub = x[[months.index(m) for m in wanted]]
    return np.where(np.isfinite(sub).all(axis=0), sub.mean(axis=0), np.nan)


def stats(grid, lo, hi):
    keep = (lat[:, None] >= lo) & (lat[:, None] < hi) & np.isfinite(grid)
    v, w = grid[keep], area[keep]
    if v.size == 0:
        return dict(cells=0)
    return dict(cells=int(v.size), mean_k=float(np.average(v, weights=w)), median_k=float(np.median(v)),
                p25_k=float(np.percentile(v, 25)), p75_k=float(np.percentile(v, 75)),
                share_warmer_pct=float(100 * (v > 0).mean()))


rows = []
for code, label in TRANSITIONS.items():
    for fname, x in fields.items():
        for sname, wanted in SEASONS.items():
            grid = season_mean(x[codes.index(code)], wanted)
            for bname, lo, hi in BANDS:
                rows.append(dict(transition=label, code=code, quantity=fname, season=sname, band=bname, **stats(grid, lo, hi)))
bands = pd.DataFrame(rows)
bands.round(3).to_csv(OUT / "local_lst_by_band.csv", index=False)

# Robustness. Only about a fifth of the cells have night data in all 12 months, and a
# cell built from 3 pixel pairs counts as much as one built from 300. So the annual
# figure for the main transition is recomputed four ways and the spread is reported.
def band_mean(grid, weights, lo, hi):
    keep = (lat[:, None] >= lo) & (lat[:, None] < hi) & np.isfinite(grid) & (weights > 0)
    return float(np.average(grid[keep], weights=weights[keep])), int(keep.sum())


alt = {}
for fname, x in fields.items():
    x13 = x[codes.index(13)]
    have = np.isfinite(x13)
    n_months = have.sum(axis=0)
    mean_of_available = np.where(have, x13, 0).sum(axis=0) / np.maximum(n_months, 1)
    pairs = np.where(have, np.nan_to_num(samples[fname][codes.index(13)]), 0).sum(axis=0)
    full, half = np.where(n_months == 12, mean_of_available, np.nan), np.where(n_months >= 6, mean_of_available, np.nan)
    for bname, lo, hi in BANDS:
        monthly = [band_mean(x13[m], area, lo, hi) for m in range(12)]
        ways = {"all_12_months_by_area": band_mean(full, area, lo, hi),
                "all_12_months_by_pixel_pairs": band_mean(full, area * pairs, lo, hi),
                "at_least_6_months_by_area": band_mean(half, area, lo, hi),
                "monthly_band_means": (float(np.mean([v for v, _ in monthly])), min(c for _, c in monthly))}
        values = [v for v, _ in ways.values()]
        alt[f"{bname} | {fname}"] = dict(lowest_k=round(min(values), 2), highest_k=round(max(values), 2),
                                         **{k: [round(v, 2), c] for k, (v, c) in ways.items()})

# 10-degree profile for the main transition (forest -> crops/grass), annual
prof = []
for lo in range(-50, 70, 10):
    r = dict(lat_from=lo, lat_to=lo + 10)
    for fname, x in fields.items():
        s = stats(season_mean(x[codes.index(13)], SEASONS["annual"]), lo, lo + 10)
        r[f"{fname}_mean_k"], r[f"{fname}_cells"] = s.get("mean_k"), s["cells"]
    prof.append(r)
profile = pd.DataFrame(prof)
profile.round(3).to_csv(OUT / "local_lst_by_latitude10.csv", index=False)

# where in the northern hemisphere does clearing stop warming the surface on average?
north = profile[(profile.lat_from >= 0) & (profile.daily_mean_cells >= 20)].reset_index(drop=True)
flip = None
for i in range(1, len(north)):
    a, b = north.daily_mean_mean_k[i - 1], north.daily_mean_mean_k[i]
    if a > 0 >= b:
        flip = float(north.lat_from[i - 1] + 5 + 10 * a / (a - b))  # linear between band centres
        break

# claim to test: Li et al. 2015 (Nat Commun 6:6603), Supplementary Table 1, annual LST,
# published as forest minus open land; the sign is flipped here to "effect of clearing"
LI_2015 = {"north of 50N": dict(day=-0.51, night=-1.08, daily_mean=-0.79),
           "20N-50N": dict(day=1.82, night=-1.29, daily_mean=0.27),
           "20S-20N": dict(day=4.40, night=0.42, daily_mean=2.41),
           "20S-50S": dict(day=3.02, night=-1.08, daily_mean=0.97)}
main = bands[(bands.code == 13) & (bands.season == "annual")].set_index(["band", "quantity"])
compare = [dict(band=b, quantity=q, this_file_mean_k=round(float(main.loc[(b, q), "mean_k"]), 2),
                li_2015_k=v, same_sign=bool(np.sign(main.loc[(b, q), "mean_k"]) == np.sign(v)))
           for b, qs in LI_2015.items() for q, v in qs.items()]

pick = lambda code, season: (bands[(bands.code == code) & (bands.season == season)]
                             .set_index(["band", "quantity"]).round(2)
                             [["cells", "mean_k", "median_k", "p25_k", "p75_k", "share_warmer_pct"]])
findings = dict(
    source="Duveiller, Hooker & Cescatti 2018, Scientific Data, doi:10.1038/sdata.2018.14 (CC0); MODIS Aqua, 2008-2012",
    measures="land surface temperature difference between neighbouring pixels, K; positive = cleared land warmer than forest",
    not_measured=["2 m air temperature", "cloudy conditions", "any CO2 effect", "effects beyond the cleared patch"],
    forest_to_crops_grass_annual={f"{b} | {q}": r.to_dict() for (b, q), r in pick(13, "annual").iterrows()},
    forest_to_crops_grass_annual_four_ways=alt,
    forest_to_crops_grass_dec_feb={f"{b} | {q}": r.to_dict() for (b, q), r in pick(13, "dec_feb").iterrows()},
    forest_to_crops_grass_jun_aug={f"{b} | {q}": r.to_dict() for (b, q), r in pick(13, "jun_aug").iterrows()},
    other_transitions_annual_daily_mean_k={
        TRANSITIONS[c]: {b: round(float(v), 2) for b, v in
                         bands[(bands.code == c) & (bands.season == "annual") & (bands.quantity == "daily_mean")]
                         .set_index("band").mean_k.items()} for c in (12, 14)},
    profile_10deg_annual=profile.round(2).to_dict("records"),
    northern_latitude_where_daily_mean_effect_changes_sign=None if flip is None else round(flip, 1),
    claim_to_test_li_2015=compare,
)
(OUT / "findings_local_temperature.json").write_text(json.dumps(findings, indent=1), encoding="utf-8")

pd.set_option("display.width", 240); pd.set_option("display.max_columns", 30)
for season in SEASONS:
    print(f"\n--- forest -> crops/grass, {season}: surface temperature change, K (positive = warmer after clearing) ---")
    print(pick(13, season).to_string())
print("\n--- robustness: annual figure four ways, [K, cells] ---")
print(pd.DataFrame(alt).T.to_string())
print("\n--- annual daily-mean effect, other transitions (K) ---")
print(json.dumps(findings["other_transitions_annual_daily_mean_k"], indent=1))
print("\n--- 10-degree profile, forest -> crops/grass, annual (K) ---")
print(profile.round(2).to_string(index=False))
print("\nnorthern latitude where the daily-mean effect changes sign:", findings["northern_latitude_where_daily_mean_effect_changes_sign"])
print("\n--- against the published claim (Li et al. 2015, different years and method, same sensor) ---")
print(pd.DataFrame(compare).to_string(index=False))
