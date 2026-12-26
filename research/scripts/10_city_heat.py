#!/usr/bin/env python3
"""Is a city warmer than the land around it, and do concrete and tall buildings explain it?

The criteria were written down before the first run: research/hypothesis-11-cities.md.

Two measurements, never mixed:
  * land SURFACE temperature from the Aqua satellite (MODIS MYD11A2, 8-day, 1 km, 2019)
  * AIR temperature at weather stations (NOAA GHCN-Daily, 2018-2020)
Buildings come from the European Commission's GHSL grids (1 km, 2020).

The satellite tiles are read from Microsoft's public copy and only the cells around
the selected cities are kept, in data/raw/cities/modis_2019/ (one file per tile).

Usage:  python scripts/10_city_heat.py
"""
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
import requests
from pyproj import Transformer
from rasterio.io import MemoryFile
from scipy.ndimage import distance_transform_edt, uniform_filter
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw" / "cities"
CACHE = RAW / "modis_2019"
OUT = ROOT / "data" / "processed"
GRID = {k: RAW / v for k, v in dict(
    smod="GHS_SMOD_E2020_GLOBE_R2023A_54009_1000_V2_0.tif", pop="GHS_POP_E2020_GLOBE_R2023A_54009_1000_V1_0.tif",
    surf="GHS_BUILT_S_E2020_GLOBE_R2023A_54009_1000_V1_0.tif", vol="GHS_BUILT_V_E2020_GLOBE_R2023A_54009_1000_V1_0.tif",
    land="GHS_LAND_E2018_GLOBE_R2022A_54009_1000_V1_0.tif").items()}
STAC = "https://planetarycomputer.microsoft.com/api/stac/v1/search"
TOKEN = "https://planetarycomputer.microsoft.com/api/sas/v1/token/modiseuwest/modis-061-cogs"
DEM = "https://copernicus-dem-90m.s3.amazonaws.com/{0}/{0}.tif"

YEAR, CELL_M2 = 2019, 1e6
RING_KM, SUBURB_KM, MAX_DZ = 50, 10, 100      # open land up to 50 km out; slopes up to 10 km out; height difference, m
RURAL_MAX, BUILT_MIN, CITY_STATION_MIN = 0.05, 0.05, 0.20
MIN_REF, MIN_COMPOSITES, MIN_VISIBLE = 30, 12, 0.30
LAPSE, MIN_DAYS, STATION_YEARS = 6.5, 600, (2018, 2019, 2020)
DRAWS, SEED = 10_000, 11

to_ll = Transformer.from_crs("ESRI:54009", "EPSG:4326", always_xy=True)
to_moll = Transformer.from_crs("EPSG:4326", "ESRI:54009", always_xy=True)
SIN_R, SIN_X, SIN_Y, SIN_T = 6371007.181, -20015109.354, 10007554.677, 1111950.5196666666


def read(name, window=None):
    with rasterio.open(GRID[name]) as s:
        a = s.read(1, window=window).astype("f8")
        if s.nodata is not None:
            a[a == s.nodata] = np.nan
        return a


# ---------------------------------------------------------------- cities
def pick_cities():
    """Largest urban centre of every country, one million people or more. No hand picking."""
    with rasterio.open(GRID["smod"]) as s:
        smod, tr = s.read(1), s.transform
    r, c = np.nonzero(smod == 30)
    width = smod.shape[1]
    key = r.astype("i8") * width + c
    links = []
    for step in (1, width):                                   # neighbour to the right, neighbour below
        at = np.searchsorted(key, key + step)
        at[at == key.size] = 0
        hit = key[at] == key + step
        links.append((np.nonzero(hit)[0], at[hit]))
    a, b = (np.concatenate(x) for x in zip(*links))
    _, label = connected_components(coo_matrix((np.ones(a.size), (a, b)), shape=(key.size,) * 2), directed=False)
    pop = np.nan_to_num(read("pop")[r, c])
    cells = pd.DataFrame(dict(r=r, c=c, label=label, pop=pop))
    total = cells.groupby("label")["pop"].sum()
    peak = cells.loc[cells.groupby("label")["pop"].idxmax()].set_index("label")
    big = peak[total.reindex(peak.index) >= 1e6].copy()
    big["people"] = total.reindex(big.index)
    lon, lat = to_ll.transform(tr.c + (big.c + 0.5) * tr.a, tr.f + (big.r + 0.5) * tr.e)
    pts = gpd.GeoDataFrame(big, geometry=gpd.points_from_xy(lon, lat), crs=4326)
    world = gpd.read_file(RAW / "ne_10m_admin_0_countries.zip")[["ADMIN", "NAME_PL", "CONTINENT", "geometry"]]
    pts = gpd.sjoin_nearest(pts.to_crs(3857), world.to_crs(3857)).to_crs(4326)
    pts = pts[~pts.index.duplicated()]
    chosen = pts.sort_values("people", ascending=False).drop_duplicates("ADMIN")
    places = gpd.read_file(RAW / "ne_10m_populated_places.zip")
    px, py = to_moll.transform(places.geometry.x.values, places.geometry.y.values)
    places["r"], places["c"] = ((py - tr.f) / tr.e).astype(int), ((px - tr.c) / tr.a).astype(int)
    lab = pd.Series(label, index=key)
    places["label"] = lab.reindex(places.r.astype("i8") * width + places.c).values
    named = places.sort_values("POP_MAX", ascending=False).drop_duplicates("label").set_index("label")
    out = []
    for lb, row in chosen.iterrows():
        if lb in named.index:
            en, pl = named.loc[lb, "NAME_EN"] or named.loc[lb, "NAME"], named.loc[lb, "NAME_PL"]
        else:                                                 # no named place inside: take the nearest one
            j = int(np.hypot(places.r - row.r, places.c - row.c).idxmin())
            en, pl = places.loc[j, "NAME_EN"] or places.loc[j, "NAME"], places.loc[j, "NAME_PL"]
        out.append(dict(label=int(lb), city=en, city_pl=pl or en, country=row.ADMIN, country_pl=row.NAME_PL,
                        continent=row.CONTINENT, people=float(row.people), lon=row.geometry.x, lat=row.geometry.y))
    return pd.DataFrame(out), cells, smod, tr


def elevation(lon, lat):
    """Copernicus DEM (90 m) averaged to about 700 m, sampled at each cell; sea tiles do not exist and give 0."""
    z = np.zeros(lon.size)
    for la in np.unique(np.floor(lat)):
        for lo in np.unique(np.floor(lon[np.floor(lat) == la])):
            inside = (np.floor(lat) == la) & (np.floor(lon) == lo)
            name = (f"Copernicus_DSM_COG_30_{'N' if la >= 0 else 'S'}{abs(int(la)):02d}_00_"
                    f"{'E' if lo >= 0 else 'W'}{abs(int(lo)):03d}_00_DEM")
            r = requests.get(DEM.format(name), timeout=120)
            if r.status_code == 404:
                continue
            r.raise_for_status()
            with MemoryFile(r.content) as m, m.open() as s:
                a = s.read(1, out_shape=(150, 150), resampling=rasterio.enums.Resampling.average)
            i = np.clip(((la + 1 - lat[inside]) * 150).astype(int), 0, 149)
            z[inside] = a[i, np.clip(((lon[inside] - lo) * 150).astype(int), 0, 149)]
    return z


def city_cells(row, cells, smod, tr):
    me = cells[cells.label == row.label]
    r0, r1, c0, c1 = me.r.min() - RING_KM, me.r.max() + RING_KM + 1, me.c.min() - RING_KM, me.c.max() + RING_KM + 1
    win = rasterio.windows.Window(c0, r0, c1 - c0, r1 - r0)
    centre = np.zeros((r1 - r0, c1 - c0), bool)
    centre[me.r - r0, me.c - c0] = True
    dist = distance_transform_edt(~centre)
    keep = dist <= RING_KM
    rr, cc = np.nonzero(keep)
    lon, lat = to_ll.transform(tr.c + (cc + c0 + 0.5) * tr.a, tr.f + (rr + r0 + 0.5) * tr.e)
    surf, vol, land = (np.nan_to_num(read(k, win)[keep]) for k in ("surf", "vol", "land"))
    x, y = SIN_R * np.radians(lon) * np.cos(np.radians(lat)), SIN_R * np.radians(lat)
    h, v = ((x - SIN_X) / SIN_T).astype(int), ((SIN_Y - y) / SIN_T).astype(int)
    d = pd.DataFrame(dict(label=row.label, r=rr + r0, c=cc + c0, lon=lon, lat=lat, dist=dist[keep], smod=smod[r0:r1, c0:c1][keep],
                          built=surf / CELL_M2, height=np.where(surf > 0, vol / np.maximum(surf, 1), 0.0), land=land / CELL_M2,
                          around=uniform_filter(np.nan_to_num(read("surf", win)) / CELL_M2, 7)[keep],   # built-up share of the 7 x 7 km around
                          middle=np.hypot(rr + r0 - me.r.mean(), cc + c0 - me.c.mean()),
                          h=h, v=v, pr=((SIN_Y - v * SIN_T - y) / SIN_T * 1200).astype(int),
                          pc=((x - SIN_X - h * SIN_T) / SIN_T * 1200).astype(int)))
    d["elev"] = elevation(d.lon.values, d.lat.values)
    return d


# ---------------------------------------------------------------- satellite
def tile_series(h, v, pr, pc):
    """Every 8-day composite of 2019 for the wanted pixels of one tile: raw counts, 0 = no reading."""
    f = CACHE / f"h{h:02d}v{v:02d}.npz"
    want = np.unique(pr.astype("i8") * 1200 + pc)
    if f.exists():
        z = np.load(f)
        if np.array_equal(z["pixels"], want):
            return z
    q = dict(collections=["modis-11A2-061"], datetime=f"{YEAR}-01-01T00:00:00Z/{YEAR}-12-31T23:59:59Z", limit=250,
             query={"modis:horizontal-tile": {"eq": int(h)}, "modis:vertical-tile": {"eq": int(v)}, "platform": {"eq": "aqua"}})
    r = requests.post(STAC, json=q, timeout=60)
    r.raise_for_status()
    items = sorted((i for i in r.json()["features"] if i["id"].startswith(f"MYD11A2.A{YEAR}")), key=lambda i: i["id"])
    items = list({i["id"].split(".")[1]: i for i in items}.values())   # some dates come in two processings: keep the later one
    token = requests.get(TOKEN, timeout=60).json()["token"]

    def one(job):
        item, band = job
        for attempt in range(4):
            g = requests.get(item["assets"][band]["href"] + "?" + token, timeout=120)
            if g.status_code == 200:
                break
        g.raise_for_status()
        with MemoryFile(g.content) as m, m.open() as s:
            return s.read(1).ravel()[want].astype("u2")

    with ThreadPoolExecutor(8) as ex:
        day = np.array(list(ex.map(one, [(i, "LST_Day_1km") for i in items])))
        night = np.array(list(ex.map(one, [(i, "LST_Night_1km") for i in items])))
    np.savez_compressed(f, pixels=want, day=day, night=night, items=np.array([i["id"] for i in items]))
    return np.load(f)


def attach_lst(d):
    """Two arrays, composites x cells, in degC with NaN where the satellite saw nothing."""
    tiles = {}
    groups = {k: g.index.values for k, g in d.groupby(["h", "v"])}
    with ThreadPoolExecutor(5) as ex:
        for k, z in zip(groups, ex.map(lambda k: tile_series(*k, d.pr.values[groups[k]], d.pc.values[groups[k]]), groups)):
            tiles[k] = z
    names = sorted({i.split(".")[1] for z in tiles.values() for i in z["items"]})
    out = {b: np.full((len(names), len(d)), np.nan, "f4") for b in ("day", "night")}
    for k, z in tiles.items():
        idx = groups[k]
        pos = np.searchsorted(z["pixels"], d.pr.values[idx].astype("i8") * 1200 + d.pc.values[idx])
        rows = [names.index(i.split(".")[1]) for i in z["items"]]
        for b in out:
            a = z[b][:, pos].astype("f4")
            out[b][np.ix_(rows, idx)] = np.where(a > 0, a * 0.02 - 273.15, np.nan)
    return out, len(names)


def against_open_land(lst, ref):
    """Each cell minus the open-land mean of the same composite, then the mean over the year."""
    usable = np.isfinite(lst[:, ref]).mean(axis=1) >= MIN_VISIBLE
    if usable.sum() < MIN_COMPOSITES:
        return None, int(usable.sum())
    x = lst[usable]
    diff = x - np.nanmean(x[:, ref], axis=1, keepdims=True)
    seen = np.isfinite(diff).mean(axis=0)
    with np.errstate(all="ignore"):
        mean = np.where(seen >= MIN_VISIBLE, np.nansum(diff, axis=0) / np.maximum(np.isfinite(diff).sum(axis=0), 1), np.nan)
    return mean, int(usable.sum())


def ols(y, *xs):
    ok = np.isfinite(y)
    X = np.column_stack([np.ones(ok.sum())] + [x[ok] for x in xs])
    return np.linalg.lstsq(X, y[ok], rcond=None)[0], int(ok.sum())


def interval(values, seed=SEED):
    """Mean over cities with a 95% bootstrap interval; every city counts once."""
    v = np.asarray(values, "f8")
    v = v[np.isfinite(v)]
    draws = np.random.default_rng(seed).choice(v, (DRAWS, v.size)).mean(axis=1)
    lo, hi = np.percentile(draws, [2.5, 97.5])
    return dict(n=int(v.size), mean=round(float(v.mean()), 3), lo=round(float(lo), 3), hi=round(float(hi), 3),
                median=round(float(np.median(v)), 3), above_zero=int((v > 0).sum()))


BINS = [0, .05, .10, .20, .30, .40, 1.01]                 # built-up share, for the chart
HEIGHTS = [0, 4, 6, 8, 10, 15, 1000]                      # mean building height, m, for the chart

# Checks added after the first result (listed in hypothesis-11-cities.md): the same slopes with other cells or more
# variables. Tall districts sit in the middle of dense surroundings, so part of "height" may be location.
CHECKS = {"main": ("near", ("built", "height", "elev")), "inside_centre": ("inside", ("built", "height", "elev")),
          "with_distance": ("near", ("built", "height", "elev", "middle")), "with_surroundings": ("near", ("built", "height", "elev", "around")),
          "with_both": ("near", ("built", "height", "elev", "around", "middle")), "without_height": ("near", ("built", "elev"))}


def satellite(cities, cells):
    lst, composites = attach_lst(cells)
    rows, dose, tall, by_height = [], [], [], []
    of = cells.groupby("label").groups
    for _, ct in cities.iterrows():
        i = of[ct.label].values
        d = cells.loc[i]
        centre, dry = (d.dist == 0).values, (d.land >= 0.95).values
        z0 = np.median(d.elev[centre])
        ref = (~centre & dry & d.smod.between(11, 13) & (d.built < RURAL_MAX) & ((d.elev - z0).abs() <= MAX_DZ)).values
        row = dict(city=ct.city, city_pl=ct.city_pl, country=ct.country, country_pl=ct.country_pl, continent=ct.continent,
                   lat=round(ct.lat, 2), lon=round(ct.lon, 2), people=round(ct.people), centre_cells=int(centre.sum()), open_cells=int(ref.sum()),
                   built_centre=round(float(d.built[centre & dry].mean()), 3), height_centre=round(float(d.height[centre & dry].mean()), 1))
        if ref.sum() < MIN_REF:
            rows.append(dict(row, dropped="fewer than 30 open-land cells"))
            continue
        suburb = ((d.dist <= SUBURB_KM) & dry & (d.built >= BUILT_MIN)).values
        for b in ("day", "night"):
            m, used = against_open_land(lst[b][:, i], ref)
            row[f"{b}_composites"] = used
            if m is None:
                row["dropped"] = f"fewer than {MIN_COMPOSITES} usable composites ({b})"
                continue
            row[b] = float(np.nanmean(m[centre & dry]))
            coef, n = ols(m[suburb], d.built.values[suburb], d.height.values[suburb], d.elev.values[suburb])
            row[f"{b}_per_10pp"], row[f"{b}_per_5m"], row[f"{b}_cells"] = coef[1] * 0.1, coef[2] * 5, n
            for name, (where, cols) in CHECKS.items():
                mask = suburb & centre if where == "inside" else suburb
                k = ols(m[mask], *[d[c].values[mask] for c in cols])[0]
                row[f"{b}_built_{name}"] = k[1] * 0.1
                if "height" in cols:
                    row[f"{b}_height_{name}"] = k[2] * 5
            # what is left after removing built-up share and elevation, by building height
            left = m - coef[0] - coef[1] * d.built.values - coef[3] * d.elev.values
            hb = np.digitize(d.height.values, HEIGHTS) - 1
            for k in range(len(HEIGHTS) - 1):
                w = left[suburb & (hb == k)]
                w = w[np.isfinite(w)]
                if w.size >= 10:
                    by_height.append(dict(city=ct.city, when=b, band=k, left=w.mean(), cells=w.size))
            # for the charts: mean by built-up band, and tall against low inside the same 5-point band
            near = (d.dist <= SUBURB_KM).values & dry
            band = np.digitize(d.built.values, BINS) - 1
            for k in range(len(BINS) - 1):
                w = m[near & (band == k)]
                w = w[np.isfinite(w)]
                if w.size >= 10:
                    dose.append(dict(city=ct.city, when=b, band=k, diff=w.mean(), cells=w.size))
            five = np.floor(d.built.values / 0.05)
            gaps = []
            for k in np.unique(five[suburb]):
                s = np.nonzero(suburb & (five == k) & np.isfinite(m))[0]
                if s.size >= 15:
                    order = s[np.argsort(d.height.values[s], kind="stable")]
                    third = s.size // 3
                    lo, hi = order[:third], order[-third:]
                    gaps.append((s.size, m[hi].mean() - m[lo].mean(), d.height.values[lo].mean(), d.height.values[hi].mean()))
            if gaps:
                g = np.array(gaps)
                avg = np.average(g[:, 1:], axis=0, weights=g[:, 0])
                tall.append(dict(city=ct.city, when=b, tall_minus_low=avg[0], low_m=avg[1], tall_m=avg[2]))
        rows.append(row)
    return pd.DataFrame(rows), pd.DataFrame(dose), pd.DataFrame(tall), pd.DataFrame(by_height), composites


def balanced(long, value, bands, base=None):
    """Mean per band over the cities that have every band wanted, so the mix of cities cannot make the slope."""
    out = {}
    for when, g in long.groupby("when"):
        w = g.pivot(index="city", columns="band", values=value)[bands].dropna()
        if base is not None:
            w = w.sub(w[base], axis=0)
        out[when] = dict(cities=len(w), mean=[round(float(v), 2) for v in w.mean()])
    return out


# ---------------------------------------------------------------- weather stations
def stations(cells_all, smod, tr):
    st = pd.read_fwf(RAW / "ghcnd-stations.txt", colspecs=[(0, 11), (12, 20), (21, 30), (31, 37), (41, 71)],
                     names=["id", "lat", "lon", "elev", "name"], keep_default_na=False)
    st = st.astype(dict(lat=float, lon=float, elev=float))
    st = st[st.elev > -900].copy()
    x, y = to_moll.transform(st.lon.values, st.lat.values)
    st["r"], st["c"] = ((y - tr.f) / tr.e).astype(int), ((x - tr.c) / tr.a).astype(int)
    st = st[st.r.between(0, smod.shape[0] - 1) & st.c.between(0, smod.shape[1] - 1)].copy()
    st["smod"] = smod[st.r, st.c]
    surf, vol = np.nan_to_num(read("surf")), np.nan_to_num(read("vol"))
    st["built"] = surf[st.r, st.c] / CELL_M2
    st["height"] = np.where(st.built > 0, vol[st.r, st.c] / np.maximum(surf[st.r, st.c], 1), 0)
    st["centre"] = pd.Series(cells_all.label.values, index=cells_all.r.values.astype("i8") * smod.shape[1] + cells_all.c.values
                             ).reindex(st.r.values.astype("i8") * smod.shape[1] + st.c.values).values
    xyz = lambda d: 6371 * np.column_stack([np.cos(np.radians(d.lat)) * np.cos(np.radians(d.lon)),
                                            np.cos(np.radians(d.lat)) * np.sin(np.radians(d.lon)), np.sin(np.radians(d.lat))])
    def one_year(yr):
        t = pd.read_csv(RAW / f"ghcnd_{yr}.csv.gz", header=None, names=["id", "date", "el", "v", "m", "q", "s", "obs"],
                        usecols=["id", "date", "el", "v", "q"], dtype={"id": "category", "el": "category", "q": "str"}, low_memory=False)
        return t[t.el.isin(["TMIN", "TMAX"]) & t.q.isna()][["id", "date", "el", "v"]].astype({"id": str, "el": str})

    with ThreadPoolExecutor(3) as ex:
        t = pd.concat(ex.map(one_year, STATION_YEARS))
    t["v"] = t["v"].astype("f8") / 10
    days = t[t.el == "TMIN"].groupby("id").size()
    st = st[st.id.isin(days.index[days >= MIN_DAYS])].reset_index(drop=True)
    tree = cKDTree(xyz(st))
    city = np.nonzero(st.centre.notna().values)[0]
    pairs = [(i, j) for i, js in zip(city, tree.query_ball_point(xyz(st)[city], RING_KM)) for j in js
             if j != i and abs(st.elev[i] - st.elev[j]) <= MAX_DZ and not (pd.notna(st.centre[j]) and j < i)]
    used = sorted({k for p in pairs for k in p})
    t = t[t.id.isin(set(st.id[used]))]
    wide = {e: g.pivot_table(index="date", columns="id", values="v") for e, g in t.groupby("el")}
    rows = []
    for i, j in pairs:
        a, b = st.loc[i], st.loc[j]
        rec = dict(i=a.id, j=b.id, centre=int(a.centre), built_i=a.built, built_j=b.built, smod_j=int(b.smod), height_i=a.height,
                   elev_i=a.elev, elev_j=b.elev, lat=a.lat, lon=a.lon)
        fix = LAPSE * (a.elev - b.elev) / 1000                # a higher station reads colder: add that back
        for e in ("TMIN", "TMAX"):
            if a.id in wide[e] and b.id in wide[e]:
                diff = (wide[e][a.id] - wide[e][b.id]).dropna()
                rec[f"{e}_days"], rec[e] = len(diff), (diff.mean() + fix if len(diff) >= MIN_DAYS else np.nan)
        rows.append(rec)
    return st, pd.DataFrame(rows)


def air_findings(p):
    out = {}
    main = p[(p.built_i >= CITY_STATION_MIN) & p.smod_j.between(11, 13) & (p.built_j < RURAL_MAX)]
    for e in ("TMIN", "TMAX"):
        m = main.dropna(subset=[e])
        per_centre = m.groupby(["centre", "i"])[e].mean().groupby("centre").mean()
        out[e] = dict(interval(per_centre), city_stations=int(m.i.nunique()), rural_stations=int(m.j.nunique()), pairs=len(m),
                      city_station_built=round(float(m.drop_duplicates("i").built_i.mean()), 3),
                      city_station_height_m=round(float(m.drop_duplicates("i").height_i.mean()), 1),
                      us_centres=int(m[m.i.str.startswith("US")].centre.nunique()))
        us = m.i.str.startswith("US")
        for name, part in (("us", m[us]), ("outside_us", m[~us]), ("city_station_height_10m_plus", m[m.height_i >= 10]), ("city_station_height_below_10m", m[m.height_i < 10])):
            out[e][name] = interval(part.groupby(["centre", "i"])[e].mean().groupby("centre").mean())
        s = p.dropna(subset=[e])
        dx, dy = (s.built_i - s.built_j).values, s[e].values
        w = 1 / s.groupby("centre")[e].transform("size").values
        g = pd.DataFrame(dict(c=s.centre.values, xy=w * dx * dy, xx=w * dx * dx)).groupby("c").sum()
        rng = np.random.default_rng(SEED)
        pick = rng.integers(0, len(g), (DRAWS, len(g)))
        boot = g.xy.values[pick].sum(axis=1) / g.xx.values[pick].sum(axis=1)
        out[e]["slope_per_10pp"] = dict(n=len(g), pairs=len(s), mean=round(float(g.xy.sum() / g.xx.sum()) / 10, 3),
                                        lo=round(float(np.percentile(boot, 2.5)) / 10, 3), hi=round(float(np.percentile(boot, 97.5)) / 10, 3))
    return out, main


def main():
    CACHE.mkdir(parents=True, exist_ok=True)
    cities, cells_all, smod, tr = pick_cities()
    print(len(cities), "cities;", ", ".join(cities.city.head(12)), "...", flush=True)
    with ThreadPoolExecutor(12) as ex:
        cells = pd.concat(ex.map(lambda k: city_cells(cities.loc[k], cells_all, smod, tr), cities.index), ignore_index=True)
    print(f"{len(cells):,} cells, {cells.groupby(['h', 'v']).ngroups} satellite tiles", flush=True)
    sat, dose, tall, by_height, composites = satellite(cities, cells)
    st, pairs = stations(cells_all, smod, tr)
    air, _ = air_findings(pairs)

    ok = sat[sat.dropped.isna()] if "dropped" in sat else sat
    f = dict(criteria="research/hypothesis-11-cities.md", cities_selected=len(cities), cities_used=len(ok), composites=composites,
             dropped=[] if "dropped" not in sat else sat[sat.dropped.notna()][["city", "country", "dropped"]].to_dict("records"),
             surface={b: dict(city_minus_open=interval(ok[b]), per_10pp_built=interval(ok[f"{b}_per_10pp"]),
                              per_5m_height=interval(ok[f"{b}_per_5m"]),
                              checks_per_10pp_built={k: interval(ok[f"{b}_built_{k}"]) for k in CHECKS},
                              checks_per_5m_height={k: interval(ok[f"{b}_height_{k}"]) for k in CHECKS if k != "without_height"})
                      for b in ("day", "night")},
             by_built_share=dict(edges_pct=[0, 5, 10, 20, 30, 40, 100], **balanced(dose, "diff", list(range(6)))),
             by_height=dict(edges_m=HEIGHTS, **balanced(by_height, "left", [1, 2, 3, 4], base=1)),
             tall_against_low={b: dict(interval(g.tall_minus_low), low_m=round(float(g.low_m.mean()), 1), tall_m=round(float(g.tall_m.mean()), 1))
                               for b, g in tall.groupby("when")},
             air=air)
    OUT.mkdir(parents=True, exist_ok=True)
    sat.round(3).to_csv(OUT / "cities_surface.csv", index=False)
    dose.round(3).to_csv(OUT / "cities_by_built_share.csv", index=False)
    tall.round(3).to_csv(OUT / "cities_tall_against_low.csv", index=False)
    files = sorted({str(i) for f in CACHE.glob("*.npz") for i in np.load(f)["items"]})
    (OUT / "cities_satellite_files.txt").write_text("\n".join(files) + "\n", encoding="utf-8", newline="\n")
    pairs.round(3).to_csv(OUT / "cities_station_pairs.csv", index=False)
    (OUT / "findings_cities.json").write_text(json.dumps(f, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(f, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
