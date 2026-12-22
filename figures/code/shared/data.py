"""Load the data of the figures: files of data/derived and data/reference, and the files written by prepare.py."""
from functools import lru_cache

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from pyproj import Transformer

from .style import CFG, OUTPUT, ROOT, STUDY, YEARS

DERIVED = ROOT / "data" / "derived"
TABLES = ROOT / "data" / "reference" / "tables"
PREPARED = OUTPUT / "data"
CRS, GRID = STUDY["crs"], STUDY["grid"]
SHAPE_100M = ((GRID["ymax"] - GRID["ymin"]) // 100, (GRID["xmax"] - GRID["xmin"]) // 100)          # 640 rows, 760 columns
GRID_EXTENT = (GRID["xmin"], GRID["xmax"], GRID["ymin"], GRID["ymax"])                             # as imshow expects it


def prepared(name):
    path = PREPARED / name
    if not path.is_file():
        raise SystemExit(f"{path.relative_to(ROOT)} is missing: run python figures/code/prepare.py first")
    return path


# ---------------------------------------------------------------- numbers and tables
@lru_cache(maxsize=1)
def _reference():
    return pd.read_csv(ROOT / "data" / "reference" / "reference_values.csv").set_index("key")["value"]


def value(key):
    """One value of data/reference/reference_values.csv."""
    return float(_reference()[key])


def interval(key):
    """95 % interval of a value."""
    return value(f"{key}_ci_lo"), value(f"{key}_ci_hi")


def table(name):
    """A table of data/reference/tables."""
    return pd.read_csv(TABLES / f"table_{name}.csv")


# ---------------------------------------------------------------- vector layers
@lru_cache(maxsize=1)
def municipalities():
    return gpd.read_file(DERIVED / "study_area" / "municipalities.gpkg")


@lru_cache(maxsize=1)
def study_area():
    """The Metropolitan City as one geometry (with its exclave)."""
    return municipalities().union_all()


@lru_cache(maxsize=1)
def ring_limits():
    """Union of the urban core, and of the core and the first ring."""
    m = municipalities()
    return {"core": m.loc[m["ring"] == "urban_core"].union_all(), "inner": m.loc[m["ring"] != "outer_ring"].union_all()}


@lru_cache(maxsize=None)
def basemap(layer):
    """province_lines, rivers or motorways_outside."""
    return gpd.read_file(DERIVED / "basemap.gpkg", layer=layer)


@lru_cache(maxsize=1)
def main_roads():
    """Motorways, trunk and primary roads inside the study area, without link roads."""
    return gpd.read_parquet(prepared("main_roads.parquet"))


def main_roads_near(area=None):
    """The same roads, not cut: all of them, or those that touch an area. clip() returns roads in an order that depends on its
    input, and the order changes a few pixels where lines cross; Figures 4.1 and 7.4 therefore cut the roads themselves."""
    roads = gpd.read_parquet(DERIVED / "roads" / "major_roads.parquet", columns=["highway", "geometry"])
    roads = roads[roads["highway"].isin(["motorway", "trunk", "primary"])]
    return roads if area is None else roads[roads.intersects(area)]


@lru_cache(maxsize=1)
def stations():
    """The 16 stations in the order of their sensor number, with coordinates from the registry of ARPA Lombardia."""
    s = table("3_1_station_list")[["sensor_id", "number", "station_type", "station_area", "ring"]]
    registry = pd.read_csv(DERIVED / "observations" / "arpa_stations.csv").set_index("idsensore")
    s = s.sort_values("sensor_id").reset_index(drop=True)
    s["name"] = s["sensor_id"].map(CFG["station_names"])
    s["x"], s["y"] = Transformer.from_crs(4326, CRS, always_xy=True).transform(
        registry.loc[s["sensor_id"], "lng"].to_numpy(), registry.loc[s["sensor_id"], "lat"].to_numpy())
    return gpd.GeoDataFrame(s, geometry=gpd.points_from_xy(s["x"], s["y"]), crs=CRS)


# ---------------------------------------------------------------- rasters; row 0 is the northern edge
def read_grid(path, band=1):
    """One band, given by number or by name, as float; cells outside the study area are NaN."""
    with rasterio.open(path) as src:
        return src.read(band if isinstance(band, int) else src.descriptions.index(band) + 1).astype(float)


def surface(period):
    """Modeled NO2 on the 100 m grid: four_year, year_2022 ... year_2025, winter, spring, summer or autumn."""
    return read_grid(DERIVED / "no2_surfaces_100m.tif", period)


def base_month(month):
    """Modeled NO2 of a calendar month before the annual factor is applied."""
    return read_grid(DERIVED / "figures" / "base_month_no2_100m.tif", int(month))


def month_surface(year, month):
    return base_month(month) * value(f"factor_{year}")


def municipality_10m():
    with rasterio.open(DERIVED / "study_area" / "municipality_10m.tif") as src:
        return src.read(1)


def section_municipality_10m():
    """Number of the municipality to which the census section of each pixel belongs; 0 outside the study area."""
    sections = pd.read_parquet(DERIVED / "population" / "sections.parquet", columns=["sec_idx", "muni_idx"])
    number = np.zeros(sections["sec_idx"].max() + 1, np.int32)
    number[sections["sec_idx"]] = sections["muni_idx"]
    with rasterio.open(DERIVED / "population" / "section_idx_10m.tif") as src:
        return number[src.read(1)]


def predictors(columns=None):
    """Table of the 100 m cells: row, col, study_px (10 m pixels in the study area) and the 25 predictors."""
    return pd.read_parquet(prepared("predictors_100m.parquet"), columns=columns)


def to_grid(values, row, col):
    """Values of cells to a 100 m array; other cells are NaN."""
    a = np.full(SHAPE_100M, np.nan)
    a[np.asarray(row), np.asarray(col)] = values
    return a


# ---------------------------------------------------------------- observations and residents
@lru_cache(maxsize=1)
def monthly_means():
    """Monthly means of the hourly observations: sensor_id, year, month, no2, included (at least 75 % valid hours)."""
    q = STUDY["observations"]
    h = pd.read_parquet(DERIVED / "observations" / "arpa_no2_hourly.parquet", columns=["idsensore", "data", "valore", "stato"])
    h["sensor_id"] = h["idsensore"].astype(int)
    start = pd.to_datetime(h["data"], format="%Y-%m-%dT%H:%M:%S.%f") - pd.Timedelta(hours=1)       # the label is the end of the hour
    h["year"], h["month"], h["no2"] = start.dt.year, start.dt.month, h["valore"].astype(float)
    h = h[h["year"].isin(YEARS) & h["sensor_id"].isin(stations()["sensor_id"]) & (h["stato"] == q["valid_status"])]
    h = h[np.isfinite(h["no2"]) & (h["no2"] >= 0)]                                                 # also drops the code -9999
    m = h.groupby(["sensor_id", "year", "month"])["no2"].agg(["mean", "size"])
    full = pd.MultiIndex.from_product([stations()["sensor_id"], YEARS, range(1, 13)], names=["sensor_id", "year", "month"])
    m = m.reindex(full).reset_index().rename(columns={"mean": "no2", "size": "hours"})
    m["days"] = pd.to_datetime(m[["year", "month"]].assign(day=1)).dt.days_in_month
    m["included"] = m["hours"].fillna(0) / (24 * m["days"]) >= q["min_completeness"]
    return m


def station_means():
    """Four-year mean of each station: its included months, weighted by the days of the month. Series by sensor_id."""
    m = monthly_means().query("included")
    return (m["no2"] * m["days"]).groupby(m["sensor_id"]).sum() / m.groupby("sensor_id")["days"].sum()


def held_out_predictions():
    """Observation and leave-one-station-out prediction (mean of the 20 seeds) of every included station-month."""
    p = pd.read_parquet(DERIVED / "ensembles" / "loso_predictions.parquet")
    p["sensor_id"] = p["sensor_id"].astype(int)
    p = p.groupby(["sensor_id", "year", "month"], as_index=False)["pred"].mean()
    p = p.merge(monthly_means().query("included")[["sensor_id", "year", "month", "no2"]], on=["sensor_id", "year", "month"], validate="one_to_one")
    return p.rename(columns={"no2": "obs"}).merge(stations()[["sensor_id", "number", "station_type"]], on="sensor_id")


def residents_by_ring():
    """Residents of each 100 m cell by the ring of their census section: index (row, col), one column per ring."""
    r = pd.read_parquet(prepared("cell_residents.parquet"))
    r = r[r["residents_linked"] > 0]
    r["ring"] = r["muni_idx"].map(municipalities().set_index("muni_idx")["ring"])
    return r.groupby(["row", "col", "ring"])["residents_linked"].sum().unstack(fill_value=0.0)


def residents_10m(window=None):
    """Residents of each 10 m pixel; window = (west, south, east, north)."""
    with rasterio.open(prepared("residents_10m.tif")) as src:
        return src.read(1, window=rasterio.windows.from_bounds(*window, transform=src.transform) if window else None)
