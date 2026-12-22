"""Compute the intermediate data that several figures share, from data/derived, and write them to figures/output/data/.

  main_roads.parquet         motorways, trunk and primary roads, cut to the study area
  residents_10m.tif          residents of the study area on 10 m pixels
  cell_residents.parquet     residents by 100 m cell and municipality
  predictors_100m.parquet    the 25 predictors on the 100 m cells

draw.py calls this script when a file is missing. The residents and the predictors are computed as in notebook 02, which
explains the steps.
"""
import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
import shapely
from pyproj import Transformer
from rasterio.transform import from_origin

from shared.data import CRS, DERIVED, GRID, PREPARED, SHAPE_100M, main_roads_near, municipality_10m, read_grid, study_area
from shared.style import STUDY

NY10, NX10 = SHAPE_100M[0] * 10, SHAPE_100M[1] * 10
FILES = ["main_roads.parquet", "residents_10m.tif", "cell_residents.parquet", "predictors_100m.parquet"]


def read_int(path, band=1):
    with rasterio.open(path) as src:
        return src.read(band)


def main_roads():
    roads = main_roads_near()
    parts = [roads[roads["highway"].isin(kinds)].clip(study_area()) for kinds in (["motorway"], ["trunk", "primary"])]
    roads = pd.concat(parts, ignore_index=True)
    roads = roads[roads.geom_type.isin(["LineString", "MultiLineString"])]
    roads.to_parquet(PREPARED / "main_roads.parquet")


def residents(study_px):
    """Spread the residents of each census section evenly over its 10 m pixels and sum them by cell."""
    sections = pd.read_parquet(DERIVED / "population" / "sections.parquet")
    section10 = read_int(DERIVED / "population" / "section_idx_10m.tif")                # 0 = no section
    per_pixel = np.zeros(len(sections) + 1)
    s = sections[(sections["n_pixels"] > 0) & ~sections["crosses_edge"]]
    per_pixel[s["sec_idx"]] = s["residents"] / s["n_pixels"]
    s = sections[sections["crosses_edge"]]                                              # only partly on the grid
    per_pixel[s["sec_idx"]] = s["residents"] * 100 / s["area_m2"]
    tiny = sections[(sections["n_pixels"] == 0) & ~sections["crosses_edge"]]            # no pixel center: all at one pixel
    around = per_pixel[section10]                                                       # with the sections outside the study area
    np.add.at(around, (tiny["point_row"].to_numpy(), tiny["point_col"].to_numpy()), tiny["residents"].to_numpy(float))

    muni_of = np.concatenate([[0], sections["muni_idx"]])                               # 0 = outside the study area
    r, c = np.nonzero((muni_of[section10] > 0) & (per_pixel[section10] > 0))
    link = pd.DataFrame({"row10": r, "col10": c, "sec_idx": section10[r, c]})
    link["residents"] = per_pixel[link["sec_idx"]]
    t = tiny[(tiny["muni_idx"] > 0) & (tiny["residents"] > 0)]
    link = pd.concat([link, pd.DataFrame({"row10": t["point_row"], "col10": t["point_col"], "sec_idx": t["sec_idx"],
                                          "residents": t["residents"].astype(float)})], ignore_index=True)
    inside = np.zeros((NY10, NX10))
    np.add.at(inside, (link["row10"], link["col10"]), link["residents"])
    with rasterio.open(PREPARED / "residents_10m.tif", "w", driver="GTiff", height=NY10, width=NX10, count=1, dtype="float64", crs=CRS,
                       transform=from_origin(GRID["xmin"], GRID["ymax"], 10, 10), compress="deflate", tiled=True) as dst:
        dst.write(inside, 1)

    # A few pixels lie in a cell without study-area pixels, which has no modeled value. Their residents are assigned
    # to the other pixels of the same section (column residents_linked).
    link["row"], link["col"], link["muni_idx"] = link["row10"] // 10, link["col10"] // 10, muni_of[link["sec_idx"]]
    has_cell = study_px[link["row"], link["col"]] > 0
    total = link.groupby("sec_idx")["residents"].sum()
    linked = link["residents"].where(has_cell, 0)
    link["residents_linked"] = linked * link["sec_idx"].map(total / linked.groupby(link["sec_idx"]).sum())
    link.groupby(["row", "col", "muni_idx"], as_index=False)[["residents", "residents_linked"]].sum().to_parquet(PREPARED / "cell_residents.parquet")
    return around, section10 > 0


def predictors(study_px, residents10, in_section):
    P = STUDY["predictors"]
    row, col = np.nonzero(study_px)
    x, y = GRID["xmin"] + (col + 0.5) * 100, GRID["ymax"] - (row + 0.5) * 100
    out = pd.DataFrame({"row": row, "col": col, "study_px": study_px[row, col]})
    shapely.prepare(study_area())
    out["center_inside"] = shapely.contains_xy(study_area(), x, y)

    # sums over the square of 500 m around the center of a cell, from cumulative sums
    r0, c0 = row * 10 + 5 - 25, col * 10 + 5 - 25

    def square_sum(a):
        S = np.zeros((NY10 + 1, NX10 + 1), a.dtype)
        np.cumsum(a, axis=0, out=S[1:, 1:])
        np.cumsum(S[1:, 1:], axis=1, out=S[1:, 1:])
        return S[r0 + 50, c0 + 50] - S[r0, c0 + 50] - S[r0 + 50, c0] + S[r0, c0]

    landuse = read_int(DERIVED / "landuse" / "landuse_class_10m.tif")
    covered = square_sum((landuse > 0).astype(np.int32))
    for code, name in enumerate(P["dusaf_classes"], start=1):
        out[f"pct_{name}"] = square_sum((landuse == code).astype(np.int32)) / covered
    ndvi = np.repeat(np.repeat(read_grid(DERIVED / "landuse" / "ndvi_mean_100m.tif"), 10, axis=0), 10, axis=1)
    known = np.isfinite(ndvi)
    out["ndvi"] = square_sum(np.where(known, ndvi, 0.0)) / square_sum(known.astype(np.int32))
    del ndvi, known, landuse
    density = square_sum(residents10) / (square_sum(in_section.astype(np.int32)) * 1e-4)
    out["pop_density"] = np.where(density > 1e-6, density, 0.0)                         # rounding of the sums leaves 1e-9 instead of 0

    # road length in the square, in integer micrometers so that the cumulative sums are exact
    for name in ["motorway", "primary", "residential", "total"]:
        with rasterio.open(DERIVED / "roads" / "road_length_10m.tif") as src:
            meters = src.read(src.descriptions.index(name) + 1)
        micrometers = np.rint(meters.astype(float) * 1e6).astype(np.int64)
        out[f"road_length_{name}"] = square_sum(micrometers) * 1e-6
    # road density in circles, row by row; the last raster read above contains all roads
    row_sum = np.zeros((NY10, NX10 + 1), np.int64)
    np.cumsum(micrometers, axis=1, out=row_sum[:, 1:])
    del micrometers, meters
    for R in P["road_density_radii_m"]:
        total = np.zeros(len(out), np.int64)
        first = np.floor((GRID["ymax"] - y - R) / 10 - 0.5).astype(int)
        for k in range(2 * R // 10 + 3):
            r = first + k
            dy = GRID["ymax"] - (r + 0.5) * 10 - y
            width = np.sqrt(np.clip(R ** 2 - dy ** 2, 0, None))
            left = np.ceil((x - width - GRID["xmin"]) / 10 - 0.5).astype(int)
            right = np.floor((x + width - GRID["xmin"]) / 10 - 0.5).astype(int) + 1
            ok = (np.abs(dy) <= R) & (r >= 0) & (r < NY10) & (right > left)
            total[ok] += row_sum[r[ok], np.clip(right[ok], 0, NX10)] - row_sum[r[ok], np.clip(left[ok], 0, NX10)]
        out[f"road_density_{R}m"] = total * 1e-6 / 1000 / (np.pi * R ** 2 / 1e6)
    del row_sum
    out["road_count"] = read_int(DERIVED / "roads" / "road_count_100m.tif")[row, col]

    major = gpd.read_parquet(DERIVED / "roads" / "major_roads.parquet", columns=["category", "geometry"])
    points = shapely.points(x, y)
    for name in ["motorway", "trunk", "primary"]:
        tree = shapely.STRtree(major.geometry.values[major["category"] == name])
        out[f"dist_to_{name}"] = tree.query_nearest(points, return_distance=True, all_matches=False)[1]
    center = STUDY["study_area"]["city_center"]
    cx, cy = Transformer.from_crs(4326, CRS, always_xy=True).transform(center["lon"], center["lat"])
    out["dist_to_center"] = np.hypot(x - cx, y - cy)
    assert out.notna().all().all()
    out.to_parquet(PREPARED / "predictors_100m.parquet")


def main():
    PREPARED.mkdir(parents=True, exist_ok=True)
    main_roads()
    study_px = (municipality_10m() > 0).reshape(SHAPE_100M[0], 10, SHAPE_100M[1], 10).sum(axis=(1, 3))
    residents10, in_section = residents(study_px)
    predictors(study_px, residents10, in_section)
    print("prepared: " + ", ".join(FILES))


if __name__ == "__main__":
    main()
