"""Paths, configuration, raster input/output and the check against reference values."""
from pathlib import Path

import numpy as np
import pandas as pd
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
G = CFG["grid"]
NY10, NX10 = (G["ymax"] - G["ymin"]) // G["pixel_m"], (G["xmax"] - G["xmin"]) // G["pixel_m"]       # 6400, 7600
NY100, NX100 = (G["ymax"] - G["ymin"]) // G["cell_m"], (G["xmax"] - G["xmin"]) // G["cell_m"]       # 640, 760


def write_grid(path, arr, res, *, nodata=None, band_names=None):
    """Write an array on the study grid (res = 10 or 100 m, row 0 in the north) as compressed GeoTIFF."""
    a = arr if arr.ndim == 3 else arr[None]
    path.parent.mkdir(parents=True, exist_ok=True)
    with rasterio.open(path, "w", driver="GTiff", height=a.shape[1], width=a.shape[2], count=a.shape[0],
                       dtype=a.dtype.name, crs=CRS, transform=from_origin(G["xmin"], G["ymax"], res, res),
                       nodata=nodata, compress="deflate", zlevel=9, tiled=True, blockxsize=512, blockysize=512,
                       predictor=3 if np.issubdtype(a.dtype, np.floating) else 2) as dst:
        dst.write(a)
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


def compare(values, rtol=1e-6):
    """Table of recomputed against reference values.

    A value agrees if the difference is at most rtol, relative for values above 1 and absolute below. Values that do not
    agree are listed. If a difference exceeds 1 %, an error is raised. Smaller ones can occur on another platform, because
    the random forest reacts to the last digits of its training values (see notebook 03).
    """
    ref = pd.read_csv(REFERENCE).set_index("key")
    t = pd.DataFrame({"recomputed": pd.Series(values, dtype=float)})
    t["reference"] = ref["value"].reindex(t.index)
    if t["reference"].isna().any():
        raise KeyError(f"no reference value for {t.index[t['reference'].isna()].tolist()}")
    t["unit"] = ref["unit"].reindex(t.index)
    t["abs_diff"] = (t["recomputed"] - t["reference"]).abs()
    scale = t["reference"].abs().clip(lower=1.0)
    t["agrees"] = t["abs_diff"] <= rtol * scale
    print(f"{int(t['agrees'].sum())} of {len(t)} values agree with the reference (tolerance {rtol:g})")
    if not t["agrees"].all():
        print("NOT in agreement:\n" + t[~t["agrees"]].to_string())
    if (t["abs_diff"] > 0.01 * scale).any():
        raise AssertionError("differences above 1 % of the reference value")
    return t
