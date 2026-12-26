#!/usr/bin/env python3
"""Download every raw input file and record where it came from.

Each source is tagged with how the numbers were produced, because that decides
how much weight a result built on it can carry:

  measured   direct instrument readings (flask/in-situ gas analysers, tide gauges)
  satellite  remote-sensing retrievals (an algorithm turns radiances into a quantity)
  reported   official statistics supplied by countries or agencies
  modelled   output of a model or reanalysis (estimates, not observations)

Nothing is edited after download. data/raw/manifest.json keeps the URL, the
retrieval time, the size and the SHA-256 of every file.

Usage:  python scripts/fetch_raw.py [--force] [id-prefix ...]
"""
import datetime
import hashlib
import json
import sys
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
MANIFEST = RAW / "manifest.json"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0 Safari/537.36")

NOAA = "https://gml.noaa.gov/webdata/ccgg/trends/co2/"
NOAA_INSITU = "https://gml.noaa.gov/aftp/data/trace_gases/co2/in-situ/surface/txt/"
SCRIPPS_O2 = "https://keelinglabsites.ucsd.edu/websitedatao2/"
NSIDC = "https://noaadata.apps.nsidc.org/NOAA/G02135/"
GHSL = "https://jrc-ghsl.s3.amazonaws.com/"
GHCN = "https://noaa-ghcn-pds.s3.amazonaws.com/"

# (id, folder, filename, url, kind, publisher, licence)
SOURCES = [
    # --- atmosphere: CO2 ---------------------------------------------------
    ("co2_mlo_monthly", "co2", "co2_mm_mlo.csv", NOAA + "co2_mm_mlo.csv",
     "measured", "NOAA GML, Mauna Loa", "US public domain"),
    ("co2_mlo_annual", "co2", "co2_annmean_mlo.csv", NOAA + "co2_annmean_mlo.csv",
     "measured", "NOAA GML, Mauna Loa", "US public domain"),
    ("co2_mlo_growth", "co2", "co2_gr_mlo.csv", NOAA + "co2_gr_mlo.csv",
     "measured", "NOAA GML, Mauna Loa", "US public domain"),
    ("co2_global_annual", "co2", "co2_annmean_gl.csv", NOAA + "co2_annmean_gl.csv",
     "measured", "NOAA GML, global marine surface network", "US public domain"),
    ("co2_global_growth", "co2", "co2_gr_gl.csv", NOAA + "co2_gr_gl.csv",
     "measured", "NOAA GML, global marine surface network", "US public domain"),
    ("co2_ice_core_law_dome", "co2", "law2006.txt",
     "https://www.ncei.noaa.gov/pub/data/paleo/icecore/antarctica/law/law2006.txt",
     "measured", "Law Dome ice cores, Etheridge et al. 2010 (NOAA WDC Paleoclimatology)",
     "US public domain; cite the original reference"),
    ("co2_brw_monthly", "co2", "co2_brw_surface-insitu_1_ccgg_MonthlyData.txt",
     NOAA_INSITU + "co2_brw_surface-insitu_1_ccgg_MonthlyData.txt",
     "measured", "NOAA GML, Utqiagvik (Barrow) 71N", "US public domain"),
    ("co2_spo_monthly", "co2", "co2_spo_surface-insitu_1_ccgg_MonthlyData.txt",
     NOAA_INSITU + "co2_spo_surface-insitu_1_ccgg_MonthlyData.txt",
     "measured", "NOAA GML, South Pole 90S", "US public domain"),
    # --- atmosphere: O2/N2 (independent check on where the carbon goes) -----
    *[(f"o2_{s}_monthly", "o2", f"monthly_o2_{s}.csv", SCRIPPS_O2 + f"monthly_o2_{s}.csv",
       "measured", f"Scripps O2 Program, station {s.upper()}", "CC BY 4.0")
      for s in ("alt", "ljo", "mlo", "cgo", "spo")],
    # --- forests ------------------------------------------------------------
    ("fra_2025_bulk", "forests", "bulk-download_fra_2025.zip",
     "https://fra-data.fao.org/api/file/bulk-download?assessmentName=fra&cycleName=2025&countryIso=WO",
     "reported", "FAO Global Forest Resources Assessment 2025", "see FAO terms"),
    # the un-versioned .../download/global.xlsx is a stale 2021 file that stops at 2020
    ("gfw_country_stats", "forests", "gfw_global_2025.xlsx",
     "https://gfw2-data.s3.amazonaws.com/country-pages/country_stats/download/2025/global.xlsx",
     "satellite", "Global Forest Watch / UMD GLAD (Landsat), 2025 release", "not stated in the file"),
    # the maps behind this series are 30 m rasters; the yearly world totals are published only inside this chart,
    # which sits in https://www.wri.org/insights/global-trends-forest-fires
    ("umd_fire_yearly", "forests", "umd_fire_loss_yearly_chart.html", "https://flo.uri.sh/visualisation/28787896/embed",
     "satellite", "UMD GLAD, tree-cover loss due to fire (Tyukavina et al. 2022, updated to 2025), chart data published by WRI",
     "not stated in the file"),
    ("faostat_landuse", "forests", "Inputs_LandUse_E_All_Data_(Normalized).zip",
     "https://bulks-faostat.fao.org/production/Inputs_LandUse_E_All_Data_(Normalized).zip",
     "reported", "FAOSTAT Land Use", "see FAO terms"),
    ("faostat_forestry", "wood", "Forestry_E_All_Data_(Normalized).zip",
     "https://bulks-faostat.fao.org/production/Forestry_E_All_Data_(Normalized).zip",
     "reported", "FAOSTAT Forestry Production and Trade", "see FAO terms"),
    # --- emissions ----------------------------------------------------------
    ("owid_co2", "emissions", "owid-co2-data.csv",
     "https://raw.githubusercontent.com/owid/co2-data/master/owid-co2-data.csv",
     "reported", "Our World in Data repackaging of the Global Carbon Budget", "CC BY 4.0"),
    ("owid_co2_codebook", "emissions", "owid-co2-codebook.csv",
     "https://raw.githubusercontent.com/owid/co2-data/master/owid-co2-codebook.csv",
     "reported", "Our World in Data", "CC BY 4.0"),
    # --- temperature --------------------------------------------------------
    ("temp_country_era5", "temperature", "annual-temperature-anomalies.csv",
     "https://ourworldindata.org/grapher/annual-temperature-anomalies.csv?v=1&csvType=full&useColumnShortNames=true",
     "modelled", "Copernicus ERA5 reanalysis via Our World in Data", "CC BY 4.0"),
    ("temp_global_hadcrut5", "temperature", "HadCRUT.5.1.0.0.analysis.summary_series.global.annual.csv",
     "https://www.metoffice.gov.uk/hadobs/hadcrut5/data/HadCRUT.5.1.0.0/analysis/diagnostics/"
     "HadCRUT.5.1.0.0.analysis.summary_series.global.annual.csv",
     "measured", "Met Office Hadley Centre / UEA CRU (stations + ship and buoy SST)", "Open Government Licence v3"),
    *[(f"temp_{h}_hadcrut5", "temperature", f"HadCRUT.5.1.0.0.analysis.summary_series.{h}.annual.csv",
       "https://www.metoffice.gov.uk/hadobs/hadcrut5/data/HadCRUT.5.1.0.0/analysis/diagnostics/"
       f"HadCRUT.5.1.0.0.analysis.summary_series.{h}.annual.csv",
       "measured", "Met Office Hadley Centre / UEA CRU (stations + ship and buoy SST)", "Open Government Licence v3")
      for h in ("northern_hemisphere", "southern_hemisphere")],
    ("temp_global_gistemp", "temperature", "gistemp_v4_global.csv",
     "https://data.giss.nasa.gov/gistemp/tabledata_v4/GLB.Ts+dSST.csv",
     "measured", "NASA GISS, GISTEMP v4", "US public domain; citation requested"),
    ("temp_global_noaa", "temperature", "noaa_globaltemp_annual.csv",
     "https://www.ncei.noaa.gov/access/monitoring/climate-at-a-glance/global/time-series/globe/land_ocean/tavg/12/12/1850-2025.csv",
     "measured", "NOAA NCEI, NOAAGlobalTemp", "US public domain"),
    ("temp_global_berkeley", "temperature", "berkeley_land_and_ocean_summary.txt",
     "https://berkeley-earth-temperature.s3.us-west-1.amazonaws.com/Global/Land_and_Ocean_summary.txt",
     "measured", "Berkeley Earth, land and ocean summary", "CC BY-NC 4.0 (stated on berkeleyearth.org/data)"),
    ("temp_satellite_uah", "temperature", "uah_v6.1_tlt.txt",
     "https://www.nsstc.uah.edu/data/msu/v6.1/tlt/uahncdc_lt_6.1.txt",
     "satellite", "University of Alabama in Huntsville, lower troposphere v6.1", "no licence stated; citation expected"),
    ("temp_country_monthly_era5", "temperature", "average-monthly-surface-temperature.csv",
     "https://ourworldindata.org/grapher/average-monthly-surface-temperature.csv?v=1&csvType=full&useColumnShortNames=true",
     "modelled", "Copernicus ERA5 reanalysis via Our World in Data", "CC BY 4.0"),
    *[(f"temp_cet_{k}", "temperature", f"hadcet_{k}temp_monthly.txt",
       f"https://www.metoffice.gov.uk/hadobs/hadcet/data/{k}temp_monthly_totals.txt",
       "measured", "Met Office Hadley Centre, Central England Temperature", "Open Government Licence v3")
      for k in ("mean", "max", "min")],
    ("sunspots_annual", "temperature", "silso_sunspots_annual_v2.csv", "https://www.sidc.be/SILSO/INFO/snytotcsv.php",
     "measured", "SILSO, Royal Observatory of Belgium, sunspot number v2.0", "CC BY-NC 4.0"),
    ("enso_oni", "temperature", "oni.ascii.txt", "https://www.cpc.ncep.noaa.gov/data/indices/oni.ascii.txt",
     "measured", "NOAA Climate Prediction Center, Oceanic Nino Index", "US public domain"),
    ("country_points", "reference", "ne_110m_admin_0_countries.geojson",
     "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_110m_admin_0_countries.geojson",
     "reported", "Natural Earth (country label points, used only for latitude)", "public domain"),
    # --- ice sheets ---------------------------------------------------------
    ("icesheet_antarctica", "icesheets", "GRAVIS-3_COSTG_0200_AIS_BAVE_AWI_0001.asc",
     "https://isdc-data.gfz.de/grace/GravIS/COST-G/Level-3/ICE/AIS/GRAVIS-3_COSTG_0200_AIS_BAVE_AWI_0001.asc",
     "satellite", "GFZ GravIS, GRACE/GRACE-FO gravimetry (COST-G)", "see readme"),
    ("icesheet_greenland", "icesheets", "GRAVIS-3_COSTG_0200_GIS_BAVE_AWI_0001.asc",
     "https://isdc-data.gfz.de/grace/GravIS/COST-G/Level-3/ICE/GIS/GRAVIS-3_COSTG_0200_GIS_BAVE_AWI_0001.asc",
     "satellite", "GFZ GravIS, GRACE/GRACE-FO gravimetry (COST-G)", "see readme"),
    ("icesheet_readme", "icesheets", "COST-G_GRAVIS_02_L3_ICE_readme_v0001.txt",
     "https://isdc-data.gfz.de/grace/GravIS/COST-G/Level-3/ICE/COST-G_GRAVIS_02_L3_ICE_readme_v0001.txt",
     "satellite", "GFZ GravIS", "see readme"),
    # --- sea ice ------------------------------------------------------------
    *[(f"seaice_{h.lower()}_{m:02d}", "seaice", f"{h}_{m:02d}_extent_v4.0.csv",
       NSIDC + f"{'north' if h == 'N' else 'south'}/monthly/data/{h}_{m:02d}_extent_v4.0.csv",
       "satellite", "NSIDC Sea Ice Index v4 (passive microwave)", "public, cite NSIDC")
      for h in ("N", "S") for m in range(1, 13)],
    ("seaice_n_daily", "seaice", "N_seaice_extent_daily_v4.0.csv",
     NSIDC + "north/daily/data/N_seaice_extent_daily_v4.0.csv",
     "satellite", "NSIDC Sea Ice Index v4", "public, cite NSIDC"),
    ("seaice_s_daily", "seaice", "S_seaice_extent_daily_v4.0.csv",
     NSIDC + "south/daily/data/S_seaice_extent_daily_v4.0.csv",
     "satellite", "NSIDC Sea Ice Index v4", "public, cite NSIDC"),
    # --- sea level ----------------------------------------------------------
    ("psmsl_rlr_annual", "sealevel", "rlr_annual.zip",
     "https://psmsl.org/data/obtaining/rlr.annual.data/rlr_annual.zip",
     "measured", "PSMSL tide gauges (Revised Local Reference)", "see PSMSL terms"),
    ("altimetry_gmsl", "sealevel", "slr_sla_gbl_free_all_66.csv",
     "https://www.star.nesdis.noaa.gov/socd/lsa/SeaLevelRise/slr/slr_sla_gbl_free_all_66.csv",
     "satellite", "NOAA Laboratory for Satellite Altimetry", "US public domain"),
    # --- net zero: which country has what kind of target ---------------------
    # mirror of Net Zero Tracker; the status mixes net-zero targets with other reduction targets
    ("net_zero_targets", "netzero", "net-zero-targets.csv",
     "https://ourworldindata.org/grapher/net-zero-targets.csv?v=1&csvType=full&useColumnShortNames=true",
     "reported", "Net Zero Tracker via Our World in Data (2026 snapshot)", "CC BY-NC 4.0 (Net Zero Tracker)"),
    # --- local surface temperature next to forest vs open land ---------------
    # neighbouring 0.05-degree pixels compared within the same background climate
    ("lst_day_forest_vs_open", "landsurface", "LSTday_IGBPgen.nc",
     "https://ndownloader.figshare.com/files/9969484",
     "satellite", "Duveiller, Hooker & Cescatti 2018 (JRC), from MODIS MYD11C3 2008-2012", "CC0"),
    ("lst_night_forest_vs_open", "landsurface", "LSTnight_IGBPgen.nc",
     "https://ndownloader.figshare.com/files/9969448",
     "satellite", "Duveiller, Hooker & Cescatti 2018 (JRC), from MODIS MYD11C3 2008-2012", "CC0"),
    # --- cities against the open land around them (10_city_heat.py; it also reads the satellite tiles itself) ---
    *[(f"cities_{k}", "cities", name, GHSL + path + name, "modelled", "European Commission JRC, GHSL R2023A", "CC BY 4.0")
      for k, path, name in (
          ("built_surface", "ghs-built-s/r2023a/54009/1000m/2020/", "GHS_BUILT_S_E2020_GLOBE_R2023A_54009_1000_V1_0.tif"),
          ("built_volume", "ghs-built-v/r2023a/54009/1000m/2020/", "GHS_BUILT_V_E2020_GLOBE_R2023A_54009_1000_V1_0.tif"),
          ("settlement_class", "ghs-smod/r2023a/54009/1000m/2020/", "GHS_SMOD_E2020_GLOBE_R2023A_54009_1000_V2_0.tif"),
          ("population", "ghs-pop/r2023a/54009/1000m/2020/", "GHS_POP_E2020_GLOBE_R2023A_54009_1000_V1_0.tif"),
          ("land_share", "ghs-land/r2022a/54009/1000m/2018/", "GHS_LAND_E2018_GLOBE_R2022A_54009_1000_V1_0.tif"))],
    ("cities_stations", "cities", "ghcnd-stations.txt", GHCN + "ghcnd-stations.txt",
     "measured", "NOAA GHCN-Daily, station list", "US public domain"),
    *[(f"cities_daily_{y}", "cities", f"ghcnd_{y}.csv.gz", GHCN + f"csv.gz/by_year/{y}.csv.gz",
       "measured", "NOAA GHCN-Daily, daily readings", "US public domain") for y in (2018, 2019, 2020)],
    *[(f"cities_ne_{k}", "cities", f"ne_10m_{k}.zip", f"https://naciscdn.org/naturalearth/10m/cultural/ne_10m_{k}.zip",
       "reported", "Natural Earth", "public domain") for k in ("admin_0_countries", "populated_places")],
]


def fetch(url, dest):
    h = hashlib.sha256()
    n = 0
    # Figshare challenges clients that claim to be a browser and serves plain ones
    headers = {} if "figshare.com" in url else {"User-Agent": UA}
    with requests.get(url, headers=headers, stream=True, timeout=120) as r:
        r.raise_for_status()
        if r.status_code != 200:  # e.g. 202 with an empty body from a bot check
            raise RuntimeError(f"HTTP {r.status_code}, not a file")
        tmp = dest.with_suffix(dest.suffix + ".part")
        with open(tmp, "wb") as f:
            for chunk in r.iter_content(1 << 16):
                f.write(chunk)
                h.update(chunk)
                n += len(chunk)
        if n == 0:
            tmp.unlink()
            raise RuntimeError("empty response")
        tmp.replace(dest)
        return n, h.hexdigest(), r.headers.get("Last-Modified")


def main():
    args = sys.argv[1:]
    force = "--force" in args
    wanted = [a for a in args if not a.startswith("--")]
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8")) if MANIFEST.exists() else {}
    failed = []
    for sid, folder, name, url, kind, publisher, licence in SOURCES:
        if wanted and not any(sid.startswith(w) for w in wanted):
            continue
        dest = RAW / folder / name
        if dest.exists() and sid in manifest and not force:
            print(f"have   {sid}")
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        try:
            size, sha, modified = fetch(url, dest)
        except Exception as e:  # report and carry on; the run still exits non-zero
            print(f"FAILED {sid}: {e}")
            failed.append(sid)
            continue
        manifest[sid] = dict(
            file=f"{folder}/{name}", url=url, kind=kind, publisher=publisher, licence=licence,
            retrieved_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
            source_last_modified=modified, bytes=size, sha256=sha)
        print(f"got    {sid}  {size:,} bytes")
        MANIFEST.write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    if failed:
        sys.exit(f"{len(failed)} download(s) failed: {', '.join(failed)}")


if __name__ == "__main__":
    main()
