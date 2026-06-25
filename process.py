#!/usr/bin/env python3
"""Compute per-country warming metrics + global series -> site_data.json, with validation."""
import pandas as pd, numpy as np, json, datetime

DATA = "/sessions/confident-gallant-babbage/mnt/outputs/data"
OUT  = "/sessions/confident-gallant-babbage/mnt/outputs"

c = pd.read_csv(f"{DATA}/country_year_anomalies.csv")
g = pd.read_csv(f"{DATA}/global_anomaly_1850_2025.csv")

def slope_per_decade(years, vals):
    """OLS slope (deg C per decade) and r^2."""
    years = np.asarray(years, float); vals = np.asarray(vals, float)
    m = np.isfinite(vals)
    if m.sum() < 3: return None, None
    x, y = years[m], vals[m]
    b1, b0 = np.polyfit(x, y, 1)
    yhat = b0 + b1*x
    ss_res = np.sum((y-yhat)**2); ss_tot = np.sum((y-np.mean(y))**2)
    r2 = 1 - ss_res/ss_tot if ss_tot > 0 else None
    return b1*10.0, (round(r2,3) if r2 is not None else None)

EARLY = [1950,1955,1960,1965]
RECENT= [2020,2021,2022,2023,2024,2025]

import pycountry
def numeric_iso(alpha3):
    if alpha3 == "OWID_KOS": return 383   # Kosovo (user-assigned)
    try:
        rec = pycountry.countries.get(alpha_3=alpha3)
        return int(rec.numeric) if rec and rec.numeric else None
    except Exception:
        return None

countries = {}
numToCode = {}
rows = []
for code, sub in c.groupby("code"):
    sub = sub.sort_values("year")
    name = sub.entity.iloc[0]
    yv = dict(zip(sub.year.astype(int), sub.anomaly.round(2)))
    t60, r2_60 = slope_per_decade(sub.loc[sub.year>=1960,"year"], sub.loc[sub.year>=1960,"anomaly"])
    t75, r2_75 = slope_per_decade(sub.loc[sub.year>=1975,"year"], sub.loc[sub.year>=1975,"anomaly"])
    early = sub.loc[sub.year.isin(EARLY),"anomaly"].mean()
    recent= sub.loc[sub.year.isin(RECENT),"anomaly"].mean()
    total = recent - early
    rec = dict(
        code=code, name=name,
        trend60=round(t60,3) if t60 is not None else None,
        trend75=round(t75,3) if t75 is not None else None,
        r2=r2_60,
        early=round(early,2), recent=round(recent,2), total=round(total,2),
        v2024=round(yv.get(2024, np.nan),2), v2025=round(yv.get(2025, np.nan),2),
        num=numeric_iso(code),
        years={int(k):float(v) for k,v in yv.items()},
    )
    countries[code]=rec
    if rec["num"] is not None: numToCode[rec["num"]]=code
    rows.append(rec)

df = pd.DataFrame(rows)

# ---- global series ----
gw = g[g.entity=="World"].sort_values("year")
gnh= g[g.entity=="Northern Hemisphere"].sort_values("year")
gsh= g[g.entity=="Southern Hemisphere"].sort_values("year")
gyears = sorted(set(gw.year.astype(int)))
global_series = []
wmap=dict(zip(gw.year.astype(int),gw.anomaly)); nmap=dict(zip(gnh.year.astype(int),gnh.anomaly)); smap=dict(zip(gsh.year.astype(int),gsh.anomaly))
for y in gyears:
    if y>2025: continue  # drop provisional 2026 partial
    global_series.append(dict(year=y,
        world=round(float(wmap.get(y,np.nan)),3),
        nh=round(float(nmap.get(y,np.nan)),3),
        sh=round(float(smap.get(y,np.nan)),3)))

def gslope(d, y0, y1):
    sub = gw[(gw.year>=y0)&(gw.year<=y1)]
    s,r2 = slope_per_decade(sub.year, sub.anomaly); return s,r2

g_1975,_ = gslope(gw,1975,2025)
g_1880,_ = gslope(gw,1880,2025)
g_1850,_ = gslope(gw,1850,2025)
g_total = float(wmap[2024])  # vs ~1850-1900 ref used by OWID

# ---- rankings ----
rank = df.dropna(subset=["trend60"]).sort_values("trend60", ascending=False)
fastest = rank.head(15)[["code","name","trend60","total","v2024"]].to_dict("records")
slowest = rank.tail(12).sort_values("trend60")[["code","name","trend60","total","v2024"]].to_dict("records")

# color scale bounds (robust)
allv = c.anomaly.values
lo, hi = np.nanpercentile(allv,1), np.nanpercentile(allv,99)

site = dict(
    meta=dict(
        generated=datetime.date.today().isoformat(),
        n_countries=len(countries), years=sorted(int(y) for y in c.year.unique()),
        scale_lo=round(float(lo),2), scale_hi=round(float(hi),2),
        global_trend_per_decade_since1975=round(float(g_1975),3),
        global_trend_per_decade_since1880=round(float(g_1880),3),
        global_warming_since_preindustrial_2024=round(float(g_total),2),
    ),
    global_series=global_series,
    countries=countries,
    numToCode=numToCode,
    rankings=dict(fastest=fastest, slowest=slowest),
)
with open(f"{OUT}/site_data.json","w") as f:
    json.dump(site, f, separators=(",",":"))

# ================= VALIDATION =================
print("=== GLOBAL (World, HadCRUT5) ===")
print(f"trend since 1975 : {g_1975:.3f} °C/decade   (literature ~0.18-0.21)")
print(f"trend since 1880 : {g_1880:.3f} °C/decade")
print(f"trend since 1850 : {g_1850:.3f} °C/decade")
print(f"World 1850={wmap[1850]:.2f}  1900={wmap[1900]:.2f}  1950={wmap[1950]:.2f}  2000={wmap[2000]:.2f}  2024={wmap[2024]:.2f}")
print()
print("=== KEY COUNTRIES (trend since 1960, °C/decade ; total recent-early) ===")
for cc in ["POL","GBR","DEU","USA","RUS","CHN","IND","BRA","AUS","CAN","KAZ","GRL","NOR","SWE","FIN","COD","NGA","IDN"]:
    if cc in countries:
        r=countries[cc]; print(f"  {cc} {r['name'][:18]:18s} trend60={r['trend60']:+.3f}  trend75={r['trend75']:+.3f}  total={r['total']:+.2f}  r2={r['r2']}")
print()
print("=== FASTEST-WARMING (top 12 by trend since 1960) ===")
for r in fastest[:12]: print(f"  {r['code']} {r['name'][:22]:22s} {r['trend60']:+.3f} °C/dec   total {r['total']:+.2f}")
print()
print("=== SLOWEST / near-flat (bottom 12) ===")
for r in slowest: print(f"  {r['code']} {r['name'][:22]:22s} {r['trend60']:+.3f} °C/dec   total {r['total']:+.2f}")
print()
# Arctic amplification: high-latitude vs tropical groups
highlat=["GRL","ISL","NOR","SWE","FIN","RUS","CAN","EST","LVA","LTU","KAZ","MNG"]
tropic =["COD","COG","BRA","IDN","COL","KEN","NGA","ECU","UGA","TZA","GAB","MYS"]
hm=np.mean([countries[x]["trend60"] for x in highlat if x in countries])
tm=np.mean([countries[x]["trend60"] for x in tropic if x in countries])
print("=== ARCTIC AMPLIFICATION ===")
print(f"  high-latitude mean trend60 = {hm:.3f} C/dec")