#!/usr/bin/env python3
"""Sea ice and sea level from the raw records.

Claims under test:
  H4  "polar sea ice is shrinking"          - separately for Arctic and Antarctic;
                                              refuted if the trend is flat or up.
  H5  "sea level is rising and speeding up" - refuted if tide gauges show no rise,
                                              or if later decades are no faster.

Sources: NSIDC Sea Ice Index v4 (satellite passive microwave, 1978-),
PSMSL tide gauges (direct measurement, some since the 1800s) and NOAA satellite
altimetry (1992-). A tide gauge measures the sea relative to the land it stands
on, so a station on rising land (Scandinavia) records a falling sea. Nothing is
corrected for that here: the spread of stations is shown as it is.

Errors: every "se" is one standard error, widened for the fact that a high year
tends to follow a high year (lag-1 autocorrelation, the rule of script 09). The
satellite series with many points a year get their errors from yearly means: at
10-day or monthly spacing the lag-1 rule still understates them several times.
"""
import io
import json
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"
OUT.mkdir(parents=True, exist_ok=True)


def widening(resid):
    """How much lag-1 autocorrelation of the residuals widens a standard error."""
    rho = max(0.0, float(np.corrcoef(resid[:-1], resid[1:])[0, 1]))
    return np.sqrt((1 + rho) / (1 - rho))


def ols(x, y):
    """Slope, its standard error (widened for autocorrelation), and the number of points."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    m = np.isfinite(x) & np.isfinite(y)
    x, y = x[m], y[m]
    if len(x) < 3:
        return np.nan, np.nan, len(x)
    b, a = np.polyfit(x, y, 1)
    resid = y - (a + b * x)
    se = np.sqrt(resid @ resid / (len(x) - 2) / ((x - x.mean()) ** 2).sum()) * widening(resid)
    return b, se, len(x)


def curvature_se(yearly):
    """Standard error of the yearly change in rate (twice the t^2 term), from yearly means."""
    x, y = yearly.index.values.astype(float), yearly.values
    x = x - x.mean()
    coef, cov = np.polyfit(x, y, 2, cov=True)
    return 2 * np.sqrt(cov[0, 0]) * widening(y - np.polyval(coef, x))


# ================================================================ sea ice
rows = []
for hemi in "NS":
    for m in range(1, 13):
        d = pd.read_csv(RAW / "seaice" / f"{hemi}_{m:02d}_extent_v4.0.csv", skipinitialspace=True)
        d.columns = [c.strip() for c in d.columns]
        d["hemi"] = hemi
        rows.append(d)
ice = pd.concat(rows).replace(-9999, np.nan)
ice["source_dataset"] = ice.source_dataset.astype(str).str.strip()
ext = ice.pivot_table(index="year", columns=["hemi", "mo"], values="extent")
ext.columns = [f"{h}_{m:02d}" for h, m in ext.columns]
annual = pd.DataFrame({h: ext[[f"{h}_{m:02d}" for m in range(1, 13)]].mean(axis=1, skipna=False) for h in "NS"})
annual["global"] = annual.N + annual.S
ext.join(annual.add_prefix("annual_mean_")).round(3).to_csv(OUT / "seaice_extent_mkm2.csv")

ice_stats = {}
for key, label in (("N_09", "Arctic September (yearly minimum)"), ("N_03", "Arctic March (yearly maximum)"),
                   ("S_02", "Antarctic February (yearly minimum)"), ("S_09", "Antarctic September (yearly maximum)")):
    s = ext[key].dropna()
    base = s.loc[1981:2010].mean()
    out = dict(label=label, first_year=int(s.index.min()), last_year=int(s.index.max()),
               mean_1981_2010=round(float(base), 3), latest=round(float(s.iloc[-1]), 2),
               record_low=[int(s.idxmin()), round(float(s.min()), 2)], record_high=[int(s.idxmax()), round(float(s.max()), 2)],
               lowest_five_years=[int(y) for y in s.nsmallest(5).index])
    for a, b in ((int(s.index.min()), int(s.index.max())), (1979, 2014), (2015, int(s.index.max())), (2007, int(s.index.max()))):
        slope, se, n = ols(s.loc[a:b].index, s.loc[a:b].values)
        out[f"trend_{a}_{b}"] = dict(mkm2_per_decade=round(slope * 10, 3), se=round(se * 10, 3),
                                     pct_per_decade_vs_1981_2010=round(100 * slope * 10 / base, 2), n=n)
    # a trend "since year X" depends on X; show every start year so none can be cherry-picked
    out["start_year_sensitivity"] = {}
    for a in range(1979, 2015):
        slope, se, n = ols(s.loc[a:].index, s.loc[a:].values)
        out["start_year_sensitivity"][a] = dict(mkm2_per_decade=round(slope * 10, 3), se=round(se * 10, 3), n=n)
    ice_stats[key] = out
for h, label in (("N", "Arctic annual mean"), ("S", "Antarctic annual mean"), ("global", "Global annual mean")):
    s = annual[h].dropna()
    slope, se, n = ols(s.index, s.values)
    ice_stats[f"annual_{h}"] = dict(label=label, years=[int(s.index.min()), int(s.index.max())], n=n,
                                    mkm2_per_decade=round(slope * 10, 3), se=round(se * 10, 3),
                                    mean_first_10=round(float(s.iloc[:10].mean()), 3), mean_last_10=round(float(s.iloc[-10:].mean()), 3))
sensor_switch = {h: int(ice[(ice.hemi == h) & (ice.source_dataset == "NSIDC-0803")].year.min()) for h in "NS"}

# ================================================================ tide gauges
z = zipfile.ZipFile(RAW / "sealevel" / "rlr_annual.zip")
stations = pd.read_csv(io.BytesIO(z.read("rlr_annual/filelist.txt")), sep=";", header=None,
                       names=["id", "lat", "lon", "name", "coast", "code", "flag"])
stations["name"] = stations.name.str.strip()
series = {}
for sid in stations.id:
    d = pd.read_csv(io.BytesIO(z.read(f"rlr_annual/data/{sid}.rlrdata")), sep=";", header=None,
                    names=["year", "mm", "interp", "flags"])
    d = d[d.mm > -99999]
    if len(d):                                   # a few stations have no usable annual value
        series[sid] = d.set_index("year").mm
stations = stations[stations.id.isin(series)]
last_gauge_year = max(int(s.index.max()) for s in series.values())


def gauge_trends(y0, y1, min_years):
    out = {}
    for sid, s in series.items():
        sub = s.loc[y0:y1]
        if len(sub) >= min_years:
            out[sid] = ols(sub.index, sub.values)[0]
    return pd.Series(out)


recent = gauge_trends(1993, last_gauge_year, 25)                       # satellite era, at least 25 annual values
long = gauge_trends(1950, last_gauge_year, 60)
# same stations before and after 1960: is the later period faster?
early, late = gauge_trends(1900, 1959, 45), gauge_trends(1960, last_gauge_year, 45)
both = early.index.intersection(late.index)
summ = lambda t: dict(stations=int(len(t)), median_mm_yr=round(float(t.median()), 2),
                      q25=round(float(t.quantile(.25)), 2), q75=round(float(t.quantile(.75)), 2),
                      share_rising_pct=round(100 * float((t > 0).mean()), 1))
gauges = dict(
    stations_in_archive=int(len(stations)), last_year=last_gauge_year,
    since_1950_min60yrs=summ(long), since_1993_min25yrs=summ(recent),
    same_stations_1900_1959=summ(early[both]), same_stations_1960_onward=summ(late[both]),
    same_stations_accelerated_pct=round(100 * float((late[both] > early[both]).mean()), 1),
    median_change_in_rate_mm_yr=round(float((late[both] - early[both]).median()), 2),
)
tbl = stations.set_index("id").join(pd.DataFrame({"trend_1950_on": long, "trend_1993_on": recent,
                                                   "trend_1900_1959": early, "trend_1960_on": late}))
tbl["first_year"] = [int(series[i].index.min()) for i in tbl.index]
tbl["n_years"] = [len(series[i]) for i in tbl.index]
tbl.round(3).to_csv(OUT / "tide_gauge_trends_mm_yr.csv")
named, named_series = {}, {}
for name in ("BREST", "SWINOUJSCIE", "STOCKHOLM", "NEW YORK (THE BATTERY)", "SAN FRANCISCO", "FREMANTLE", "SYDNEY, FORT DENISON 2", "CUXHAVEN 2"):
    hit = tbl[tbl.name == name]
    if len(hit):
        r = hit.iloc[0]
        s = series[hit.index[0]]
        slope, se, n = ols(s.index, s.values)
        named[name] = dict(lat=round(float(r.lat), 1), years=[int(s.index.min()), int(s.index.max())], n=n,
                           whole_record_mm_yr=round(float(slope), 2), since_1993_mm_yr=None if pd.isna(r.trend_1993_on) else round(float(r.trend_1993_on), 2))
        named_series[name] = s
pd.DataFrame(named_series).sort_index().to_csv(OUT / "tide_gauges_named_annual_mm.csv")

# Can the gauges alone give one world curve? Test the simplest recipe: the median
# year-to-year change across long-record gauges, added up. If the answer depends on
# which gauges are let in, the recipe is not a measurement of global sea level.
M = pd.DataFrame(series)
composite_test = {}
for y0, min_years in ((1900, 100), (1900, 90), (1900, 80), (1950, 60)):
    S = M.loc[y0:last_gauge_year]
    S = S.loc[:, S.notna().sum() >= min_years]
    index = S.diff().median(axis=1).fillna(0).cumsum()
    lat = stations.set_index("id").lat.reindex(S.columns)
    composite_test[f"from_{y0}_min_{min_years}_years"] = dict(
        gauges=int(S.shape[1]), share_north_of_30N_pct=round(100 * float((lat > 30).mean()), 0),
        share_south_of_equator_pct=round(100 * float((lat < 0).mean()), 0),
        trend_1993_2024_mm_yr=round(ols(index.loc[1993:2024].index, index.loc[1993:2024].values)[0], 2))
gauges["simple_composite_test"] = composite_test

# ================================================================ altimetry
alt = pd.read_csv(RAW / "sealevel" / "slr_sla_gbl_free_all_66.csv", comment="#")
alt["mm"] = alt.drop(columns="year").mean(axis=1)
alt = alt[["year", "mm"]].dropna()
slope, _, n = ols(alt.year, alt.mm)
alt_annual = alt.assign(y=np.floor(alt.year).astype(int)).groupby("y").mm.agg(["mean", "count"])
alt_annual = alt_annual[alt_annual["count"] >= 30]["mean"]
quad = np.polyfit(alt.year - alt.year.mean(), alt.mm, 2)
mid = alt.year.min() + (alt.year.max() - alt.year.min()) / 2
h1, h2 = alt[alt.year < mid], alt[alt.year >= mid]
altimetry = dict(first=round(float(alt.year.min()), 2), last=round(float(alt.year.max()), 2), points=int(n),
                 trend_mm_yr=round(slope, 2), se=round(ols(alt_annual.index, alt_annual.values)[1], 3),
                 acceleration_mm_yr2=round(2 * float(quad[0]), 4), acceleration_se=round(float(curvature_se(alt_annual)), 4),
                 first_half_mm_yr=round(ols(h1.year, h1.mm)[0], 2), second_half_mm_yr=round(ols(h2.year, h2.mm)[0], 2),
                 total_rise_mm=round(float(slope * (alt.year.max() - alt.year.min())), 1))
alt_annual.round(2).rename("gmsl_mm").to_csv(OUT / "altimetry_gmsl_annual_mm.csv")

# ================================================================ ice sheets (land ice)
# GRACE/GRACE-FO weigh the ice from orbit. The published series already has a
# model of post-glacial land rebound removed (ICE-6G_D), so this is a satellite
# measurement plus one modelled correction - noted in the findings.
GT_PER_MM_SEA_LEVEL = 361.8          # 1 mm over the 361.8 million km2 of ocean
sheets, sheet_series, sheet_monthly = {}, {}, {}
for key, fname in (("antarctica", "GRAVIS-3_COSTG_0200_AIS_BAVE_AWI_0001.asc"),
                   ("greenland", "GRAVIS-3_COSTG_0200_GIS_BAVE_AWI_0001.asc")):
    g = pd.read_csv(RAW / "icesheets" / fname, comment="#", sep=r"\s+", header=None)
    t, mass = g[0], g[1]
    slope, _, n = ols(t, mass)
    yearly = g.assign(y=np.floor(t).astype(int)).groupby("y")[1].agg(["mean", "count"])
    yearly = yearly[yearly["count"] >= 6]["mean"]
    midp = 2014.5
    # Is the loss speeding up? Two halves can mislead when a fast episode straddles the
    # split, so the test is the curvature of a second-order fit (twice the t^2 term).
    coef = np.polyfit(t - t.mean(), mass, 2)
    eras = ((2002, 2010), (2010, 2018), (2018, 2027))   # no data mid-2017 to mid-2018 (gap between satellites)
    sheets[key] = dict(first=round(float(t.min()), 2), last=round(float(t.max()), 2), months=int(n),
                       gt_per_year=round(slope, 1), se=round(ols(yearly.index, yearly.values)[1], 1),
                       gt_per_year_before_2014_5=round(ols(t[t < midp], mass[t < midp])[0], 1),
                       gt_per_year_after_2014_5=round(ols(t[t >= midp], mass[t >= midp])[0], 1),
                       change_in_rate_gt_per_yr2=round(float(2 * coef[0]), 2),
                       change_in_rate_se=round(float(curvature_se(yearly)), 2),
                       gt_per_year_by_era={f"{a}-{b - 1}": round(ols(t[(t >= a) & (t < b)], mass[(t >= a) & (t < b)])[0], 1)
                                           for a, b in eras},
                       gt_per_year_by_era_se={f"{a}-{b - 1}": round(float(ols(yearly.loc[a:b - 1].index, yearly.loc[a:b - 1].values)[1]), 1)
                                              for a, b in eras},
                       # single months swing by a couple of hundred Gt, so the step across the
                       # gap is taken between 12-month means on each side
                       mean_12_months_before_gap_gt=round(float(mass[t < 2018].iloc[-12:].mean()), 0),
                       mean_12_months_after_gap_gt=round(float(mass[t >= 2018].iloc[:12].mean()), 0),
                       years_between_those_means=round(float(t[t >= 2018].iloc[:12].mean() - t[t < 2018].iloc[-12:].mean()), 2),
                       sea_level_mm_per_year=round(-slope / GT_PER_MM_SEA_LEVEL, 3),
                       total_change_gt=round(float(slope * (t.max() - t.min())), 0))
    sheet_series[key] = yearly
    sheet_monthly[key] = pd.Series(mass.values, index=t.round(3).values)
pd.DataFrame(sheet_series).round(1).to_csv(OUT / "icesheet_mass_annual_gt.csv")
pd.DataFrame(sheet_monthly).rename_axis("decimal_year").round(1).to_csv(OUT / "icesheet_mass_monthly_gt.csv")

findings = dict(sea_ice=ice_stats, sea_ice_sensor_switch_year=sensor_switch, tide_gauges=gauges,
                named_gauges=named, altimetry=altimetry, ice_sheets=sheets,
                ice_sheets_note="GRACE/GRACE-FO gravimetry with a modelled land-rebound (GIA) correction, ICE-6G_D")
(OUT / "findings_ice_sealevel.json").write_text(json.dumps(findings, indent=1), encoding="utf-8")

print("=== SEA ICE (million km2) ===   sensor switch to AMSR2:", sensor_switch)
for k, v in ice_stats.items():
    if k.startswith("annual"):
        print(f"  {v['label']:24s} {v['years']}  {v['mkm2_per_decade']:+.3f} ±{v['se']:.3f} /decade   first 10 yrs {v['mean_first_10']}  last 10 yrs {v['mean_last_10']}")
    else:
        tr = {t[6:]: f"{v[t]['mkm2_per_decade']:+.2f} ({v[t]['pct_per_decade_vs_1981_2010']:+.1f}%/dec, ±{v[t]['se']:.2f})" for t in v if t.startswith("trend_")}
        print(f"  {v['label']}: latest {v['latest']}, record low {v['record_low']}, record high {v['record_high']}, lowest five {v['lowest_five_years']}")
        for p, t in tr.items(): print(f"      {p}: {t}")
print("\n=== TIDE GAUGES (mm/yr, relative to local land) ===")
for k, v in gauges.items(): print(f"  {k}: {v}")
for k, v in named.items(): print(f"  {k:26s} {v}")
print("\n=== ALTIMETRY ==="); print(" ", altimetry)
print("\n=== ICE SHEETS (Gt; negative = losing ice) ===")
for k, v in sheets.items(): print(f"  {k:11s} {v}")
