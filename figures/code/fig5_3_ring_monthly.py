"""Figure 5.3: monthly area-mean NO2 of the three rings, 2022-2025.

Data: monthly surfaces, that is the 12 base months of the model times the annual factor
(data/derived/figures/base_month_no2_100m.tif, data/reference/reference_values.csv). A cell counts with the number of its
10 m pixels in each ring.
"""
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.transforms import ScaledTranslation, blended_transform_factory

from shared import data
from shared.charts import T, annual_limits, grid, top_legend
from shared.style import CFG, FS, REGION_COLORS, REGION_LABELS, RINGS, STUDY, UNIT, WIDTH, YEARS, axes, dash, figure, save

C, L = CFG["fig5_3"], CFG["fig5_3"]["layout"]


def ring_means():
    """{ring: 48 monthly means}"""
    ring_of = data.municipalities().set_index("muni_idx")["ring"]
    muni = data.municipality_10m()
    out = {}
    base = [data.base_month(m) for m in range(1, 13)]
    for ring in RINGS:
        px = np.isin(muni, ring_of.index[ring_of == ring]).reshape(muni.shape[0] // 10, 10, muni.shape[1] // 10, 10).sum(axis=(1, 3))
        cells = px > 0
        by_month = [np.average(b[cells], weights=px[cells]) for b in base]
        out[ring] = np.array([z * data.value(f"factor_{y}") for y in YEARS for z in by_month])
    return out


def seasons(n):
    """(season, first month, last month) of each run of months in the same season."""
    season_of = {m: s for s, months in STUDY["model"]["seasons"].items() for m in months}
    names, runs, start = [season_of[i % 12 + 1] for i in range(n)], [], 0
    for i in range(1, n + 1):
        if i == n or names[i] != names[start]:
            runs.append((names[start], start, i - 1))
            start = i
    return runs


def draw():
    means = ring_means()
    n = 12 * len(YEARS)
    fig = figure(L["height"])
    ax = axes(fig, L["left"], L["top"], WIDTH - L["left"] - L["right"], L["height"] - L["top"] - L["bottom"])
    for january in range(12, n, 12):
        ax.axvline(january - 0.5, color=T["year_line"]["color"], lw=T["year_line"]["lw"], zorder=1)
    limits = annual_limits(ax)
    above_axes = blended_transform_factory(ax.transData, ax.transAxes) + ScaledTranslation(0, C["season_pad_mm"] / 25.4, fig.dpi_scale_trans)
    for season, first, last in seasons(n):
        if season in C["season_fills"]:
            ax.axvspan(first - 0.5, last + 0.5, color=C["season_fills"][season], lw=0, zorder=0)
        if last > first:                                     # not for the single December at the end
            ax.text((first + last) / 2, 1.0, C["season_names"][season], transform=above_axes, ha="center", va="bottom", fontsize=FS,
                    color=T["threshold_text"]["color"])
    line, handles = C["line"], []
    for r in RINGS:
        style = dict(color=REGION_COLORS[r], lw=line["lw"], ls=dash(T["ring_lines"][r]["dash"]), marker=T["ring_lines"][r]["marker"], mew=0)
        ax.plot(np.arange(n), means[r], ms=line["marker"], zorder=3, **style)
        handles.append(Line2D([], [], ms=line["legend_marker"], label=REGION_LABELS[r], **style))
    ax.set_ylim(0, C["y_step"] * np.ceil(max(v.max() for v in means.values()) / C["y_step"]))
    ax.set_xlim(-C["x_pad"][0], n - C["x_pad"][1])
    ax.set_xticks([6 + 12 * k - 0.5 for k in range(len(YEARS))])
    ax.set_xticklabels([str(y) for y in YEARS])
    ax.set_xticks(np.arange(n), minor=True)
    ax.tick_params(axis="x", which="major", length=0, pad=T["tick_pad_pt"])
    ax.tick_params(axis="x", which="minor", length=C["minor_tick_pt"])
    ax.set_ylabel(f"Area-mean NO$_2$ ({UNIT})")
    grid(ax, "y")
    top_legend(fig, handles + limits, handlelength=line["handlelength"], columnspacing=C["legend_columnspacing"])
    save(fig, "fig5_3_ring_monthly")


if __name__ == "__main__":
    draw()
