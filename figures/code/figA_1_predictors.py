"""Figure A.1: the 25 static predictors of the model on the 100 m grid.

Data: predictors computed by prepare.py from data/derived. Values beyond the color range get the color of its end, marked with ≤ or ≥
at the color bar. Road predictors: OpenStreetMap; land use: DUSAF 7.0, Regione Lombardia; NDVI: Copernicus Sentinel-2; residents: ISTAT.
"""
import numpy as np
from matplotlib.colors import LogNorm, Normalize

from shared import data
from shared import maps as mp
from shared.style import CFG, FS, STUDY, TITLE_FS, WIDTH, axes, figure, save

C, L = CFG["figA_1"], CFG["figA_1"]["layout"]


def number(v):
    if abs(v) >= 1000:
        return f"{v:,.0f}"
    if abs(v) >= 10 or v == 0:
        return f"{v:.0f}"
    return f"{v:.2g}" if abs(v) < 1 else f"{v:.1f}"


def color_range(values, spec):
    """values = the cells with their center in the study area"""
    if "log" in spec:
        return LogNorm(*spec["log"])
    if "fixed" in spec:
        return Normalize(*spec["fixed"])
    lo, hi = np.percentile(values, C["percentiles"])
    return Normalize(0.0 if values.min() >= 0 and lo < C["zero_floor"] * hi else lo, hi)


def color_bar(fig, image, x, y, width, norm, values):
    """Horizontal bar with three labels and pointed ends where values lie outside the range."""
    below, above = bool((values < norm.vmin).any()), bool((values > norm.vmax).any())
    ends = {(False, False): "neither", (True, False): "min", (False, True): "max", (True, True): "both"}[(below, above)]
    bar = fig.colorbar(image, cax=axes(fig, x, y, width, L["bar_h"]), orientation="horizontal", extend=ends, extendfrac=0.05)
    bar.outline.set_linewidth(0.4)
    if isinstance(norm, LogNorm):
        ticks = [norm.vmin, 1, norm.vmax]
        labels = [f"{t:g}" for t in ticks]
        below = above = True                                 # the lower limit contains the zeros
        bar.minorticks_off()
    else:
        ticks = [norm.vmin, (norm.vmin + norm.vmax) / 2, norm.vmax]
        labels = [number(t) for t in ticks]
    bar.set_ticks(ticks)
    bar.set_ticklabels(["≤ " * below + labels[0], labels[1], "≥ " * above + labels[2]])
    bar.ax.tick_params(labelsize=FS, length=1.5, width=0.4, pad=1.0)
    first, _, last = bar.ax.get_xticklabels()
    first.set_ha("left")
    last.set_ha("right")


def draw():
    names = STUDY["predictors"]["static"]
    cells = data.predictors(["row", "col", "center_inside", *names])
    x0, y0, x1, y1 = data.study_area().bounds
    pad, ncol = L["pad_m"], L["ncol"]
    extent = (x0 - pad, y0 - pad, x1 + pad, y1 + pad)
    w = (WIDTH - L["left"] - L["right"] - L["gap"] * (ncol - 1)) / ncol
    h = mp.height_of(extent, w)
    row_h = L["title_h"] + h + L["bar_gap"] + L["bar_h"] + L["below"]
    fig = figure(-(-len(names) // ncol) * row_h + L["bottom"])
    for i, name in enumerate(names):
        spec = C["names"][name]
        x, y = L["left"] + (i % ncol) * (w + L["gap"]), (i // ncol) * row_h + L["title_h"]
        ax = mp.setup(fig, x, y, w, extent)
        ax.set_xticks([])
        ax.set_yticks([])
        values = cells[name].to_numpy(float) * spec.get("scale", 1.0)
        inside = values[cells["center_inside"]]
        norm = color_range(inside, spec)
        shown = np.clip(values, norm.vmin, None) if "log" in spec else values
        image = mp.raster(ax, data.to_grid(shown, cells["row"], cells["col"]), "viridis", norm)
        mp.outline(ax, C["outline_lw"])
        second_line = " ".join(t for t in (spec.get("sub"), f"({spec['unit']})" if "unit" in spec else None) if t)
        ax.text(extent[0], extent[3] + (L["title_h"] - L["title_inset"]) * ax.m_per_mm,
                mp.bold_letter(f"({i + 1}) {spec['name']}" + (f"\n{second_line}" if second_line else "")),
                ha="left", va="top", fontsize=TITLE_FS, linespacing=1.0, clip_on=False)
        color_bar(fig, image, x + L["bar_inset"], y + h + L["bar_gap"], w - 2 * L["bar_inset"], norm, inside)
        if i == 0:
            k, N, S = ax.m_per_mm, C["north_mm"], C["scalebar"]
            mp.north(ax, extent[0] + N["dx"] * k, extent[1] + N["dy"] * k, h_mm=N["h"])
            mp.scalebar(ax, extent[0] + S["dx_mm"] * k, extent[1] + S["dy_mm"] * k, S["km"])
    save(fig, "figA_1_predictors")


if __name__ == "__main__":
    draw()
