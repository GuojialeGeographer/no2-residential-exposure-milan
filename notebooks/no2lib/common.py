"""Paths, configuration, raster input/output and the check against reference values."""
import os
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
import rasterio
import yaml
from rasterio.transform import from_origin

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"              # downloaded originals (not in the repository)
DERIVED = ROOT / "data" / "derived"      # small intermediate data shipped with the repository
WORK = ROOT / "data" / "work"            # written by the notebooks, read by later notebooks
FIGURES = ROOT / "figures" / "notebooks"
REFERENCE = ROOT / "data" / "reference" / "reference_values.csv"
WORK.mkdir(parents=True, exist_ok=True)
FIGURES.mkdir(parents=True, exist_ok=True)

CFG = yaml.safe_load((ROOT / "config.yml").read_text(encoding="utf-8"))
CRS = CFG["crs"]
YEARS = CFG["years"]
THREADS = int(os.environ.get("NO2_THREADS", CFG["threads"]))
STRICT = os.environ.get("NO2_STRICT") == "1"
OSM_NOTE = ("Contains information from OpenStreetMap, https://www.openstreetmap.org/copyright, (c) OpenStreetMap contributors, "
            "available under the Open Database License (ODbL) 1.0, https://opendatacommons.org/licenses/odbl/1-0/")
G = CFG["grid"]
NY10, NX10 = (G["ymax"] - G["ymin"]) // G["pixel_m"], (G["xmax"] - G["xmin"]) // G["pixel_m"]       # 6400, 7600
NY100, NX100 = (G["ymax"] - G["ymin"]) // G["cell_m"], (G["xmax"] - G["xmin"]) // G["cell_m"]       # 640, 760


def write_grid(path, arr, res, *, nodata=None, band_names=None, note=None):
    """Write an array on the study grid (res = 10 or 100 m, row 0 in the north) as compressed GeoTIFF.

    note: attribution and license, stored in the copyright tag of the file.
    """
    a = arr if arr.ndim == 3 else arr[None]
    path.parent.mkdir(parents=True, exist_ok=True)
    with rasterio.open(path, "w", driver="GTiff", height=a.shape[1], width=a.shape[2], count=a.shape[0],
                       dtype=a.dtype.name, crs=CRS, transform=from_origin(G["xmin"], G["ymax"], res, res),
                       nodata=nodata, compress="deflate", zlevel=9, tiled=True, blockxsize=512, blockysize=512,
                       predictor=3 if np.issubdtype(a.dtype, np.floating) else 2) as dst:
        dst.write(a)
        if note:
            dst.update_tags(TIFFTAG_COPYRIGHT=note)
        for i, name in enumerate(band_names or [], start=1):
            dst.set_band_description(i, name)


def read_grid(path, band=1):
    """Read one band, given by number or by name."""
    with rasterio.open(path) as src:
        return src.read(band if isinstance(band, int) else src.descriptions.index(band) + 1)


def cells_to_grid(values, row, col):
    """Values of 100 m cells to a 640 x 760 array; cells outside the study area are NaN."""
    arr = np.full((NY100, NX100), np.nan)
    arr[np.asarray(row), np.asarray(col)] = values
    return arr


def report(difference, size, what, rtol, limit):
    """Print one of three outcomes: agreement within rtol, small differences, or failure (an error).

    A difference is measured as |new - reference| / max(1, |reference|): relative above 1, absolute below. Small differences can occur on another platform, because
    the random forest reacts to the last digits of its training values. NO2_STRICT=1 treats them as a failure.
    """
    relative = np.asarray(difference, float) / np.maximum(np.abs(np.asarray(size, float)), 1)
    if not np.isfinite(relative).all():
        raise AssertionError(f"FAILED: missing or non-finite values in the comparison with {what}")
    n = int((relative <= rtol).sum())
    print(f"{n} of {relative.size} values agree with {what} (tolerance {rtol:g}); largest difference {relative.max():.1e}")
    if relative.max() > limit:
        raise AssertionError(f"FAILED: difference above {limit:.0%}")
    if n < relative.size:
        if STRICT:
            raise AssertionError("FAILED: values outside the tolerance (NO2_STRICT=1)")
        print("SMALL DIFFERENCES: the notebook is complete, but not every value is reproduced exactly")
    else:
        print("PASSED")


def compare(values, rtol=1e-6):
    """Check recomputed values against the reference values of the thesis; a scaled difference above 0.01 is an error."""
    ref = pd.read_csv(REFERENCE).set_index("key")
    t = pd.DataFrame({"recomputed": pd.Series(values, dtype=float)})
    if not t.index.isin(ref.index).all():
        raise KeyError(f"no reference value for {t.index[~t.index.isin(ref.index)].tolist()}")
    t[["reference", "unit"]] = ref.loc[t.index, ["value", "unit"]]
    t["abs_diff"] = (t["recomputed"] - t["reference"]).abs()
    off = ~(t["abs_diff"] <= rtol * t["reference"].abs().clip(lower=1))
    if off.any():
        print(t[off].to_string())
    report(t["abs_diff"], t["reference"], "the reference", rtol, 0.01)
    return t


def compare_stored(new, stored, what, limit=0.05):
    """Check results of this run against stored ones, aligned by index and columns. The default limit, 0.05, is for single
    predictions and cells, which may differ more between platforms than means; for summary values pass 0.01."""
    new, stored = pd.DataFrame(new), pd.DataFrame(stored)
    if not (new.index.is_unique and set(new.index) == set(stored.index) and set(new.columns) == set(stored.columns)):
        raise KeyError(f"rows or columns differ from {what}")
    stored = stored.loc[new.index, new.columns]
    report((new - stored).abs().to_numpy().ravel(), stored.to_numpy().ravel(), what, 1e-6, limit)


def add_note(path, note):
    """Store attribution and license in the metadata of a Parquet file."""
    table = pq.read_table(path)
    pq.write_table(table.replace_schema_metadata({**(table.schema.metadata or {}), b"license": note.encode()}), path, compression="zstd")
