"""Make the three files in data/derived/figures/, which only the thesis figures need.

  base_month_no2_100m.tif   random-forest surface of each calendar month before the annual factor is applied; times the
                            factor of a year it gives the monthly surface of that year (figures 4.1 and 5.3)
  locator_maps.gpkg         regions of Italy and provinces of Lombardy, less simplified than in basemap.gpkg (figure 3.1)
  sections_example.gpkg     census sections of a small window east of Milan (figure 4.1)

The files are in the repository; this script documents how they were made. It needs the original ISTAT files in data/raw/,
the 2023 counts in data/derived/population/sections.parquet and the files that notebooks 01 to 03 write to data/work/.
Run it from the main folder with python scripts/figure_layers.py.
"""
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
import shapely
import yaml
from rasterio.transform import from_origin
from sklearn.ensemble import RandomForestRegressor

ROOT = Path(__file__).resolve().parents[1]
RAW, WORK, OUT = ROOT / "data" / "raw", ROOT / "data" / "work", ROOT / "data" / "derived" / "figures"
CFG = yaml.safe_load((ROOT / "config.yml").read_text(encoding="utf-8"))
CRS, GRID = CFG["crs"], CFG["grid"]
WINDOW = (525000, 5036250, 528000, 5040750)          # west, south, east, north; the window of box 06 in figure 4.1
ISTAT = "Source: ISTAT, {}. CC BY 4.0, https://creativecommons.org/licenses/by/4.0/"


def base_months():
    """The forest of notebook 04, predicted for the 12 calendar months."""
    static = CFG["predictors"]["static"]
    features = static + ["month_sin", "month_cos"]

    def with_month(x, month):
        return x[static].assign(month_sin=np.sin(2 * np.pi * month / 12), month_cos=np.cos(2 * np.pi * month / 12))[features]

    monthly = pd.read_parquet(WORK / "monthly.parquet")
    factors = pd.read_parquet(WORK / "factors.parquet")["factor"]
    data = monthly[monthly["included"]].merge(pd.read_parquet(WORK / "predictors_stations.parquet"), on="sensor_id", validate="many_to_one")
    data = data.sort_values(["sensor_id", "year", "month"], kind="mergesort").reset_index(drop=True)
    forest = RandomForestRegressor(**CFG["model"]["random_forest"], random_state=CFG["random_state"], n_jobs=CFG["threads"])
    forest.fit(with_month(data, data["month"]), data["no2"] / data["year"].map(factors))

    cells = pd.read_parquet(WORK / "cells.parquet")
    ny, nx = (GRID["ymax"] - GRID["ymin"]) // GRID["cell_m"], (GRID["xmax"] - GRID["xmin"]) // GRID["cell_m"]
    bands = np.full((12, ny, nx), np.nan, np.float32)
    for m in range(1, 13):
        bands[m - 1, cells["row"], cells["col"]] = forest.predict(with_month(cells, m))
    path = OUT / "base_month_no2_100m.tif"
    with rasterio.open(path, "w", driver="GTiff", height=ny, width=nx, count=12, dtype="float32", crs=CRS, nodata=np.nan,
                       transform=from_origin(GRID["xmin"], GRID["ymax"], GRID["cell_m"], GRID["cell_m"]), compress="deflate",
                       zlevel=9, predictor=3, tiled=True, blockxsize=512, blockysize=512, interleave="band") as dst:
        dst.write(bands)
        for m in range(1, 13):
            dst.set_band_description(m, f"month_{m:02d}")
    return path


def locator_maps():
    municipalities = gpd.read_file(RAW / "istat_boundaries" / "Com01012026_WGS84.shp").set_crs(CRS, allow_override=True)
    path = OUT / "locator_maps.gpkg"
    path.unlink(missing_ok=True)
    note = ISTAT.format("boundaries 2026, dissolved and simplified")
    regions = municipalities.dissolve(by="COD_REG", as_index=False)[["COD_REG", "geometry"]]
    regions["geometry"] = regions.simplify(300)
    regions.to_file(path, layer="regions", driver="GPKG", DESCRIPTION=note)
    provinces = municipalities.dissolve(by="COD_UTS", as_index=False)[["COD_UTS", "COD_REG", "geometry"]]
    lombardy = provinces.loc[provinces["COD_REG"] == 3, ["COD_UTS", "geometry"]].copy()
    lombardy["geometry"] = lombardy.simplify(100)
    lombardy.to_file(path, layer="lombardy_provinces", driver="GPKG", DESCRIPTION=note)
    return path


def sections_example():
    """Sections with their residents at the end of 2023; whole polygons, also where they cross the edge of the window."""
    shapes = gpd.read_file(RAW / "istat_sections_2021" / "R03_21_WGS84.shp", bbox=WINDOW).set_crs(CRS, allow_override=True)
    shapes = shapes[shapes.intersects(shapely.box(*WINDOW))]
    table = pd.read_parquet(ROOT / "data" / "derived" / "population" / "sections.parquet")
    table = table[table["muni_idx"] > 0]
    s = shapes[["SEZ21_ID", "geometry"]].merge(table[["sec_idx", "sez21_id", "residents"]], left_on="SEZ21_ID", right_on="sez21_id")
    s = s.sort_values("sec_idx")[["sec_idx", "sez21_id", "residents", "geometry"]]
    path = OUT / "sections_example.gpkg"
    path.unlink(missing_ok=True)
    s.to_file(path, layer="sections", driver="GPKG", DESCRIPTION=ISTAT.format("census sections 2021, residents 2023, window of 3 x 4.5 km"))
    return path


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for make in (base_months, locator_maps, sections_example):
        path = make()
        print(f"{path.relative_to(ROOT)}: {path.stat().st_size / 1e6:.2f} MB")
