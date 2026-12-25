#!/usr/bin/env python3
"""Do trees, CO2, temperature, ice and sea level move together?

Two different questions hide behind "is there a correlation":

  A. Over time, for the whole planet. Almost every series here has a trend, and
     any two series with trends correlate strongly whether or not one drives the
     other (Yule 1926, "nonsense correlations"). So each pair is reported three
     ways: raw levels, after removing each series' own straight-line trend, and
     year-to-year changes. A placebo is included on purpose: world production of
     wood-based panels, which nobody claims melts ice.

  B. Across countries. Does a country that lost more forest warm faster? The
     existing temperature study shows warming rises with latitude, and forest
     loss is concentrated in the tropics, so latitude has to be held fixed.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pycountry
from scipy import stats

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"
proc = lambda name, **kw: pd.read_csv(OUT / name, index_col=0, **kw)

# ------------------------------------------------------------------ A. annual series
gfw = pd.read_excel(RAW / "forests" / "gfw_global_2025.xlsx", sheet_name="Country tree cover loss")
gfw30 = gfw[gfw.threshold == 30].groupby("country").sum(numeric_only=True)   # disputed areas share a country name
loss_cols = [c for c in gfw30.columns if c.startswith("tc_loss_ha_")]
tree_loss = gfw30[loss_cols].sum().div(1e6)
tree_loss.index = [int(c[-4:]) for c in loss_cols]

co2 = pd.read_csv(RAW / "co2" / "co2_annmean_gl.csv", comment="#").set_index("year")["mean"]
budget = proc("carbon_budget_annual.csv")
had = pd.read_csv(RAW / "temperature" / "HadCRUT.5.1.0.0.analysis.summary_series.global.annual.csv").set_index("Time").iloc[:, 0]
oni = pd.read_csv(RAW / "temperature" / "oni.ascii.txt", sep=r"\s+")
oni = oni.groupby("YR").ANOM.agg(["mean", "count"])
ice = proc("seaice_extent_mkm2.csv")
sheets = proc("icesheet_mass_annual_gt.csv")
gmsl = proc("altimetry_gmsl_annual_mm.csv").iloc[:, 0]
wood = proc("wood_world.csv")

S = pd.DataFrame({
    "tree_cover_loss_mha": tree_loss,
    "co2_ppm": co2,
    "co2_growth_ppm": budget.atm_growth_ppm,
    "fossil_emissions_gtc": budget.fossil_gtc,
    "temp_global_c": had[had.index <= 2025],                # the current year is incomplete
    "enso_oni": oni[oni["count"] == 12]["mean"],
    "arctic_ice_sept": ice.N_09,
    "antarctic_ice_feb": ice.S_02,
    "antarctic_ice_annual": ice.annual_mean_S,
    "sea_level_mm": gmsl,
    "antarctica_mass_gt": sheets.antarctica,
    "greenland_mass_gt": sheets.greenland,
    "PLACEBO_wood_panels": wood.wood_based_panels,
})
S.index.name = "year"
S.round(4).to_csv(OUT / "annual_series.csv")


def detrend(s):
    """Remove the straight line over the calendar years, so missing years keep their place."""
    x = s.index.values.astype(float)
    return s.values - np.polyval(np.polyfit(x, s.values, 1), x)


def pair(a, b, lag=0):
    """Correlation of a(t) with b(t+lag), three ways, over all shared years.

    A yearly change counts only between two neighbouring years. The ice-sheet record has no
    2017 and 2018, the Antarctic yearly mean no 1987 and 1988; until 25 December 2026 the
    change across such a gap was counted as one year.
    """
    d = pd.DataFrame({"a": S[a], "b": S[b].shift(-lag)}).dropna()
    step = np.diff(d.index.values) == 1
    out = dict(a=a, b=b, lag=lag, n=len(d), first=int(d.index.min()), last=int(d.index.max()))
    for label, (u, v) in (("levels", (d.a.values, d.b.values)),
                          ("detrended", (detrend(d.a), detrend(d.b))),
                          ("yearly_change", (np.diff(d.a.values)[step], np.diff(d.b.values)[step]))):
        r, p = stats.pearsonr(u, v)
        out[f"r_{label}"], out[f"p_{label}"] = round(float(r), 2), round(float(p), 4)
    return out


targets = ["arctic_ice_sept", "antarctic_ice_feb", "antarctic_ice_annual", "antarctica_mass_gt",
           "greenland_mass_gt", "sea_level_mm", "temp_global_c", "co2_ppm", "co2_growth_ppm"]
pairs = [pair("tree_cover_loss_mha", t) for t in targets]
pairs += [pair("PLACEBO_wood_panels", t) for t in targets]
pairs += [pair("co2_ppm", t) for t in ["temp_global_c", "sea_level_mm", "arctic_ice_sept", "antarctic_ice_annual",
                                       "greenland_mass_gt", "antarctica_mass_gt"]]
pairs += [pair("temp_global_c", t) for t in ["arctic_ice_sept", "antarctic_ice_annual", "sea_level_mm"]]
pairs += [pair("enso_oni", "co2_growth_ppm"), pair("enso_oni", "co2_growth_ppm", lag=1),
          pair("enso_oni", "temp_global_c"), pair("enso_oni", "tree_cover_loss_mha"),
          pair("enso_oni", "tree_cover_loss_mha", lag=1),
          pair("tree_cover_loss_mha", "co2_growth_ppm", lag=1), pair("fossil_emissions_gtc", "co2_growth_ppm")]
P = pd.DataFrame(pairs)
P.to_csv(OUT / "correlations_time_series.csv", index=False)

# ------------------------------------------------------------------ B. across countries
temp = pd.read_csv(RAW / "temperature" / "annual-temperature-anomalies.csv").dropna(subset=["code"])


def warming(y0, y1):
    out = {}
    for code, g in temp[(temp.year >= y0) & (temp.year <= y1)].groupby("code"):
        if len(g) >= (y1 - y0 + 1) * 0.9:
            out[code] = np.polyfit(g.year, g.temperature_anomaly, 1)[0] * 10
    return pd.Series(out)


geo = json.loads((RAW / "reference" / "ne_110m_admin_0_countries.geojson").read_text(encoding="utf-8"))
lat = {}
for f in geo["features"]:
    p = f["properties"]
    code = p["ISO_A3_EH"] if p["ISO_A3_EH"] not in ("-99", None) else p["ADM0_A3"]
    lat[code] = p["LABEL_Y"]
lat = pd.Series(lat)

fra = proc("fra_countries.csv")
C = pd.DataFrame({
    "name": fra.name, "region": fra.regions,
    "forest_pct_change_1990_2025": fra.pct_change_1990_2025,
    "forest_1990_kha": fra.area_1990_kha,
    "warming_c_per_decade_1990_2025": warming(1990, 2025),
    "warming_c_per_decade_2001_2025": warming(2001, 2025),
    "abs_lat": lat.abs(),
})


def iso3(name):
    fixes = {"Democratic Republic of the Congo": "COD", "Republic of Congo": "COG", "Ivory Coast": "CIV",
             "Laos": "LAO", "Russia": "RUS", "Turkey": "TUR", "Swaziland": "SWZ", "Cape Verde": "CPV",
             "Bolivia": "BOL", "Venezuela": "VEN", "Tanzania": "TZA", "Vietnam": "VNM", "Iran": "IRN",
             "Syria": "SYR", "South Korea": "KOR", "North Korea": "PRK", "Brunei": "BRN", "Moldova": "MDA",
             "Macedonia": "MKD", "Czech Republic": "CZE", "East Timor": "TLS", "México": "MEX",
             "CaboVerde": "CPV", "Micronesia": "FSM", "Palestine": "PSE", "São Tomé and Príncipe": "STP"}
    if name in fixes:
        return fixes[name]
    try:
        return pycountry.countries.lookup(name).alpha_3
    except LookupError:
        return None


g = gfw30.assign(code=[iso3(n) for n in gfw30.index])
unmatched = g[g.code.isna()].index.tolist()
g = g.dropna(subset=["code"]).set_index("code")
C["sat_tree_cover_2000_kha"] = g.extent_2000_ha / 1000
C["sat_loss_pct_of_2000_cover_2001_2025"] = 100 * g[loss_cols].sum(axis=1) / g.extent_2000_ha
C.round(4).to_csv(OUT / "country_forest_vs_warming.csv")


def partial(x, y, z):
    rx = x - np.polyval(np.polyfit(z, x, 1), z)
    ry = y - np.polyval(np.polyfit(z, y, 1), z)
    r = stats.pearsonr(rx, ry)[0]
    n = len(x)
    t = r * np.sqrt((n - 3) / (1 - r * r))
    return float(r), float(2 * stats.t.sf(abs(t), n - 3))


def cross(xcol, ycol, min_col, min_val):
    d = C[[xcol, ycol, "abs_lat", min_col]].dropna()
    d = d[d[min_col] >= min_val]
    res = dict(x=xcol, y=ycol, n=len(d),
               pearson=[round(v, 3) for v in stats.pearsonr(d[xcol], d[ycol])],
               spearman=[round(float(v), 3) for v in stats.spearmanr(d[xcol], d[ycol])],
               x_vs_abs_latitude=[round(v, 3) for v in stats.pearsonr(d[xcol], d.abs_lat)],
               y_vs_abs_latitude=[round(v, 3) for v in stats.pearsonr(d[ycol], d.abs_lat)],
               partial_given_latitude=[round(v, 3) for v in partial(d[xcol].values, d[ycol].values, d.abs_lat.values)])
    for label, lo, hi in (("tropics_0_23.5", 0, 23.5), ("mid_23.5_50", 23.5, 50), ("high_50_90", 50, 91)):
        b = d[(d.abs_lat >= lo) & (d.abs_lat < hi)]
        res[label] = dict(n=len(b), pearson=[round(v, 3) for v in stats.pearsonr(b[xcol], b[ycol])] if len(b) > 5 else None,
                          mean_x=round(float(b[xcol].mean()), 2), mean_y=round(float(b[ycol].mean()), 3))
    return res


cross_results = [
    cross("forest_pct_change_1990_2025", "warming_c_per_decade_1990_2025", "forest_1990_kha", 100),
    cross("sat_loss_pct_of_2000_cover_2001_2025", "warming_c_per_decade_2001_2025", "sat_tree_cover_2000_kha", 100),
]
findings = dict(time_series_pairs=pairs, cross_country=cross_results,
                gfw_names_not_matched=unmatched, gfw_last_year=int(tree_loss.index.max()),
                tree_cover_loss_mha={int(k): round(float(v), 2) for k, v in tree_loss.items()})
(OUT / "findings_correlations.json").write_text(json.dumps(findings, indent=1), encoding="utf-8")

pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30); pd.set_option("display.max_rows", 100)
print(f"satellite tree cover loss, global, Mha: {tree_loss.index.min()} {tree_loss.iloc[0]:.1f} ... {tree_loss.index.max()} {tree_loss.iloc[-1]:.1f}; max {tree_loss.idxmax()} {tree_loss.max():.1f}")
print("\n=== A. time series: r in levels / after detrending / in yearly changes (p-values alongside) ===")
print(P[["a", "b", "lag", "n", "first", "last", "r_levels", "p_levels", "r_detrended", "p_detrended", "r_yearly_change", "p_yearly_change"]].to_string(index=False))
print("\n=== B. across countries ===")
for r in cross_results:
    print(json.dumps(r, indent=1))
print("GFW names not matched to a country code:", unmatched)
