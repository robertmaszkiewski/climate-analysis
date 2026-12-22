#!/usr/bin/env python3
"""Burn it or build with it? What happens to the wood that is cut - FAOSTAT.

Claim under test (H3): "wood that is harvested ends up in buildings and keeps
its carbon locked away". What would support it: most harvested wood becomes
long-lived products. What would refute it: most of it is burned or turned into
short-lived products (paper).

FAOSTAT is official statistics, and wood fuel is hard to count because most of
it never passes through a market. The flag on every value says whether it is an
official figure (A) or an estimate (E, I, X); the share of estimates is reported.
"""
import json
import zipfile
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw" / "wood" / "Forestry_E_All_Data_(Normalized).zip"
OUT = ROOT / "data" / "processed"
OUT.mkdir(parents=True, exist_ok=True)

ITEMS = {1861: "roundwood", 1864: "wood_fuel", 1865: "industrial_roundwood",
         1868: "sawlogs_veneer_logs", 2038: "pulpwood", 1871: "other_industrial_roundwood",
         1872: "sawnwood", 1873: "wood_based_panels", 1875: "wood_pulp", 1876: "paper_paperboard"}
CONTINENTS = {5100: "Africa", 5200: "Americas", 5300: "Asia", 5400: "Europe", 5500: "Oceania"}
# in the release of 21 December 2026 FAO renamed "Production" of felled wood to "Removals quantity"
PRODUCED = ["Production", "Removals quantity"]
TC_PER_M3 = (0.20, 0.25, 0.30)   # dry wood ~0.4-0.6 t/m3, about half of it carbon

z = zipfile.ZipFile(RAW)
parts = []
for chunk in pd.read_csv(z.open("Forestry_E_All_Data_(Normalized).csv"), encoding="latin-1", chunksize=500_000,
                         usecols=["Area Code", "Area", "Item Code", "Element", "Year", "Unit", "Value", "Flag"]):
    parts.append(chunk[chunk.Element.isin(PRODUCED) & chunk["Item Code"].isin(ITEMS)])
d = pd.concat(parts)
d["item"] = d["Item Code"].map(ITEMS)
units = d.groupby("item").Unit.unique().map(list).to_dict()

world = d[d["Area Code"] == 5000].pivot(index="Year", columns="item", values="Value") / 1e6   # million m3 / Mt
world["wood_fuel_share_pct"] = 100 * world.wood_fuel / world.roundwood
world.round(3).to_csv(OUT / "wood_world.csv")
last = int(world.roundwood.dropna().index.max())
assert abs(world.wood_fuel + world.industrial_roundwood - world.roundwood).max() < 0.01, "fuel + industrial must equal roundwood"

cont = d[d["Area Code"].isin(CONTINENTS) & (d.Year == last) & d.item.isin(["roundwood", "wood_fuel", "industrial_roundwood"])]
cont = cont.assign(area=cont["Area Code"].map(CONTINENTS)).pivot(index="area", columns="item", values="Value") / 1e6
cont["wood_fuel_share_pct"] = 100 * cont.wood_fuel / cont.roundwood
cont.round(2).to_csv(OUT / "wood_by_continent.csv")
assert abs(cont.roundwood.sum() - world.loc[last, "roundwood"]) < 0.5, "continents must add up to the world"

countries = d[(d["Area Code"] < 5000) & (d["Area Code"] != 351) & (d.Year == last)]   # 351 = "China" aggregate of mainland, HK, Macao, Taiwan
cw = countries.pivot_table(index="Area", columns="item", values="Value") / 1e6
cw["wood_fuel_share_pct"] = 100 * cw.wood_fuel / cw.roundwood
cw.round(3).to_csv(OUT / "wood_by_country.csv")

# how much of the wood-fuel total rests on estimates rather than official figures
fuel = countries[countries.item == "wood_fuel"]
flag_share = (fuel.groupby("Flag").Value.sum() / fuel.Value.sum() * 100).round(1).to_dict()
ind = countries[countries.item == "industrial_roundwood"]
flag_share_ind = (ind.groupby("Flag").Value.sum() / ind.Value.sum() * 100).round(1).to_dict()

w = world.loc[last]
carbon = {name: [round(float(w[name] * f / 1000), 2) for f in TC_PER_M3]      # GtC, low/mid/high
          for name in ("roundwood", "wood_fuel", "industrial_roundwood", "sawnwood", "wood_based_panels")}
findings = dict(
    latest_year=last, units=units,
    world_latest={k: round(float(v), 2) for k, v in w.items()},
    world_1961={k: round(float(v), 2) for k, v in world.loc[1961].items()},
    by_continent=cont.round(2).to_dict("index"),
    top_wood_fuel=cw.sort_values("wood_fuel", ascending=False).head(10)[["wood_fuel", "roundwood", "wood_fuel_share_pct"]].round(1).to_dict("index"),
    top_industrial=cw.sort_values("industrial_roundwood", ascending=False).head(10)[["industrial_roundwood", "roundwood", "wood_fuel_share_pct"]].round(1).to_dict("index"),
    wood_fuel_value_by_flag_pct=flag_share, industrial_value_by_flag_pct=flag_share_ind,
    carbon_gtc_low_mid_high=carbon, tc_per_m3_assumed=TC_PER_M3,
)
(OUT / "findings_wood_use.json").write_text(json.dumps(findings, indent=1), encoding="utf-8")

pd.set_option("display.width", 230); pd.set_option("display.max_columns", 30)
print("units:", units)
print(f"\n--- world, selected years (million m3; pulp and paper in Mt) ---")
print(world.loc[[1961, 1980, 2000, 2010, 2020, last]].round(1).T)
print(f"\n--- by continent, {last} (million m3) ---"); print(cont.round(1))
print(f"\n--- top wood-fuel countries, {last} ---"); print(cw.sort_values("wood_fuel", ascending=False).head(10)[["wood_fuel", "roundwood", "wood_fuel_share_pct"]].round(1))
print(f"\n--- top industrial-roundwood countries, {last} ---"); print(cw.sort_values("industrial_roundwood", ascending=False).head(10)[["industrial_roundwood", "roundwood", "wood_fuel_share_pct"]].round(1))
print("\nwood fuel volume by data flag, %:", flag_share, "| industrial roundwood:", flag_share_ind)
print("carbon in one year of harvest, GtC (low/mid/high):", carbon)
