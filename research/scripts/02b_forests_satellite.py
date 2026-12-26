#!/usr/bin/env python3
"""Tree cover loss seen from orbit - Global Forest Watch / UMD (Landsat), 2001-2025.

This is the independent check on the government-reported FAO figures. It
measures something different: "tree cover" is any vegetation taller than 5 m
(natural forest or plantation) and "loss" is any removal or death of canopy,
including fire and routine harvest in a managed forest that will regrow. So
loss here is NOT deforestation, and the file has no matching annual gain
series - it can show where canopy disappeared, not the net change.

All figures use the 30% canopy-density threshold.
"""
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
XLSX = ROOT / "data" / "raw" / "forests" / "gfw_global_2025.xlsx"
OUT = ROOT / "data" / "processed"
sheet = lambda name: pd.read_excel(XLSX, sheet_name=name)

loss = sheet("Country tree cover loss")
# China, India and Pakistan appear on several rows (disputed territories are listed
# separately under the same name), so rows are summed per country
loss = loss[loss.threshold == 30].groupby("country").sum(numeric_only=True)
ycols = [c for c in loss.columns if c.startswith("tc_loss_ha_")]
years = [int(c[-4:]) for c in ycols]
world = (loss[ycols].sum() / 1e6).set_axis(years)
extent_2000 = loss.extent_2000_ha.sum() / 1e6

prim = sheet("Country primary loss").groupby("country").sum(numeric_only=True)
pcols = [c for c in prim.columns if c.startswith("tc_loss_ha_")]
prim_world = (prim[pcols].sum() / 1e6).set_axis([int(c[-4:]) for c in pcols])

drv = sheet("Country drivers")
drv_year = drv.pivot_table(index="year", columns="driver", values="tc_loss_ha", aggfunc="sum") / 1e6
assert abs(drv_year.sum(axis=1) - world).max() < 0.6, "driver classes should add up to total loss"

annual = pd.DataFrame({"tree_cover_loss_mha": world, "tropical_primary_loss_mha": prim_world}).join(drv_year.add_prefix("driver_"))
annual.index.name = "year"
annual.round(3).to_csv(OUT / "gfw_world_annual.csv")

# ---- what drives the rise --------------------------------------------------
# The file gives every 1 km cell ONE cause for the whole of 2001-2025 and dates it by the year of loss, so a split
# by year is an approximation. Fire is the class that can be checked: UMD maps it pixel by pixel for every year.
CAUSES = {"fire": ["Wildfire"], "shifting": ["Shifting cultivation"], "logging": ["Logging"],
          "permanent": ["Permanent agriculture", "Hard commodities", "Settlements & Infrastructure"], "other": ["Other natural disturbances"]}
cause = pd.DataFrame({k: drv_year[v].sum(axis=1) for k, v in CAUSES.items()})
page = (ROOT / "data" / "raw" / "forests" / "umd_fire_loss_yearly_chart.html").read_text(encoding="utf-8")
points = json.loads(re.search(r"_Flourish_data\s*=\s*(\{.*?\})\s*[,;]\s*\n", page, re.S).group(1))["data"]
fire_yearly = pd.Series({int(r["label"][:4]): float(r["value"][1]) / 1e6 for r in points})     # [3-year mean, yearly value], ha
assert list(fire_yearly.index) == years, "the yearly fire series should cover the same years"
assert abs(fire_yearly - cause.fire).max() < 1, "the two fire series should agree"

def slope(s):
    """Trend per year and its standard error, widened for lag-1 autocorrelation (same rule as 04 and 09)."""
    t = s.index.values.astype(float)
    b, a = np.polyfit(t, s.values, 1)
    r = s.values - (a + b * t)
    rho = max(0.0, np.corrcoef(r[1:], r[:-1])[0, 1])
    se = np.sqrt(r @ r / (len(t) - 2) / ((t - t.mean()) ** 2).sum()) * np.sqrt((1 + rho) / (1 - rho))
    return [round(float(b), 2), round(float(se), 2)]

early = cause.loc[2001:2010].mean()
def share_of_rise(y0, y1):
    up = cause.loc[y0:y1].mean() - early
    return (100 * up / up.sum()).round(1).to_dict()
risen = lambda s: float(s.loc[2016:2025].mean() - s.loc[2001:2010].mean())
rise = dict(
    mean_2001_2010=early.round(2).to_dict(), mean_2016_2025=cause.loc[2016:2025].mean().round(2).to_dict(),
    rise_mha_per_yr=round(float(cause.loc[2016:2025].mean().sum() - early.sum()), 2), share_pct=share_of_rise(2016, 2025),
    share_pct_if_late_is_2016_2020=share_of_rise(2016, 2020), share_pct_if_late_is_2021_2025=share_of_rise(2021, 2025),
    fire_share_pct_yearly_umd_series=round(100 * risen(fire_yearly) / risen(world), 1),
    trend_since_2015_mha_per_yr={**{k: slope(cause.loc[2015:, k]) for k in cause}, "total": slope(world.loc[2015:])},
    shifting_by_year={y: round(float(cause.shifting[y]), 2) for y in range(2010, 2016)},
)

# ---- fire and permanent clearing apart, and what the cleared land became ----
PERIODS = {f"{a}-{a + 4}": (a, a + 4) for a in range(2001, 2026, 5)}
USES = {"farmland": "Permanent agriculture", "mines_energy": "Hard commodities", "towns_roads": "Settlements & Infrastructure"}
use_total = {k: float(drv_year[v].sum()) for k, v in USES.items()}
towns = drv[drv.driver == USES["towns_roads"]].groupby("country").tc_loss_ha.sum().sort_values(ascending=False) / 1e6
split = dict(
    by_period_mha_per_yr={k: cause.loc[a:b].mean().round(2).to_dict() for k, (a, b) in PERIODS.items()},
    fire_yearly_umd_mha={int(y): round(float(v), 2) for y, v in fire_yearly.items()},
    fire_above_permanent_years=[int(y) for y in cause.index if cause.fire[y] > cause.permanent[y]],
    permanent_use_mha={k: round(v, 2) for k, v in use_total.items()},
    permanent_use_pct={k: round(100 * v / sum(use_total.values()), 1) for k, v in use_total.items()},
    towns_roads_pct_of_all_loss=round(100 * use_total["towns_roads"] / float(drv_year.to_numpy().sum()), 2),
    towns_roads_by_period={k: round(float(drv_year.loc[a:b, USES["towns_roads"]].mean()), 3) for k, (a, b) in PERIODS.items()},
    towns_roads_top_countries_mha=towns.head(10).round(3).to_dict(),
)

c = pd.DataFrame({
    "tree_cover_2000_mha": loss.extent_2000_ha / 1e6,
    "loss_2001_2025_mha": loss[ycols].sum(axis=1) / 1e6,
    "loss_2016_2025_mha_per_yr": loss[[f"tc_loss_ha_{y}" for y in range(2016, 2026)]].mean(axis=1) / 1e6,
    "loss_2025_mha": loss.tc_loss_ha_2025 / 1e6,
})
c["loss_pct_of_2000_cover"] = 100 * c.loss_2001_2025_mha / c.tree_cover_2000_mha
c["tropical_primary_loss_2002_2025_mha"] = prim[pcols].sum(axis=1) / 1e6
fire_share = drv.pivot_table(index="country", columns="driver", values="tc_loss_ha", aggfunc="sum")
c["wildfire_pct_of_loss"] = 100 * fire_share.get("Wildfire", 0) / fire_share.sum(axis=1)
c["permanent_agriculture_pct_of_loss"] = 100 * fire_share.get("Permanent agriculture", 0) / fire_share.sum(axis=1)
c.round(4).to_csv(OUT / "gfw_countries.csv")

carbon = sheet("Country carbon data")
carbon = carbon[carbon.iloc[:, 1] == 30]
flux = {k: round(float(carbon[col].sum() / 1e9), 2) for k, col in
        (("gross_emissions_gtco2e_per_yr", next(c_ for c_ in carbon.columns if "gross_emissions" in c_ and "yr-1" in c_)),
         ("gross_removals_gtco2_per_yr", next(c_ for c_ in carbon.columns if "gross_removals" in c_)),
         ("net_flux_gtco2e_per_yr", next(c_ for c_ in carbon.columns if "net_flux" in c_)))}

drv_total = drv_year.sum()
findings = dict(
    threshold_pct=30, tree_cover_2000_mha=round(float(extent_2000), 1),
    loss_total_2001_2025_mha=round(float(world.sum()), 1),
    loss_pct_of_2000_cover=round(100 * float(world.sum()) / float(extent_2000), 1),
    world_annual_mha={int(k): round(float(v), 2) for k, v in world.items()},
    mean_2001_2010=round(float(world.loc[2001:2010].mean()), 4), mean_2016_2025=round(float(world.loc[2016:2025].mean()), 4),
    tropical_primary_annual_mha={int(k): round(float(v), 2) for k, v in prim_world.items()},
    drivers_share_2001_2025_pct=(100 * drv_total / drv_total.sum()).round(1).to_dict(),
    drivers_share_2025_pct=(100 * drv_year.loc[2025] / drv_year.loc[2025].sum()).round(1).to_dict(),
    rise_by_cause=rise, fire_and_clearing=split,
    top_loss_2001_2025=c.sort_values("loss_2001_2025_mha", ascending=False).head(12).round(2).to_dict("index"),
    modelled_forest_carbon_flux_2001_2025=flux,
)
(OUT / "findings_forests_satellite.json").write_text(json.dumps(findings, indent=1), encoding="utf-8")

pd.set_option("display.width", 240); pd.set_option("display.max_columns", 30)
print(f"tree cover in 2000 (>=30% canopy): {extent_2000:,.0f} Mha; lost 2001-2025: {world.sum():,.0f} Mha ({findings['loss_pct_of_2000_cover']}%)")
print("annual loss, Mha:", {k: round(float(v), 1) for k, v in world.items()})
print(f"mean 2001-2010: {findings['mean_2001_2010']} Mha/yr; mean 2016-2025: {findings['mean_2016_2025']} Mha/yr")
print("tropical primary forest loss, Mha:", {k: round(float(v), 2) for k, v in prim_world.items()})
print("\ndominant driver, share of loss 2001-2025 (%):", findings["drivers_share_2001_2025_pct"])
print("dominant driver, share of loss in 2025 (%):  ", findings["drivers_share_2025_pct"])
print("\n--- what drives the rise, 2001-2010 to 2016-2025 ---")
for k, v in rise.items():
    print(f"{k}: {v}")
print("\n--- fire and permanent clearing apart ---")
for k, v in split.items():
    print(f"{k}: {v}")
print("\n--- top countries by canopy lost 2001-2025 ---")
print(c.sort_values("loss_2001_2025_mha", ascending=False).head(12).round(2).to_string())
print("\nGFW modelled forest carbon flux, 2001-2025 average:", flux)
