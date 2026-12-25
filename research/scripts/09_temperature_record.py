#!/usr/bin/env python3
"""Part one of the climate study: the temperature record, computed from the raw files.

Writes data/processed/findings_temperature.json and, given the site folder, the data file the web page draws:

    python scripts/09_temperature_record.py [path/to/portfolio-site/assets/js]

Rules
  * Every trend is an ordinary least-squares slope through ALL years of the window, in deg C per decade. Its range is
    +/- 2 standard errors, widened for the fact that one warm year tends to follow another (lag-1 autocorrelation).
  * Where the answer depends on the start year, every start year is computed.
  * No hand-picked countries: latitude bands use every country that has data.

Correction to the first version of this study: root/process.py used one year in five up to 2020 and then every year
2021-2025. The five warmest recent years therefore weighed as much as twenty-five earlier ones and the country rates
came out too high. "old_vs_new" below records the difference.

Correction of 25 December 2026: CO2 is read from the raw Law Dome file instead of a processed file of the first version;
figures are stored with five decimals and rounded once, on the page (0.1553 had become 0.155 and then 0.15); the average
miss of the prediction test is the mean size of the miss, not a mean in which misses of opposite sign cancel.
"""
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pycountry
from scipy import stats

ROOT = Path(__file__).resolve().parent.parent
T = ROOT / "data" / "raw" / "temperature"
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"
LAST = 2025          # 2026 is incomplete in every file
TROPIC = 23.44
# two rows of the country file hold more than the name says (checked against the World Bank averages of the same ERA5 data)
NOTE = {"NOR": {"en": " (with Svalbard)", "pl": " (ze Svalbardem)"},
        "FRA": {"en": " (with overseas departments)", "pl": " (z departamentami zamorskimi)"}}
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def trend(s):
    """slope per decade and +/- 2 standard errors with an AR(1) correction of the sample size"""
    s = s.dropna()
    x, y = s.index.values.astype(float), s.values.astype(float)
    r = stats.linregress(x, y)
    e = y - (r.intercept + r.slope * x)
    rho = max(0.0, float(np.corrcoef(e[:-1], e[1:])[0, 1]))
    return r.slope * 10, 2 * r.stderr * 10 * np.sqrt((1 + rho) / (1 - rho)), r.rvalue ** 2


def rnd(v, d=5):
    return None if v is None or not np.isfinite(v) else round(float(v), d)


def pts(s):
    return [[int(i), rnd(v)] for i, v in s.items() if np.isfinite(v)]


# ------------------------------------------------------------------ global records
def hadcrut(h):
    d = pd.read_csv(T / f"HadCRUT.5.1.0.0.analysis.summary_series.{h}.annual.csv").set_index("Time")
    d.columns = ["v", "lo", "hi"]
    d = d.loc[:LAST]
    return d - d.v.loc[1850:1900].mean()


H = hadcrut("global")
NH, SH = hadcrut("northern_hemisphere").v, hadcrut("southern_hemisphere").v

gis = pd.read_csv(T / "gistemp_v4_global.csv", skiprows=1, na_values="***").set_index("Year")["J-D"].astype(float).loc[:LAST]
noaa = pd.read_csv(T / "noaa_globaltemp_annual.csv", comment="#").set_index("Year").iloc[:, 0].loc[:LAST]
be = pd.read_csv(T / "berkeley_land_and_ocean_summary.txt", comment="%", sep=r"\s+", header=None).set_index(0)[1]
be.index = be.index.astype(int)
u = [l.split()[:3] for l in (T / "uah_v6.1_tlt.txt").read_text().splitlines() if re.match(r"\s*\d{4}\s+\d{1,2}\s+-?\d", l)]
u = pd.DataFrame(u, columns=["y", "m", "v"]).astype(float)
u = u.groupby("y").v.agg(["mean", "count"])
uah = u[u["count"] == 12]["mean"].loc[:LAST]
uah.index = uah.index.astype(int)

records = {"HadCRUT5": H.v, "GISTEMP": gis, "NOAA": noaa, "Berkeley": be.loc[:LAST], "UAH": uah}
common_last = min(int(s.index.max()) for s in records.values())
sources = {}
for k, s in records.items():
    s = s - s.loc[1981:2010].mean()
    tr, se, _ = trend(s.loc[1979:common_last])
    sources[k] = dict(series=pts(s.loc[1880:]), trend=rnd(tr), se=rnd(se), first=int(s.index.min()), last=int(s.index.max()))
overlap = pd.DataFrame({k: s - s.loc[1981:2010].mean() for k, s in records.items() if k != "UAH"}).loc[1979:common_last]
surface_gap = float((overlap.max(axis=1) - overlap.min(axis=1)).max())

starts = []
for y0 in range(1850, LAST - 13):
    tr, se, _ = trend(H.v.loc[y0:])
    starts.append([y0, rnd(tr), rnd(tr - se), rnd(tr + se)])

decades = []
for d0 in range(1850, 2030, 10):
    w = H.v.loc[d0:d0 + 9]
    if len(w):
        decades.append([d0, rnd(w.mean()), len(w)])

win = {}
for a, b in ((1910, 1945), (1945, 1975), (1975, LAST), (1998, 2012), (1998, LAST)):
    tr, se, r2 = trend(H.v.loc[a:b])
    win[f"{a}-{b}"] = [rnd(tr), rnd(se), rnd(r2)]

# ------------------------------------------------------------------ Central England thermometer
def cet(kind):
    d = pd.read_csv(T / f"hadcet_{kind}temp_monthly.txt", sep=r"\s+", skiprows=5, header=None, na_values=[-99.9, -99.99])
    d.columns = ["year"] + MONTHS + ["Annual"]
    d = d.set_index("year").loc[:LAST]
    assert d.notna().all().all(), kind
    return d


C = {k: cet(k) for k in ("mean", "max", "min")}
ca = C["mean"].Annual
assert ca.index[0] == 1659 and len(ca) == LAST - 1659 + 1
c30 = ca.rolling(30).mean()
c50 = pd.Series({y: trend(ca.loc[y - 49:y])[0] for y in range(ca.index[0] + 49, LAST + 1)})
early50 = c50.loc[:1900]
base_m, now_m = C["mean"].loc[1659:1900, MONTHS].mean(), C["mean"].loc[1996:LAST, MONTHS].mean()
dn = {k: (C[k].Annual - C[k].Annual.loc[1878:1907].mean()).rolling(10).mean() for k in ("max", "min")}

# ------------------------------------------------------------------ countries (ERA5, a reanalysis)
A = pd.read_csv(T / "annual-temperature-anomalies.csv").dropna(subset=["code"])
A = A[(A.year <= LAST) & (~A.code.str.startswith("OWID_") | (A.code == "OWID_KOS"))]
W = A.pivot(index="year", columns="code", values="temperature_anomaly")
name = A.groupby("code").entity.first()
geo = json.loads((RAW / "reference" / "ne_110m_admin_0_countries.geojson").read_text(encoding="utf-8"))
lat = {}
for f in geo["features"]:
    p = f["properties"]
    code = p["ISO_A3_EH"] if p["ISO_A3_EH"] not in ("-99", None) else p["ADM0_A3"]
    lat["OWID_KOS" if code in ("KOS", "XKX") else code] = p["LABEL_Y"]

M = pd.read_csv(T / "average-monthly-surface-temperature.csv").dropna(subset=["code"])
M[["y", "m"]] = M["month"].str.split("-", expand=True).astype(int)
M = M[M.y <= LAST]
mcol = "temperature_2m"

rows = {}
for code in W.columns:
    s = W[code].loc[1960:]
    if s.notna().sum() < 66:
        continue
    tr, se, r2 = trend(s)
    g = M[M.code == code]
    e, r = (g[(g.y >= a) & (g.y <= b)].groupby("m")[mcol].mean() for a, b in ((1951, 1980), (1996, LAST)))
    iso2 = "XK" if code == "OWID_KOS" else getattr(pycountry.countries.get(alpha_3=code), "alpha_2", None)
    rows[code] = dict(name=name[code], iso2=iso2, note=NOTE.get(code), lat=rnd(lat.get(code), 2), trend=rnd(tr), se=rnd(se), r2=rnd(r2, 2),
                      early=[rnd(v, 1) for v in e] if len(e) == 12 else None,
                      recent=[rnd(v, 1) for v in r] if len(r) == 12 else None,
                      dm=[rnd(b - a) for a, b in zip(e, r)] if len(e) == 12 == len(r) else None,
                      a=[rnd(v, 2) for v in W[code].loc[1940:]])
K = pd.DataFrame({c: dict(trend=r["trend"], se=r["se"], lat=r["lat"]) for c, r in rows.items()}).T.astype(float)
bands = []
for lo in range(-60, 90, 10):
    b = K[(K.lat >= lo) & (K.lat < lo + 10)]
    if len(b) >= 3:
        bands.append([lo, lo + 10, rnd(b.trend.mean()), rnd(b.trend.min()), rnd(b.trend.max()), len(b)])
order = K.trend.sort_values(ascending=False).index.tolist()
north = K.dropna()[K.dropna().lat >= 0]

old = pd.read_csv(ROOT.parent / "data" / "country_year_anomalies.csv")
old_t = {c: np.polyfit(g[g.year >= 1960].year, g[g.year >= 1960].anomaly, 1)[0] * 10 for c, g in old.groupby("code")}
cmp_ = pd.DataFrame({"old": pd.Series(old_t), "new": K.trend}).dropna()

# season in which each northern country beyond the tropics warmed most
seas = {"winter": [11, 0, 1], "spring": [2, 3, 4], "summer": [5, 6, 7], "autumn": [8, 9, 10]}
season_of = {}
for c, r in rows.items():
    if r["dm"] and r["lat"] is not None and r["lat"] > TROPIC:
        season_of[c] = max(seas, key=lambda k: np.mean([r["dm"][i] for i in seas[k]]))
season_count = pd.Series(season_of).value_counts().to_dict()

# ------------------------------------------------------------------ what moves with it
# Law Dome ice core to 1958 (the publisher's smoothed yearly series: section 1 of the file, ten columns, CO2 in the sixth),
# then Mauna Loa
law = [l.split() for l in (RAW / "co2" / "law2006.txt").read_text(encoding="latin-1").splitlines()]
ice = pd.Series({int(r[0]): float(r[5]) for r in law if len(r) == 10 and r[0].isdigit() and float(r[4]) == int(r[0])})
mlo = pd.read_csv(RAW / "co2" / "co2_annmean_mlo.csv", comment="#").set_index("year")["mean"].loc[:LAST]
co2 = pd.concat([ice.loc[1850:1958], mlo.loc[1959:]])
assert len(co2) == LAST - 1850 + 1 and co2.notna().all()

sun = pd.read_csv(T / "silso_sunspots_annual_v2.csv", sep=";", header=None)
sun = pd.Series(sun[1].values, index=np.floor(sun[0]).astype(int)).loc[:LAST]
s11 = sun.rolling(11, center=True).mean().dropna()
t11 = H.v.rolling(11, center=True).mean().dropna()

oni = pd.read_csv(T / "oni.ascii.txt", sep=r"\s+")
o = oni.groupby("YR").ANOM.agg(["mean", "count"])
enso = o[o["count"] == 12]["mean"].loc[:LAST]
seq = oni.sort_values("YR", kind="stable").reset_index(drop=True)
# Oct (t-1) .. Mar (t): the winter peak of an El Nino comes before the warm calendar year
wint = {}
for y in range(1951, LAST + 1):
    p = pd.concat([seq[(seq.YR == y - 1) & seq.SEAS.isin(["SON", "OND", "NDJ"])], seq[(seq.YR == y) & seq.SEAS.isin(["DJF", "JFM", "FMA"])]])
    if len(p) == 6:
        wint[y] = p.ANOM.mean()
wint = pd.Series(wint)
wood = pd.read_csv(OUT / "wood_world.csv", index_col=0).wood_based_panels


def dt(v):
    x = np.arange(len(v), dtype=float)
    return v - np.polyval(np.polyfit(x, v, 1), x)


def three(b, first, last):
    d = pd.DataFrame({"a": H.v, "b": b}).loc[first:last].dropna()
    assert len(d) == last - first + 1, (first, last, len(d))
    a_, b_ = d.a.values, d.b.values
    return [rnd(stats.pearsonr(p, q)[0], 2) for p, q in ((a_, b_), (dt(a_), dt(b_)), (np.diff(a_), np.diff(b_)))]


F0, F1 = 1961, min(LAST, int(wood.dropna().index.max()))
r_enso_cal = three(enso, F0, F1)        # the same with El Nino taken over the calendar year, for the note under the chart
corr = {"co2": three(np.log(co2), F0, F1), "sun": three(sun, F0, F1), "enso": three(wint, F0, F1), "placebo": three(wood, F0, F1),
        "first": F0, "last": F1}

# departures from the straight line since 1975, against the preceding El Nino / La Nina winter
g = H.v.loc[1975:]
res = g - np.polyval(np.polyfit(g.index, g.values, 1), g.index)
re_ = pd.DataFrame({"r": res, "o": wint}).dropna()
r_enso, p_enso = stats.pearsonr(re_.o, re_.r)

full = pd.DataFrame({"t": H.v, "c": co2}).dropna()
fit = stats.linregress(np.log2(full.c / full.c.loc[1850:1900].mean()), full.t)
# out-of-sample test: fit on years up to 1990 only, then predict 1991-2025 from CO2
f90 = stats.linregress(np.log(full.c.loc[:1990]), full.t.loc[:1990])
pred = f90.intercept + f90.slope * np.log(full.c)
f90y = stats.linregress(full.index[full.index <= 1990], full.t.loc[:1990])
err_co2 = float((full.t - pred).loc[1991:].abs().mean())
err_last5 = float((full.t - pred).loc[LAST - 4:].mean())
err_line = float((full.t - (f90y.intercept + f90y.slope * full.index.values)).loc[1991:].abs().mean())

peak = int(s11.idxmax())
n = dict(
    temp_2024=rnd(H.v[2024], 2), temp_2025=rnd(H.v[LAST], 2), warmest=int(H.v.idxmax()), band_1850=rnd((H.hi - H.lo).loc[1850:1859].mean() / 2, 2),
    band_now=rnd((H.hi - H.lo).loc[2016:].mean() / 2, 2),
    tr75=rnd(win["1975-2025"][0], 2), tr75_se=rnd(win["1975-2025"][1], 2), tr1910=rnd(win["1910-1945"][0], 2), tr1945=rnd(win["1945-1975"][0], 2),
    tr98_12=rnd(win["1998-2012"][0], 2), tr98_12_se=rnd(win["1998-2012"][1], 2), tr98_25=rnd(win["1998-2025"][0], 2), tr98_25_se=rnd(win["1998-2025"][1], 2),
    r2_75=rnd(100 * win["1975-2025"][2], 0),
    nh_dec=rnd(NH.loc[2016:LAST].mean(), 2), sh_dec=rnd(SH.loc[2016:LAST].mean(), 2),
    starts_above0=sum(1 for r in starts if r[2] > 0), starts_n=len(starts),
    src_last=common_last, surf_lo=rnd(min(v["trend"] for k, v in sources.items() if k != "UAH"), 2),
    surf_hi=rnd(max(v["trend"] for k, v in sources.items() if k != "UAH"), 2), uah_tr=rnd(sources["UAH"]["trend"], 2), surf_gap=rnd(surface_gap, 2),
    dec_last=rnd(decades[-1][1], 2), dec_prev=rnd(decades[-2][1], 2), dec_first=rnd(decades[0][1], 2), dec_last_n=decades[-1][2],
    cet_first=rnd(ca.loc[1659:1900].mean(), 2), cet_now=rnd(ca.loc[1996:].mean(), 2), cet_diff=rnd(ca.loc[1996:].mean() - ca.loc[1659:1900].mean(), 2),
    cet_warm=int(ca.idxmax()), cet_warm_v=rnd(ca.max(), 1), cet_cold=int(ca.idxmin()), cet_cold_v=rnd(ca.min(), 1),
    cet50_now=rnd(c50.iloc[-1], 2), cet50_max=rnd(c50.max(), 2), cet50_max_end=int(c50.idxmax()), cet50_max_start=int(c50.idxmax()) - 49,
    cet50_now_se=rnd(trend(ca.loc[LAST - 49:])[1], 2), cet50_max_se=rnd(trend(ca.loc[c50.idxmax() - 49:c50.idxmax()])[1], 2),
    cet50_early=rnd(early50.max(), 2), cet50_early_end=int(early50.idxmax()), cet50_early_start=int(early50.idxmax()) - 49,
    cet30_early=rnd(c30.loc[:1900].max(), 1), cet30_early_end=int(c30.loc[:1900].idxmax()), cet30_early_start=int(c30.loc[:1900].idxmax()) - 29,
    cet30_now=rnd(c30.iloc[-1], 1),
    cet_jan=rnd(now_m.Jan - base_m.Jan, 1), cet_jun=rnd(now_m.Jun - base_m.Jun, 1),
    cet_mmax=rnd((now_m - base_m).max(), 1), cet_mmin=rnd((now_m - base_m).min(), 1),
    day=rnd(dn["max"].iloc[-1], 1), night=rnd(dn["min"].iloc[-1], 1),
    n_c=len(K), n_pos=int((K.trend - K.se > 0).sum()), n_up=int((K.trend > 0).sum()), k_hi=rnd(K.trend.max(), 2), k_lo=rnd(K.trend.min(), 2), k_med=rnd(K.trend.median(), 2),
    k_ratio=rnd(K.trend.max() / K.trend.min(), 0), lat_r=rnd(stats.spearmanr(north.lat, north.trend)[0], 2), n_north=len(north), n_lat=int(K.lat.notna().sum()),
    hi60=rnd(K[K.lat >= 60].trend.mean(), 2), n60=int((K.lat >= 60).sum()), trop=rnd(K[K.lat.abs() < TROPIC].trend.mean(), 2), ntrop=int((K.lat.abs() < TROPIC).sum()),
    n_season=len(season_of), n_winter=season_count.get("winter", 0), n_summer=season_count.get("summer", 0),
    n_spring=season_count.get("spring", 0), n_autumn=season_count.get("autumn", 0),
    pol=rnd(K.trend["POL"], 2), gbr=rnd(K.trend["GBR"], 2),
    r_co2_all=rnd(stats.pearsonr(np.log(full.c), full.t)[0], 2), per_doubling=rnd(fit.slope, 1), co2_first=rnd(co2.loc[1850:1859].mean(), 0), co2_last=rnd(co2.loc[LAST], 0),
    co2_rise=rnd(100 * (co2.loc[LAST] / co2.loc[1850:1859].mean() - 1), 0), r_enso_cal=r_enso_cal[2],
    err_co2=rnd(err_co2, 2), err_last5=rnd(err_last5, 2), err_line=rnd(err_line, 2), fit_to=1990,
    sun_peak=peak, sun_peak_v=rnd(s11.max(), 0), sun_now=rnd(s11.iloc[-1], 0), sun_now_y=int(s11.index[-1]), sun_drop=rnd(100 * (1 - s11.iloc[-1] / s11.max()), 0),
    t_since_peak=rnd(t11.iloc[-1] - t11.loc[peak], 2), r_enso=rnd(r_enso, 2), n_enso=len(re_),
    enso_span=rnd(np.polyfit(re_.o, re_.r, 1)[0] * (re_.o.max() - re_.o.min()), 2),
    old_mean=rnd(cmp_.old.mean(), 3), new_mean=rnd(cmp_.new.mean(), 3), old_nor=rnd(cmp_.old.get("NOR"), 2), new_nor=rnd(cmp_.new.get("NOR"), 2),
)
for k, v in corr.items():
    if isinstance(v, list):
        n[f"r_{k}_raw"], n[f"r_{k}_detr"], n[f"r_{k}_diff"] = v

site = dict(
    numbers=n,
    world=[[int(y), rnd(r.v), rnd(r.lo), rnd(r.hi)] for y, r in H.iterrows()], nh=pts(NH), sh=pts(SH),
    sources=sources, starts=starts, decades=decades,
    cet=dict(annual=pts(ca), mean30=pts(c30), trend50=pts(c50), month_change=[rnd(v) for v in (now_m - base_m)],
             day=pts(dn["max"]), night=pts(dn["min"])),
    countries=rows, order=order, bands=bands,
    co2=[[int(y), rnd(r.c), rnd(r.t)] for y, r in full.iterrows()], fit=dict(slope=rnd(f90.slope), icept=rnd(f90.intercept)),
    corr=corr, sun=pts(s11.loc[1850:]), t11=pts(t11),
    enso=[[int(y), rnd(r.o), rnd(r.r)] for y, r in re_.iterrows()],
)
find = dict(numbers=n, windows=win, corr=corr, season_count=season_count, icecore_minus_maunaloa_1959_1970_ppm=rnd((ice - mlo).loc[1959:1970].mean(), 2),
            sources={k: {q: v[q] for q in ("trend", "se", "first", "last")} for k, v in sources.items()},
            fastest=[[rows[c]["name"], rows[c]["trend"], rows[c]["se"]] for c in order[:12]],
            slowest=[[rows[c]["name"], rows[c]["trend"], rows[c]["se"]] for c in order[-12:]], bands=bands,
            old_vs_new=dict(mean_old=n["old_mean"], mean_new=n["new_mean"], n=len(cmp_), old_higher_in=int((cmp_.old > cmp_.new).sum()),
                            biggest=[[name[c], rnd(r.old, 2), rnd(r.new, 2)] for c, r in cmp_.assign(d=cmp_.old - cmp_.new).nlargest(5, "d").iterrows()]),
            no_latitude=[rows[c]["name"] for c in rows if rows[c]["lat"] is None])
(OUT / "findings_temperature.json").write_text(json.dumps(find, indent=1, ensure_ascii=False), encoding="utf-8")
if len(sys.argv) > 1:
    js = ("/* Generated by research/scripts/09_temperature_record.py in robertmaszkiewski/climate-analysis. Do not edit by hand. */\n"
          "window.CLIMATE = " + json.dumps(site, separators=(",", ":"), ensure_ascii=False, allow_nan=False) + ";\n")
    dest = Path(sys.argv[1]) / "climate-data.js"
    dest.write_text(js, encoding="utf-8", newline="\n")
    print("written", dest, f"{len(js):,} chars")
print(json.dumps(find, indent=None, ensure_ascii=False))
