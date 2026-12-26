#!/usr/bin/env python3
"""Assemble the series and headline numbers that the portfolio page draws.

No new analysis happens here. Every table comes from data/processed (written by
scripts 01-07) or is a raw series that needs only a unit change or a new zero
point. Run after 01-07.

Usage:  python scripts/08_export_site_data.py [folder for research-data.js]
Always writes data/processed/site_research_data.json.
"""
import json
import re
import sys
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
P = ROOT / "data" / "processed"
GTC_PER_MTCO2 = 1 / 3664.0


def findings(name):
    return json.loads((P / f"findings_{name}.json").read_text(encoding="utf-8"))


def yearly(s, nd=2):
    """Like pts(), but a missing year stays in as an empty point, so a chart line breaks there."""
    s = s.dropna()
    return [[int(y), round(float(v), nd) if v == v else None] for y, v in s.reindex(range(int(s.index.min()), int(s.index.max()) + 1)).items()]


def pts(s, nd=2):
    """Series -> [[x, y], ...] with missing values dropped."""
    s = s.dropna()
    return [[int(i) if float(i).is_integer() else round(float(i), 3), round(float(v), nd)] for i, v in s.items()]


A = pd.read_csv(P / "annual_series.csv", index_col=0)

# ---------------------------------------------------------------- temperature
# HadCRUT5 global mean, moved to the 1850-1900 mean so it reads as "warming since
# the early industrial period", the reference the existing temperature page uses.
temp = A.temp_global_c.dropna()
temp = temp - temp.loc[1850:1900].mean()

# ---------------------------------------------------------------- CO2 in the air
mlo = pd.read_csv(RAW / "co2" / "co2_annmean_mlo.csv", comment="#").set_index("year")["mean"]
lines = (RAW / "co2" / "law2006.txt").read_text(encoding="latin-1").splitlines()
a = next(i for i, l in enumerate(lines) if l.strip() == "2. CO2 by Core")
b = next(i for i, l in enumerate(lines) if l.strip() == "3. CO2 by Age")
ice_rows = []
for l in lines[a:b]:
    m = re.match(r"^(DSS|DE08-2|DE08|DSSW20K firn)\s+(\d{1,4}(?:\.\d)?)\s+(\d{3}\.\d)", l)   # air in ice and firn, not the Cape Grim station; some ages are whole years
    if m:
        ice_rows.append((float(m.group(2)), float(m.group(3))))
if len(ice_rows) != 220:                 # 104 DSS, 89 DE08, 19 DE08-2, 8 DSSW20K firn
    raise SystemExit(f"Law Dome table not parsed as expected: {len(ice_rows)} samples")
ice_co2 = pd.DataFrame(ice_rows, columns=["age", "ppm"]).sort_values("age")
ice_co2_1850 = ice_co2[ice_co2.age >= 1850]
co2_1850 = ice_co2[(ice_co2.age >= 1845) & (ice_co2.age <= 1855)].ppm      # samples dated within 5 years of 1850

# ---------------------------------------------------------------- emissions since 1850
o = pd.read_csv(RAW / "emissions" / "owid-co2-data.csv", usecols=["country", "year", "co2", "land_use_change_co2"])
w = o[o.country == "World"].set_index("year")
fossil = (w.co2 * GTC_PER_MTCO2).loc[1850:2025]
luc = (w.land_use_change_co2 * GTC_PER_MTCO2).loc[1850:2025]
budget = pd.read_csv(P / "carbon_budget_annual.csv", index_col=0)
if abs(fossil[2025] - budget.fossil_gtc[2025]) > 0.01:
    raise SystemExit("long-run fossil series disagrees with the carbon budget table")

# ---------------------------------------------------------------- sea level
alt = pd.read_csv(P / "altimetry_gmsl_annual_mm.csv", index_col=0).gmsl_mm
alt = alt - alt.loc[1993:2012].mean()
named = pd.read_csv(P / "tide_gauges_named_annual_mm.csv", index_col=0)
GAUGES = {"BREST": "Brest", "CUXHAVEN 2": "Cuxhaven", "SAN FRANCISCO": "San Francisco",
          "NEW YORK (THE BATTERY)": "New York", "STOCKHOLM": "Stockholm", "FREMANTLE": "Fremantle"}
gauges = {}
for col, label in GAUGES.items():
    s = named[col].dropna()
    ref = s.loc[1993:2012]
    if len(ref) < 10:
        raise SystemExit(f"{col}: too few years in 1993-2012 to set a zero point")
    gauges[label] = yearly(s - ref.mean(), 0)
trends = pd.read_csv(P / "tide_gauge_trends_mm_yr.csv").trend_1950_on.dropna()
edges = np.arange(-10, 11, 1.0)
hist = np.histogram(trends.clip(-10, 9.999), bins=edges)[0]   # the two end bars also hold what lies beyond them; the page says so

# ---------------------------------------------------------------- ice
ice = pd.read_csv(P / "seaice_extent_mkm2.csv", index_col=0)
sheets = pd.read_csv(P / "icesheet_mass_monthly_gt.csv")
sheet_out = {}
for k in ("greenland", "antarctica"):
    s = sheets.set_index("decimal_year")[k]
    s = s - s.iloc[:12].mean()                      # zero = mean of the first 12 monthly values
    rows, prev = [], None
    for t, v in s.items():
        if prev is not None and t - prev > 0.5:     # the gap between the two satellite missions
            rows.append([round((t + prev) / 2, 3), None])
        rows.append([round(float(t), 3), round(float(v), 0)])
        prev = t
    sheet_out[k] = rows
IS = findings("ice_sealevel")

# ---------------------------------------------------------------- forests
fra = pd.read_csv(P / "fra_world.csv", index_col=0)
reg = pd.read_csv(P / "fra_regions.csv", index_col=0)
gfw = pd.read_csv(P / "gfw_world_annual.csv", index_col=0)
FAO, SAT = findings("forests_fao"), findings("forests_satellite")
years_fra = [1990, 2000, 2010, 2015, 2020, 2025]
regions = {r: [round(float(reg.loc[r, f"area_{y}_mha"]), 1) for y in years_fra] for r in reg.index if r != "WORLD"}
RISE, SAME = SAT["rise_by_cause"], FAO["deforestation_same_countries"]
# FAO's own world estimate of deforestation, million ha a year. The bulk file holds only what countries reported, so these
# are copied from the report, text and chart "Global annual rate of forest expansion and deforestation": https://openknowledge.fao.org/server/api/core/bitstreams/2dee6e93-1988-4659-aa89-30dd20b43b15/content/FRA-2025/key-findings.html
FAO_DEFORESTATION = {"1990-2000": 17.6, "2000-2015": 13.6, "2015-2025": 10.9}
FAO_EXPANSION = {"1990-2000": 6.95, "2000-2015": 9.88, "2015-2025": 6.78}
FAO_NET = {"1990-2000": FAO["world_net_mha_per_yr"]["1990-2000"], "2015-2025": FAO["world_net_mha_per_yr"]["2015-2025"],
           "2000-2015": round(float(fra.forest_mha[2015] - fra.forest_mha[2000]) / 15, 2)}
for k in FAO_NET:                                       # the copied figures must reproduce the net change in the raw file
    assert abs(FAO_EXPANSION[k] - FAO_DEFORESTATION[k] - FAO_NET[k]) < 0.1, k
SPLIT = SAT["fire_and_clearing"]
drivers = {c.replace("driver_", ""): [round(float(v), 2) for v in gfw[c]] for c in gfw.columns if c.startswith("driver_")}

# ---------------------------------------------------------------- cities
CITY = findings("cities")
SURF, AIR = CITY["surface"], {"day": CITY["air"]["TMAX"], "night": CITY["air"]["TMIN"]}
cs = pd.read_csv(P / "cities_surface.csv")
listed = cs[(cs.people.rank(ascending=False) <= 15) | cs.city.isin(["London", "Warsaw"])].sort_values("people", ascending=False)
city_numbers = {"city_n": CITY["cities_used"], "city_listed": len(listed)}
for b in ("day", "night"):
    s, a, chk = SURF[b]["city_minus_open"], AIR[b], SURF[b]
    span = lambda d: (min(v["mean"] for v in d.values()), max(v["mean"] for v in d.values()))
    city_numbers.update({
        f"city_{b}": s["mean"], f"city_{b}_lo": s["lo"], f"city_{b}_hi": s["hi"], f"city_{b}_above": s["above_zero"], f"city_{b}_below": s["n"] - s["above_zero"],
        f"air_{b}": a["mean"], f"air_{b}_lo": a["lo"], f"air_{b}_hi": a["hi"], f"air_{b}_n": a["n"], f"air_{b}_above": a["above_zero"],
        f"air_{b}_slope": a["slope_per_10pp"]["mean"], f"air_{b}_stations": a["city_stations"],
        f"built_{b}": chk["per_10pp_built"]["mean"], f"built_{b}_lo": span(chk["checks_per_10pp_built"])[0], f"built_{b}_hi": span(chk["checks_per_10pp_built"])[1],
        f"height_{b}": chk["per_5m_height"]["mean"], f"height_{b}_lo": span(chk["checks_per_5m_height"])[0], f"height_{b}_hi": span(chk["checks_per_5m_height"])[1],
        f"band_{b}_first": CITY["by_built_share"][b]["mean"][0], f"band_{b}_last": CITY["by_built_share"][b]["mean"][-1],
        f"hband_{b}_last": CITY["by_height"][b]["mean"][-1]})
city_numbers.update({"band_cities": CITY["by_built_share"]["day"]["cities"], "hband_cities": CITY["by_height"]["day"]["cities"]})
city_series = dict(
    two=[[k, b, d[b]["mean"], d[b]["lo"], d[b]["hi"]] for k, d in (("surface", {x: SURF[x]["city_minus_open"] for x in SURF}), ("air", AIR)) for b in ("day", "night")],
    list=[[r.city, r.city_pl, round(r.day, 1), round(r.night, 1)] for r in listed.itertuples()],
    built=dict(edges=CITY["by_built_share"]["edges_pct"], day=CITY["by_built_share"]["day"]["mean"], night=CITY["by_built_share"]["night"]["mean"]),
    height=dict(edges=CITY["by_height"]["edges_m"][1:6], day=CITY["by_height"]["day"]["mean"], night=CITY["by_height"]["night"]["mean"]))

# ---------------------------------------------------------------- forest change against warming, by country
cc = pd.read_csv(P / "country_forest_vs_warming.csv", index_col=0)
cc = cc.dropna(subset=["forest_pct_change_1990_2025", "warming_c_per_decade_1990_2025", "abs_lat"])
cc = cc[cc.forest_1990_kha >= 100]                 # same floor as 05_correlations.py: 100,000 ha of forest in 1990
CORR = findings("correlations")
xc = CORR["cross_country"][0]
if len(cc) != xc["n"]:
    raise SystemExit(f"country scatter has {len(cc)} rows, the correlation used {xc['n']}")
scatter = [[r["name"], round(float(r.forest_pct_change_1990_2025), 1), round(float(r.warming_c_per_decade_1990_2025), 3),
            round(float(r.abs_lat), 1)] for _, r in cc.iterrows()]

# ---------------------------------------------------------------- local surface temperature after clearing
LT = findings("local_temperature")
four = LT["forest_to_crops_grass_annual_four_ways"]
BANDS = ["north of 50N", "20N-50N", "20S-20N", "20S-50S"]
lst = {q: [[four[f"{band} | {q}"]["lowest_k"], four[f"{band} | {q}"]["highest_k"],
            int(LT["forest_to_crops_grass_annual"][f"{band} | {q}"]["cells"])] for band in BANDS]
       for q in ("day", "night", "daily_mean")}
prof = pd.read_csv(P / "local_lst_by_latitude10.csv")
profile = [[int(r.lat_from), int(r.lat_to),
            None if r.day_cells < 20 else round(float(r.day_mean_k), 2),
            None if r.night_cells < 20 else round(float(r.night_mean_k), 2),
            None if r.daily_mean_cells < 20 else round(float(r.daily_mean_mean_k), 2)] for r in prof.itertuples()]
winter = LT["forest_to_crops_grass_dec_feb"]
summer = LT["forest_to_crops_grass_jun_aug"]

# ---------------------------------------------------------------- wood
wood = pd.read_csv(P / "wood_world.csv", index_col=0)
cont = pd.read_csv(P / "wood_by_continent.csv", index_col=0)
W = findings("wood_use")
cg = W["carbon_gtc_low_mid_high"]
long_lived = [round(cg["sawnwood"][i] + cg["wood_based_panels"][i], 2) for i in (0, 2)]

# ---------------------------------------------------------------- correlations (same years, three ways)
ct = pd.read_csv(P / "correlations_time_series.csv")
ct = ct[ct.lag == 0]
TARGETS = ["arctic_ice_sept", "antarctic_ice_annual", "greenland_mass_gt", "antarctica_mass_gt", "sea_level_mm", "temp_global_c"]
corr = {}
for src in ("tree_cover_loss_mha", "PLACEBO_wood_panels"):
    rows = []
    for t in TARGETS:
        r = ct[(ct.a == src) & (ct.b == t)].iloc[0]
        rows.append([t, int(r.n), int(r["first"]), int(r["last"]), float(r.r_levels), float(r.r_detrended), float(r.r_yearly_change)])
    corr[src] = rows

# ---------------------------------------------------------------- net zero
NZ = findings("net_zero")
grp = pd.read_csv(P / "netzero_groups_annual_mt.csv", index_col=0)
grp_index = (100 * grp / grp.loc[2015]).round(1)
leaders = [[k, int(v["peak_year"]), v["change_since_peak_pct"], v["consumed_change_1990_pct"], v["per_capita_t"]]
           for k, v in NZ["progress"]["furthest_below_peak_among_emitters_of_20mt_or_more"].items()]
leaders = [[r[0], r[1], r[2], None if r[3] is None or r[3] != r[3] else r[3], r[4]] for r in leaders]
pvc = [[k, v["produced_change_pct"], v["consumed_change_pct"]] for k, v in NZ["produced_vs_consumed"].items()]
air = NZ["progress"]["effect_in_the_air"]
status = NZ["targets"]["by_status_and_horizon"]

# ---------------------------------------------------------------- the same window for every series
# Change between the mean of the first five years of a window and the mean of the last
# five years of data (to 2025). A series that does not reach back to the start of the
# window gets no number: that blank is the finding.
WINDOWS = [1850, 1959, 1979, 1993, 2002]


def change(s, y0, last=2025, k=5):
    s = s.dropna()
    s = s[s.index <= last]
    if s.index.min() > y0:
        return None
    return float(s.iloc[-k:].mean() - s.loc[y0:y0 + k - 1].mean())


sheets_annual = pd.read_csv(P / "icesheet_mass_annual_gt.csv", index_col=0)
co2_change_1850 = float(mlo.loc[2021:2025].mean() - co2_1850.mean())
series_for_windows = [
    ("temp", temp, 2), ("co2", mlo, 1), ("fossil", fossil, 2), ("arctic_sept", ice.N_09, 2),
    ("antarctic_feb", ice.S_02, 2), ("sea_level_sat", alt, 0), ("tree_loss", A.tree_cover_loss_mha, 1),
    ("greenland", sheets_annual.greenland, 0), ("antarctica", sheets_annual.antarctica, 0),
]
windows = []
for key, s, nd in series_for_windows:
    s = s.dropna()
    cells = [None if change(s, y0) is None else round(change(s, y0), nd) for y0 in WINDOWS]
    if key == "co2":
        cells[0] = round(co2_change_1850, 1)          # ice-core samples dated 1845-1855 against Mauna Loa 2021-2025
    row = dict(key=key, first=int(s.index.min()), last=int(min(s.index.max(), 2025)), change=cells)
    if key == "co2":
        row.update(first=1850, note="ice_before_1959")
    windows.append(row)
windows.append(dict(key="forest_area", first=1990, last=2025,
                    change=[None, None, None, None, None],
                    whole_record=round(float(fra.forest_mha[2025] - fra.forest_mha[1990]), 0)))

# ---------------------------------------------------------------- headline numbers used in the text
CB = findings("carbon_budget")
m = CB["mean_2015_2024"]
n09, s02 = IS["sea_ice"]["N_09"], IS["sea_ice"]["S_02"]
tg = IS["tide_gauges"]
comp = [v["trend_1993_2024_mm_yr"] for v in tg["simple_composite_test"].values()]
ant, grn = IS["ice_sheets"]["antarctica"], IS["ice_sheets"]["greenland"]
tc = [r for r in corr["tree_cover_loss_mha"]]
law = status["In law, long-term (2040+)"]
pol = status["In policy document, long-term (2040+)"]
numbers = {
    "temp_2025": round(float(temp[2025]), 2), "temp_2024": round(float(temp[2024]), 2),
    "co2_1850": round(float(co2_1850.mean()), 0), "co2_1850_samples": int(len(co2_1850)),
    "co2_1959": round(float(mlo[1959]), 0), "co2_2025": round(float(mlo[2025]), 0),
    "ice_samples_since_1850": int(len(ice_co2_1850)),
    "fossil_1850": round(float(fossil[1850]), 2), "fossil_1959": round(float(fossil[1959]), 1), "fossil_2025": round(float(fossil[2025]), 1),
    "luc_2025": round(float(luc[2025]), 1),
    "emitted_2015_2024": round(m["emitted_gtc"], 1), "air_2015_2024": round(m["atm_growth_gtc"], 1),
    "absorbed_2015_2024": round(m["absorbed_by_nature_gtc"], 1), "airborne_pct": round(100 * m["airborne_fraction"], 0),
    "years_co2_rose": CB["years_total"] - CB["years_with_falling_co2"], "years_total": CB["years_total"],
    "o2_low_pct": round(100 * min(v["o2_drop_vs_burn"] for v in CB["o2_split_gtc_per_year"].values()), 0),
    "o2_high_pct": round(100 * max(v["o2_drop_vs_burn"] for v in CB["o2_split_gtc_per_year"].values()), 0),
    "forest_1990": round(float(fra.forest_mha[1990]), 0), "forest_2025": round(float(fra.forest_mha[2025]), 0),
    "forest_change_pct": round(100 * float(fra.forest_mha[2025] / fra.forest_mha[1990] - 1), 1),
    "forest_net_1990s": FAO["world_net_mha_per_yr"]["1990-2000"], "forest_net_2015_2025": FAO["world_net_mha_per_yr"]["2015-2025"],
    "natural_change": round(float(fra.natural_mha_panel[2025] - fra.natural_mha_panel[1990]), 0),
    "planted_change": round(float(fra.planted_mha_panel[2025] - fra.planted_mha_panel[1990]), 0),
    "loss_2001_2010": SAT["mean_2001_2010"], "loss_2016_2025": SAT["mean_2016_2025"],
    "loss_pct_of_2000": SAT["loss_pct_of_2000_cover"],
    "driver_agri": SAT["drivers_share_2001_2025_pct"]["Permanent agriculture"], "driver_fire": SAT["drivers_share_2001_2025_pct"]["Wildfire"],
    "driver_logging": SAT["drivers_share_2001_2025_pct"]["Logging"], "driver_fire_2025": SAT["drivers_share_2025_pct"]["Wildfire"],
    "rise_total": RISE["rise_mha_per_yr"], **{f"rise_{k}_pct": v for k, v in RISE["share_pct"].items()},
    "rise_fire_lo": RISE["share_pct_if_late_is_2016_2020"]["fire"], "rise_fire_hi": RISE["share_pct_if_late_is_2021_2025"]["fire"],
    "rise_fire_yearly": RISE["fire_share_pct_yearly_umd_series"],
    "perm_early": RISE["mean_2001_2010"]["permanent"], "perm_late": RISE["mean_2016_2025"]["permanent"],
    "shifting_2012": RISE["shifting_by_year"]["2012"], "shifting_2014": RISE["shifting_by_year"]["2014"],
    "fao_def_1990s": FAO_DEFORESTATION["1990-2000"], "fao_def_2000_2015": FAO_DEFORESTATION["2000-2015"], "fao_def_2015_2025": FAO_DEFORESTATION["2015-2025"],
    "fao_new_1990s": FAO_EXPANSION["1990-2000"], "fao_new_2000_2015": FAO_EXPANSION["2000-2015"], "fao_new_2015_2025": FAO_EXPANSION["2015-2025"],
    **{f"fao_turnover_{n}": round(FAO_EXPANSION[k] + FAO_DEFORESTATION[k], 1)
       for n, k in (("1990s", "1990-2000"), ("2000_2015", "2000-2015"), ("2015_2025", "2015-2025"))},
    **city_numbers,
    "fire_first": SPLIT["by_period_mha_per_yr"]["2001-2005"]["fire"], "fire_last": SPLIT["by_period_mha_per_yr"]["2021-2025"]["fire"],
    "perm_first": SPLIT["by_period_mha_per_yr"]["2001-2005"]["permanent"], "perm_last": SPLIT["by_period_mha_per_yr"]["2021-2025"]["permanent"],
    "perm_peak": SPLIT["by_period_mha_per_yr"]["2016-2020"]["permanent"],
    **{f"use_{k}_mha": v for k, v in SPLIT["permanent_use_mha"].items()}, **{f"use_{k}_pct": v for k, v in SPLIT["permanent_use_pct"].items()},
    "towns_pct_of_loss": SPLIT["towns_roads_pct_of_all_loss"],
    "towns_first": SPLIT["towns_roads_by_period"]["2001-2005"], "towns_last": SPLIT["towns_roads_by_period"]["2021-2025"],
    "fao_same_n": SAME["countries"], "fao_same_1990s": SAME["deforestation_mha_per_yr"]["1990-2000"],
    "fao_same_2015_2025": round((SAME["deforestation_mha_per_yr"]["2015-2020"] + SAME["deforestation_mha_per_yr"]["2020-2025"]) / 2, 2),
    "forest_net_2000_2015": round(float(fra.forest_mha[2015] - fra.forest_mha[2000]) / 15, 2),
    "scatter_n": xc["n"], "scatter_pearson": xc["pearson"][0], "scatter_spearman": xc["spearman"][0],
    "scatter_x_lat": xc["x_vs_abs_latitude"][0], "scatter_y_lat": xc["y_vs_abs_latitude"][0],
    "scatter_partial": xc["partial_given_latitude"][0], "scatter_partial_p": xc["partial_given_latitude"][1],
    "lst_tropics_lo": lst["daily_mean"][2][0], "lst_tropics_hi": lst["daily_mean"][2][1],
    "lst_mid_lo": lst["daily_mean"][1][0], "lst_mid_hi": lst["daily_mean"][1][1],
    "lst_north_lo": lst["daily_mean"][0][0], "lst_north_hi": lst["daily_mean"][0][1],
    "lst_tropics_day_lo": lst["day"][2][0], "lst_tropics_day_hi": lst["day"][2][1],
    "lst_north_winter_day": winter["north of 50N | day"]["mean_k"], "lst_north_summer_day": summer["north of 50N | day"]["mean_k"],
    "wood_fuel_share": round(float(wood.wood_fuel_share_pct.iloc[-1]), 1), "wood_last_year": int(wood.index.max()),
    "wood_total": round(float(wood.roundwood.iloc[-1]), 0), "wood_fuel_africa": round(float(cont.wood_fuel_share_pct["Africa"]), 0),
    "wood_fuel_europe": round(float(cont.wood_fuel_share_pct["Europe"]), 0),
    "long_lived_lo": long_lived[0], "long_lived_hi": long_lived[1], "fossil_2015_2024": round(m["fossil_gtc"], 1),
    "corr_levels_arctic": tc[0][4], "corr_detr_arctic": tc[0][5], "corr_diff_arctic": tc[0][6],
    "placebo_levels_arctic": corr["PLACEBO_wood_panels"][0][4], "placebo_levels_sea": corr["PLACEBO_wood_panels"][4][4],
    "corr_levels_sea": tc[4][4], "corr_detr_sea": tc[4][5],
    "arctic_pct_decade": n09["trend_1979_2026"]["pct_per_decade_vs_1981_2010"], "arctic_record_year": n09["record_low"][0],
    "arctic_record": n09["record_low"][1], "arctic_latest": n09["latest"], "arctic_1979": round(float(ice.N_09[1979]), 2),
    "arctic_since_2007": n09["start_year_sensitivity"]["2007"]["mkm2_per_decade"], "arctic_since_2007_se": n09["start_year_sensitivity"]["2007"]["se"],
    "arctic_since_2000": n09["start_year_sensitivity"]["2000"]["mkm2_per_decade"], "arctic_since_2000_se": n09["start_year_sensitivity"]["2000"]["se"],
    "antarctic_to_2014": s02["trend_1979_2014"]["mkm2_per_decade"], "antarctic_from_2015": s02["trend_2015_2026"]["mkm2_per_decade"],
    "antarctic_to_2014_se": s02["trend_1979_2014"]["se"], "antarctic_starts": len(s02["start_year_sensitivity"]),
    "antarctic_starts_clear": sum(1 for v in s02["start_year_sensitivity"].values() if abs(v["mkm2_per_decade"]) >= 2 * v["se"]),
    "antarctic_record_year": s02["record_low"][0], "antarctic_record": s02["record_low"][1],
    "gauges_1950": tg["since_1950_min60yrs"]["stations"], "gauges_median_1950": tg["since_1950_min60yrs"]["median_mm_yr"],
    "gauges_rising_pct": tg["since_1950_min60yrs"]["share_rising_pct"],
    "gauges_same": tg["same_stations_1900_1959"]["stations"], "gauges_early": tg["same_stations_1900_1959"]["median_mm_yr"],
    "gauges_late": tg["same_stations_1960_onward"]["median_mm_yr"],
    "composite_lo": min(comp), "composite_hi": max(comp), "gauges_north_pct": tg["simple_composite_test"]["from_1900_min_100_years"]["share_north_of_30N_pct"],
    "alt_trend": IS["altimetry"]["trend_mm_yr"], "alt_acc": IS["altimetry"]["acceleration_mm_yr2"], "alt_acc_se": IS["altimetry"]["acceleration_se"], "alt_first_half": IS["altimetry"]["first_half_mm_yr"],
    "alt_second_half": IS["altimetry"]["second_half_mm_yr"], "alt_total": round(IS["altimetry"]["total_rise_mm"], 0),
    "stockholm": IS["named_gauges"]["STOCKHOLM"]["whole_record_mm_yr"], "brest_first": IS["named_gauges"]["BREST"]["years"][0],
    "ant_rate": ant["gt_per_year"], "grn_rate": grn["gt_per_year"],
    "ant_era1": ant["gt_per_year_by_era"]["2002-2009"], "ant_era2": ant["gt_per_year_by_era"]["2010-2017"], "ant_era3": ant["gt_per_year_by_era"]["2018-2026"],
    "grn_era1": grn["gt_per_year_by_era"]["2002-2009"], "grn_era2": grn["gt_per_year_by_era"]["2010-2017"], "grn_era3": grn["gt_per_year_by_era"]["2018-2026"],
    "sheets_sea_level": round(ant["sea_level_mm_per_year"] + grn["sea_level_mm_per_year"], 2),
    "world_since_2015": NZ["world_change_since_2015_pct"], "law_countries": int(law["countries"]), "law_share": round(law["share_of_world_co2_pct"], 1),
    "law_change": round(law["change_since_2015_pct"], 1), "policy_countries": int(pol["countries"]), "policy_share": round(pol["share_of_world_co2_pct"], 1),
    "policy_change": round(pol["change_since_2015_pct"], 1),
    "law_cut_mt": abs(air["in_law_group_change_since_2015_mt"]), "law_cut_world_pct": abs(air["as_share_of_world_emissions_pct"]),
    "air_effect_ppm": abs(air["effect_on_yearly_co2_rise_ppm"]), "air_rise_ppm": air["yearly_co2_rise_last_10yr_mean_ppm"],
    "air_sd_ppm": air["yearly_co2_rise_last_10yr_sd_ppm"], "world_per_capita": NZ["progress"]["world_per_capita_t"],
    "leaders_peak_before_1990": sum(1 for r in leaders if r[1] < 1990), "leaders_n": len(leaders),
    "cut_needed_pct": NZ["stabilisation_arithmetic"]["cut_needed_to_stop_co2_rising_now_pct"],
}
fc = pd.read_csv(P / "fra_countries.csv", index_col=0)
declared = NZ["progress"]["self_declared_net_zero"]
# the control covers more years than tree-cover loss, so the fair comparison uses the years both have
same = pd.read_csv(P / "annual_series.csv", index_col=0)[["tree_cover_loss_mha", "PLACEBO_wood_panels", "arctic_ice_sept", "sea_level_mm"]].dropna().corr()
numbers.update({
    "placebo_same_arctic": round(float(same.at["PLACEBO_wood_panels", "arctic_ice_sept"]), 2),
    "placebo_same_sea": round(float(same.at["PLACEBO_wood_panels", "sea_level_mm"]), 2),
    "arctic_mean": n09["mean_1981_2010"], "antarctic_mean": s02["mean_1981_2010"],
    "arctic_from_1979": n09["trend_1979_2026"]["mkm2_per_decade"],
    "long_lived_share_lo": round(100 * long_lived[0] / m["fossil_gtc"], 1), "long_lived_share_hi": round(100 * long_lived[1] / m["fossil_gtc"], 1),
    "wood_fuel_estimated_pct": W["wood_fuel_value_by_flag_pct"]["E"], "all_wood_carbon": cg["roundwood"][1],
    "fra_countries": FAO["countries"], "desk_studies": FAO["desk_studies"], "panel_countries": FAO["natural_planted_panel_countries"],
    "tree_cover_2000": SAT["tree_cover_2000_mha"], "loss_total": SAT["loss_total_2001_2025_mha"],
    "airborne_fossil_only_pct": round(100 * m["airborne_fraction_fossil_only"], 0),
    "airborne_decade_lo": round(100 * min(v["airborne_fraction"] for v in CB["by_period"].values()), 0),
    "airborne_decade_hi": round(100 * max(v["airborne_fraction"] for v in CB["by_period"].values()), 0),
    "o2_trend": CB["o2_trend_per_meg_per_year"]["global3"],
    "lst_tropics_day_share": LT["forest_to_crops_grass_annual"]["20S-20N | day"]["share_warmer_pct"],
    "bhutan_2015": declared["Bhutan"]["co2_2015_mt"], "bhutan_last": declared["Bhutan"]["co2_last_mt"],
    "gabon_last": declared["Gabon"]["co2_last_mt"], "suriname_last": declared["Suriname"]["co2_last_mt"],
    "bhutan_forest": round(float(fc.forest_pct_of_land_2025["BTN"]), 0), "gabon_forest": round(float(fc.forest_pct_of_land_2025["GAB"]), 0),
    "suriname_forest": round(float(fc.forest_pct_of_land_2025["SUR"]), 0),
    "uk_produced": NZ["produced_vs_consumed"]["United Kingdom"]["produced_change_pct"],
    "uk_consumed": NZ["produced_vs_consumed"]["United Kingdom"]["consumed_change_pct"],
    "sheet_months": ant["months"],
    "law_falling": int(law["emissions_falling"]), "law_median_peak": int(law["median_peak_year_of_falling"]),
    "no_target_countries": int(status["No target"]["countries"]), "no_target_share": round(status["No target"]["share_of_world_co2_pct"], 1),
    "no_target_change": round(status["No target"]["change_since_2015_pct"], 1),
    "lst_cells_day": lst["day"][2][2], "lst_cells_night": lst["night"][2][2],
    "leaders_pc_min": min(r[4] for r in leaders), "leaders_pc_max": max(r[4] for r in leaders),
    "o2_rate_slowest": max(v for k, v in CB["o2_trend_per_meg_per_year"].items() if k != "global3"),
    "o2_rate_fastest": min(v for k, v in CB["o2_trend_per_meg_per_year"].items() if k != "global3"),
    "china_produced_change": NZ["produced_vs_consumed"]["China"]["produced_change_pct"],
    "india_produced_change": NZ["produced_vs_consumed"]["India"]["produced_change_pct"],
    "corr_n_min": min(r[1] for r in corr["tree_cover_loss_mha"]), "corr_n_max": max(r[1] for r in corr["tree_cover_loss_mha"]),
    "ten_year_means": len(CB["by_period"]),
    "antarctic_feb_all": s02["trend_1979_2026"]["mkm2_per_decade"], "antarctic_feb_all_se": s02["trend_1979_2026"]["se"],
    "antarctic_sep_all": IS["sea_ice"]["S_09"]["trend_1979_2026"]["mkm2_per_decade"], "antarctic_sep_all_se": IS["sea_ice"]["S_09"]["trend_1979_2026"]["se"],
    "airborne_all_pct": round(100 * float(budget.airborne_fraction.mean()), 0),
    "airborne_year_lo": round(100 * float(budget.airborne_fraction.min()), 0), "airborne_year_hi": round(100 * float(budget.airborne_fraction.max()), 0),
    "law_tested": int(law["tested_for_a_peak"]), "law_up": int(law["emitting_more_than_in_2015"]),
    "law_index_2000": float(grp_index.in_law[2000]), "law_index_2018": float(grp_index.in_law[2018]),
    "no_target_usa_share": status["No target"]["largest_share_of_group_pct"], "no_target_rest_change": status["No target"]["change_without_largest_pct"],
    "loss_scatter_n": CORR["cross_country"][1]["n"], "loss_scatter_partial": CORR["cross_country"][1]["partial_given_latitude"][0],
    "loss_scatter_p": CORR["cross_country"][1]["partial_given_latitude"][1],
})
if status["No target"]["largest"] != "United States":
    raise SystemExit("the page text names the United States as the largest country without a target")
bad = [k for k, v in numbers.items() if v is None or (isinstance(v, float) and v != v)]
if bad:
    raise SystemExit(f"headline numbers missing: {bad}")

out = dict(
    meta=dict(generated=date.today().isoformat(), temperature="HadCRUT5 global mean, relative to its 1850-1900 mean",
              first_pass=True),
    numbers=numbers,
    timeline=dict(
        temp=pts(temp, 3), co2_ice=[[r.age, r.ppm] for r in ice_co2_1850.itertuples()], co2_mlo=pts(mlo, 2),
        fossil=pts(fossil, 3), luc=pts(luc, 3), sea_level_sat=pts(alt, 1), gauges=gauges,
        arctic_sept=pts(ice.N_09, 2), antarctic_feb=pts(ice.S_02, 2),
        greenland=sheet_out["greenland"], antarctica=sheet_out["antarctica"],
        forest_area=pts(fra.forest_mha, 0), tree_loss=pts(A.tree_cover_loss_mha, 2)),
    windows=dict(starts=WINDOWS, rows=windows),
    carbon=dict(year=[int(y) for y in budget.index], fossil=[round(float(v), 2) for v in budget.fossil_gtc],
                luc=[round(float(v), 2) for v in budget.luc_gtc_modelled], air=[round(float(v), 2) for v in budget.atm_growth_gtc],
                absorbed=[round(float(v), 2) for v in budget.absorbed_by_nature_gtc],
                airborne=[round(100 * float(v), 1) for v in budget.airborne_fraction],
                by_period={k: round(100 * v["airborne_fraction"], 1) for k, v in CB["by_period"].items()}),
    o2={c: yearly(pd.read_csv(P / "o2_annual_per_meg.csv", index_col=0)[c], 0) for c in ("alt", "ljo", "mlo", "cgo", "spo")},
    forests=dict(years=years_fra, regions=regions,
                 natural=[round(float(v), 0) for v in fra.natural_mha_panel], planted=[round(float(v), 0) for v in fra.planted_mha_panel],
                 loss_years=[int(y) for y in gfw.index], drivers=drivers,
                 rise=[[k, RISE["mean_2001_2010"][k], RISE["mean_2016_2025"][k]] for k in ("fire", "shifting", "logging", "permanent", "other")],
                 fire_yearly=[SPLIT["fire_yearly_umd_mha"][str(y)] for y in gfw.index],
                 towns_top=[[k, round(v, 2)] for k, v in list(SPLIT["towns_roads_top_countries_mha"].items())[:8]],
                 fao_periods=[[k.replace("-", "–"), -FAO_DEFORESTATION[k], FAO_EXPANSION[k], FAO_NET[k]] for k in FAO_DEFORESTATION],
                 losers=[[r["name"], round(r["net_kha_per_yr_2015_2025"] / 1000, 2)] for r in FAO["top_net_losers_2015_2025"][:10]],
                 gainers=[[r["name"], round(r["net_kha_per_yr_2015_2025"] / 1000, 2)] for r in FAO["top_net_gainers_2015_2025"][:10]],
                 sat_top=[[k, v["loss_2001_2025_mha"], round(100 * v["loss_2001_2025_mha"] / v["tree_cover_2000_mha"], 1)]
                          for k, v in list(SAT["top_loss_2001_2025"].items())[:10]]),
    scatter=scatter,
    lst=dict(bands=BANDS, ranges=lst, profile=profile),
    cities=city_series,
    wood=dict(year=[int(y) for y in wood.index], fuel=[round(float(v), 0) for v in wood.wood_fuel],
              industrial=[round(float(v), 0) for v in wood.industrial_roundwood],
              share=[round(float(v), 1) for v in wood.wood_fuel_share_pct],
              continents=[[k, round(float(v), 1)] for k, v in cont.wood_fuel_share_pct.sort_values(ascending=False).items()],
              # GtC a year: [key, low, high]; one value where there is no range
              scale=[["fossil", round(m["fossil_gtc"], 2), round(m["fossil_gtc"], 2)],
                     ["absorbed", round(m["absorbed_by_nature_gtc"], 2), round(m["absorbed_by_nature_gtc"], 2)],
                     ["all_wood", cg["roundwood"][0], cg["roundwood"][2]],
                     ["long_lived", long_lived[0], long_lived[1]]]),
    corr=corr,
    seaice=dict(arctic_sept=pts(ice.N_09, 2), arctic_march=pts(ice.N_03, 2), antarctic_feb=pts(ice.S_02, 2), antarctic_sept=pts(ice.S_09, 2),
                start_year={k: [[int(y), v["mkm2_per_decade"], v["se"]] for y, v in IS["sea_ice"][code]["start_year_sensitivity"].items()]
                            for k, code in (("arctic_sept", "N_09"), ("antarctic_feb", "S_02"))}),
    sealevel=dict(hist_edges=[float(e) for e in edges], hist=[int(v) for v in hist]),
    icesheets=dict(eras=list(ant["gt_per_year_by_era"].keys()), antarctica=list(ant["gt_per_year_by_era"].values()),
                   greenland=list(grn["gt_per_year_by_era"].values())),
    netzero=dict(year=[int(y) for y in grp_index.loc[2000:].index],
                 groups={c: [float(v) for v in grp_index.loc[2000:, c]] for c in grp_index.columns},
                 leaders=leaders, produced_vs_consumed=pvc),
)

text = json.dumps(out, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
(P / "site_research_data.json").write_text(text, encoding="utf-8")
print(f"site_research_data.json  {len(text):,} bytes, {len(numbers)} headline numbers")
if len(sys.argv) > 1:
    target = Path(sys.argv[1]) / "research-data.js"
    target.write_text("/* Climate research extension: series and headline numbers.\n"
                      "   Generated by research/scripts/08_export_site_data.py in robertmaszkiewski/climate-analysis. Do not edit by hand. */\n"
                      "window.RESEARCH=" + text + ";\n", encoding="utf-8")
    print("wrote", target)
