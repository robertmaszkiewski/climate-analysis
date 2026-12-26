#!/usr/bin/env python3
"""Who is losing forest and who is gaining it - FAO FRA 2025 (country-reported).

FRA numbers are supplied by governments (flag A) or compiled by FAO as a desk
study (flag I). "Forest" is a land-use class: land that is officially forest
stays forest after a clear-cut if it is meant to regrow. That is why this
source is kept apart from the satellite record, which measures canopy.

Units in the source: 1000 ha (areas), million tonnes (carbon and biomass totals).
"""
import json
import zipfile
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw" / "forests" / "bulk-download_fra_2025.zip"
OUT = ROOT / "data" / "processed"
OUT.mkdir(parents=True, exist_ok=True)

z = zipfile.ZipFile(RAW)
load = lambda prefix: pd.read_csv(z.open(next(n for n in z.namelist()
                                              if n.startswith(prefix) and "/" not in n)), low_memory=False)
fy, iv = load("FRA_Years_"), load("Intervals_")
meta = fy.drop_duplicates("iso3").set_index("iso3")[["name", "regions", "subregions", "Desk study"]]
YEARS = [1990, 2000, 2010, 2015, 2020, 2025]
wide = lambda col: fy.pivot(index="iso3", columns="year", values=col)

area, land = wide("1a_forestArea"), wide("1a_landArea")
natural, planted = wide("1b_naturallyRegeneratingForest"), wide("1b_plantedForest")
assert area.notna().all().all(), "forest area must be complete"

# ---- world ---------------------------------------------------------------
both = natural.notna().all(axis=1) & planted.notna().all(axis=1)        # same countries in every year
world = pd.DataFrame({
    "forest_mha": area.sum() / 1000,
    "land_mha": land.sum() / 1000,
    "natural_mha_panel": natural[both].sum() / 1000,
    "planted_mha_panel": planted[both].sum() / 1000,
})
world["forest_pct_of_land"] = 100 * world.forest_mha / world.land_mha
world.round(2).to_csv(OUT / "fra_world.csv")

spans = [(1990, 2000), (2000, 2010), (2010, 2015), (2015, 2020), (2020, 2025), (2015, 2025), (1990, 2025)]
rate = lambda a: pd.Series({f"{y0}-{y1}": (a[y1] - a[y0]) / (y1 - y0) / 1000 for y0, y1 in spans})

# ---- regions ---------------------------------------------------------------
reg_kha = area.join(meta.regions).groupby("regions").sum()
reg_area = reg_kha / 1000
reg = reg_area.copy()
reg.columns = [f"area_{y}_mha" for y in YEARS]
reg = reg.join(reg_kha.apply(rate, axis=1).add_prefix("net_mha_per_yr_"))   # rate() expects 1000 ha
reg["pct_change_1990_2025"] = 100 * (reg_area[2025] / reg_area[1990] - 1)
reg.loc["WORLD"] = pd.concat([area.sum().div(1000).set_axis(reg.columns[:6]),
                              rate(area.sum()).add_prefix("net_mha_per_yr_"),
                              pd.Series({"pct_change_1990_2025": 100 * (area[2025].sum() / area[1990].sum() - 1)})])
reg.round(3).to_csv(OUT / "fra_regions.csv")

# ---- gross flows: only what countries actually reported --------------------
flows = []
for col, label in (("1d_deforestation", "deforestation"), ("1d_expansion", "expansion"),
                   ("1d_afforestation", "afforestation"), ("1d_nat_exp", "natural_expansion")):
    p = iv.pivot(index="iso3", columns="year", values=col)
    for period in p.columns:
        rep = p[period].notna()
        y_end = int(period[-4:])
        flows.append(dict(flow=label, period=period, mha_per_yr=p[period].sum() / 1000,
                          countries_reporting=int(rep.sum()),
                          share_of_world_forest_covered_pct=100 * area.loc[rep[rep].index, y_end].sum() / area[y_end].sum()))
flows = pd.DataFrame(flows)
flows.round(3).to_csv(OUT / "fra_gross_flows_reported.csv", index=False)

# ---- countries -------------------------------------------------------------
defo = iv.pivot(index="iso3", columns="year", values="1d_deforestation")
expa = iv.pivot(index="iso3", columns="year", values="1d_expansion")
# the totals above mix different sets of countries; this one keeps the countries that report deforestation for every period
every = defo.notna().all(axis=1)
same = dict(countries=int(every.sum()), share_of_world_forest_2025_pct=round(100 * float(area.loc[every[every].index, 2025].sum() / area[2025].sum()), 1),
            deforestation_mha_per_yr=(defo[every].sum() / 1000).round(2).to_dict())
c = meta.join(pd.DataFrame({
    "area_1990_kha": area[1990], "area_2015_kha": area[2015], "area_2025_kha": area[2025],
    "net_kha_per_yr_2015_2025": (area[2025] - area[2015]) / 10,
    "net_kha_per_yr_1990_2025": (area[2025] - area[1990]) / 35,
    "pct_change_1990_2025": 100 * (area[2025] / area[1990] - 1),
    "forest_pct_of_land_2025": 100 * area[2025] / land[2025],
    "planted_pct_of_forest_2025": 100 * planted[2025] / area[2025],
    "natural_change_kha_1990_2025": natural[2025] - natural[1990],
    "planted_change_kha_1990_2025": planted[2025] - planted[1990],
    "deforestation_kha_per_yr_2015_2025": defo[["2015-2020", "2020-2025"]].mean(axis=1, skipna=False),
    "expansion_kha_per_yr_2015_2025": expa[["2015-2020", "2020-2025"]].mean(axis=1, skipna=False),
}))
c.round(3).to_csv(OUT / "fra_countries.csv")

# ---- carbon in living forest biomass (same countries in every year) --------
agb, bgb = wide("2d_carbon_agb_total"), wide("2d_carbon_bgb_total")
panel = agb.notna().all(axis=1) & bgb.notna().all(axis=1)
carbon = pd.DataFrame({"living_biomass_gtc_panel": (agb[panel] + bgb[panel]).sum() / 1000,
                       "forest_mha_same_countries": area[panel].sum() / 1000})
carbon["tc_per_ha"] = carbon.living_biomass_gtc_panel * 1000 / carbon.forest_mha_same_countries
carbon.round(3).to_csv(OUT / "fra_carbon_stock.csv")

top = lambda col, n, asc: c.sort_values(col, ascending=asc).head(n)[["name", "regions", col, "pct_change_1990_2025", "Desk study"]]
findings = dict(
    countries=int(len(meta)), desk_studies=int((meta["Desk study"] == "Yes").sum()),
    world=world.round(2).to_dict("index"),
    world_net_mha_per_yr=rate(area.sum()).round(3).to_dict(),
    natural_planted_panel_countries=int(both.sum()),
    regions=reg.round(2).to_dict("index"),
    gross_flows_reported=flows.round(2).to_dict("records"),
    deforestation_same_countries=same,
    carbon_panel_countries=int(panel.sum()),
    carbon_panel_share_of_forest_2025_pct=round(100 * area.loc[panel, 2025].sum() / area[2025].sum(), 1),
    carbon=carbon.round(2).to_dict("index"),
    top_net_losers_2015_2025=top("net_kha_per_yr_2015_2025", 15, True).round(1).to_dict("records"),
    top_net_gainers_2015_2025=top("net_kha_per_yr_2015_2025", 15, False).round(1).to_dict("records"),
)
(OUT / "findings_forests_fao.json").write_text(json.dumps(findings, indent=1), encoding="utf-8")

pd.set_option("display.width", 230); pd.set_option("display.max_columns", 30)
print(f"{len(meta)} countries/areas; {findings['desk_studies']} are FAO desk studies (no country report)")
print("\n--- world (Mha) ---"); print(world.round(1))
print("\n--- net change, Mha/yr ---"); print(rate(area.sum()).round(2).to_dict())
print("\n--- regions ---")
print(reg[["area_1990_mha", "area_2025_mha", "pct_change_1990_2025", "net_mha_per_yr_1990-2000",
           "net_mha_per_yr_2015-2025"]].round(2))
print("\n--- gross flows as reported (incomplete: see coverage) ---"); print(flows.round(2).to_string(index=False))
print("\n--- deforestation, same countries in every period ---"); print(same)
print(f"\n--- carbon in living forest biomass, {int(panel.sum())} countries reporting every year "
      f"({findings['carbon_panel_share_of_forest_2025_pct']}% of world forest) ---"); print(carbon.round(2))
print("\n--- top net losers 2015-2025 (1000 ha/yr) ---"); print(top("net_kha_per_yr_2015_2025", 12, True).round(1).to_string())
print("\n--- top net gainers 2015-2025 (1000 ha/yr) ---"); print(top("net_kha_per_yr_2015_2025", 12, False).round(1).to_string())
