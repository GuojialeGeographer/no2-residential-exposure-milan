"""Figure 3.1: study area, land use, roads, rivers and the 16 stations, with two locator maps.

This figure is laid out by QGIS (3.44). The script writes the layers and texts to figures/output/data/fig3_1/ and then runs
fig3_1_qgis_layout.py with the program qgis_process, whose path is given on the command line or in the environment variable
QGIS_PROCESS:

    python figures/code/fig3_1_study_area.py --qgis /Applications/QGIS.app/Contents/MacOS/qgis_process

Without QGIS the figure is not drawn. The QGIS project and the layout template are written to figures/output/qgis/, so that the map can
be opened and changed in QGIS.

Data: municipalities, provinces and regions from ISTAT; land use DUSAF 7.0, Regione Lombardia; roads and rivers from OpenStreetMap;
stations from ARPA Lombardia.
"""
import argparse
import json
import os
import shutil
import subprocess
from pathlib import Path

import geopandas as gpd
import numpy as np
import rasterio
from rasterio.transform import from_origin
from shapely.geometry import LineString, Point, Polygon

from shared import data
from shared.maps import default_extent, height_of
from shared.style import CFG, FONT, FS, OUTPUT, ROOT, TITLE_FS, WIDTH, use_style

C, M = CFG["fig3_1"], CFG["map"]
NAME = "fig3_1_study_area"
FOLDER = data.PREPARED / "fig3_1"
LAYERS = FOLDER / "layers.gpkg"
EXTENT = default_extent()
MAP = {**C["map_mm"], "h": height_of(EXTENT, C["map_mm"]["w"])}
SCALE = (EXTENT[2] - EXTENT[0]) / (MAP["w"] / 1000)


def write(layer, geometry, **columns):
    gpd.GeoDataFrame(columns, geometry=list(geometry), crs=data.CRS).to_file(LAYERS, layer=layer, driver="GPKG")


def boundary_layers():
    area, m, limits = data.study_area(), data.municipalities(), data.ring_limits()
    write("study_area", [area])
    write("study_area_line", [area.boundary])
    write("municipality_line", m.boundary)
    write("core_line", [limits["core"].boundary])
    write("first_ring_line", [Polygon(limits["inner"].exterior).boundary])
    write("province_line", data.basemap("province_lines").geometry)
    locator = data.DERIVED / "figures" / "locator_maps.gpkg"
    regions = gpd.read_file(locator, layer="regions")
    write("regions", regions.geometry, is_lombardy=(regions["COD_REG"] == 3).astype(int))
    write("lombardy_provinces", gpd.read_file(locator, layer="lombardy_provinces").geometry)


def road_and_river_layers():
    roads = data.main_roads()
    write("roads", roads.geometry, kind=np.where(roads["highway"] == "motorway", "motorway", "trunk_primary"))
    write("motorways_outside", data.basemap("motorways_outside").geometry)
    write("rivers", data.basemap("rivers").geometry)


def station_layers():
    """Stations with the position of their numbers. The two close stations are smaller and have their number on a leader."""
    s = data.stations()
    m_per_mm = SCALE / 1000
    position, leaders = [], []
    for x, y, sensor in zip(s["x"], s["y"], s["sensor_id"]):
        if sensor in C["leader_offsets_m"]:
            dx, dy = C["leader_offsets_m"][sensor]
            position.append((x + dx, y + dy, "Center"))
            f = C["leader_fraction"]
            leaders.append(LineString([(x, y), (x + dx * f, y + dy * f)]))
        else:
            dx, dy, align = C["label_offsets_mm"].get(sensor, [*C["label_offset_mm"], "left"])
            position.append((x + dx * m_per_mm, y + dy * m_per_mm, align.capitalize()))
    label_x, label_y, label_align = zip(*position)
    write("stations", s.geometry, number=s["number"], station_type=s["station_type"], small=s["sensor_id"].isin(C["leader_offsets_m"]).astype(int),
          label_x=label_x, label_y=label_y, label_align=label_align)
    write("number_leaders", leaders)


def name_layer():
    names = [("province", n) for n in M["province_labels"]] + [("river", n) for n in M["river_labels"]] + [("exclave", M["exclave_label"])]
    write("names", [Point(n["xy"]) for _, n in names], kind=[k for k, _ in names], name=[n["name"].replace("|", "\n") for _, n in names],
          rot=[n.get("rot", 0) for _, n in names])


def landuse_raster():
    """The seven classes of the figure as 1 to 7; 0 (transparent) outside the study area."""
    code, inside = data.read_grid(data.DERIVED / "landuse" / "landuse_class_10m.tif"), data.municipality_10m() > 0
    group = np.zeros(code.shape, np.uint8)
    for k, c in enumerate(CFG["landuse"], start=1):
        group[np.isin(code, c["codes"]) & inside] = k
    with rasterio.open(FOLDER / "landuse.tif", "w", driver="GTiff", height=group.shape[0], width=group.shape[1], count=1, dtype="uint8",
                       crs=data.CRS, transform=from_origin(data.GRID["xmin"], data.GRID["ymax"], 10, 10), compress="deflate", tiled=True) as dst:
        dst.write(group, 1)


def layout_settings():
    """Everything else that the layout script needs, as JSON (the Python of QGIS may not have PyYAML)."""
    s, m = data.stations(), data.municipalities()
    count = s["station_type"].value_counts()
    rivers = ", ".join(n["name"] for n in M["river_labels"])
    texts = {"landuse": [[k, c["color"], c["label"]] for k, c in enumerate(CFG["landuse"], start=1)],
             "traffic": f"Traffic station ({count['traffic']})", "background": f"Background station ({count['background']})",
             "municipality": f"Municipality ({len(m)})", "rivers": f"River ({rivers})",
             "first_ring": f"First-ring limit ({(m['ring'] == 'first_ring').sum()} municipalities)",
             "station_names": s.sort_values("number")["name"].tolist()}
    settings = {**{k: C[k] for k in ("locator_mm", "roads", "colors", "symbols", "north_xy", "scalebar_xy")}, "texts": texts, "crs": data.CRS,
                "map_mm": MAP, "scale": SCALE, "center": M["center"], "page_w_mm": WIDTH, "font": FONT, "font_pt": FS, "title_pt": TITLE_FS, "dpi": CFG["dpi"]}
    (FOLDER / "layout.json").write_text(json.dumps(settings, ensure_ascii=False, indent=1), encoding="utf-8")


def run_qgis(program):
    # An activated conda environment points these variables to its own files, which QGIS must not use.
    env = {k: v for k, v in os.environ.items() if k not in ("PROJ_DATA", "PROJ_LIB", "GDAL_DATA", "GDAL_DRIVER_PATH", "PYTHONPATH", "PYTHONHOME")}
    env["QT_QPA_PLATFORM"] = "offscreen"                      # no window
    bundled = Path(program).resolve().parents[1] / "Resources" / "qgis" / "proj"
    if bundled.is_dir():                                      # macOS application: started outside the bundle it does not find its PROJ files
        env["PROJ_LIB"] = str(bundled)
    script = Path(__file__).with_name("fig3_1_qgis_layout.py")
    r = subprocess.run([program, "run", str(script), "--", f"DATA_DIR={FOLDER}", f"OUT_DIR={OUTPUT}", f"NAME={NAME}"], env=env, capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit(f"Figure 3.1: qgis_process ended with code {r.returncode}\n{r.stdout}\n{r.stderr}")
    print(next((line.strip() for line in r.stdout.splitlines() if line.strip().startswith("QGIS ")), "layout exported"))


def draw(qgis=None):
    """False if the figure was not drawn because QGIS is missing."""
    qgis = qgis or os.environ.get("QGIS_PROCESS")
    program = shutil.which(qgis) if qgis else None
    if program is None:
        reason = f"'{qgis}' is not a program" if qgis else "no path of qgis_process was given"
        print(f"Figure 3.1 was NOT drawn: {reason}. It needs QGIS 3.44; give the path with --qgis or the environment variable QGIS_PROCESS "
              "(see figures/README.md).")
        return False
    use_style()                                               # stops if the font is missing
    shutil.rmtree(FOLDER, ignore_errors=True)
    FOLDER.mkdir(parents=True)
    boundary_layers()
    road_and_river_layers()
    station_layers()
    name_layer()
    landuse_raster()
    layout_settings()
    run_qgis(program)
    print(f"{(OUTPUT / NAME).relative_to(ROOT)}.png")
    return True


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Draw Figure 3.1 with QGIS.")
    parser.add_argument("--qgis", metavar="PATH", help="path of qgis_process (default: environment variable QGIS_PROCESS)")
    draw(parser.parse_args().qgis)
