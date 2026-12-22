"""Figure 6.2: cumulative distribution of the residents over the four-year mean NO2 at their residence.

Data: four-year surface (data/derived/no2_surfaces_100m.tif) and residents by cell and ring (prepare.py).
"""
import numpy as np
from matplotlib.lines import Line2D

from shared import data
from shared.charts import T, grid, limit_name, ref_line, top_legend
from shared.style import CFG, REGION_COLORS, REGION_LABELS, REGIONS, UNIT, WIDTH, axes, dash, figure, save

C, L = CFG["fig6_2"], CFG["fig6_2"]["layout"]


def share_at_or_below(levels, no2, residents):
    order = np.argsort(no2, kind="mergesort")
    cumulated = np.concatenate([[0.0], np.cumsum(residents[order])])
    return cumulated[np.searchsorted(no2[order], levels, side="right")] / cumulated[-1]


def draw():
    residents = data.residents_by_ring()
    residents["study_area"] = residents.sum(axis=1)
    row, col = residents.index.get_level_values("row"), residents.index.get_level_values("col")
    no2 = data.surface("four_year")[row, col]
    x0, x1 = C["xlim"]
    levels = np.arange(round(x0 / C["level_step"]), round(x1 / C["level_step"]) + 1) * C["level_step"]

    fig = figure(L["height"])
    ax = axes(fig, L["left"], L["top"], WIDTH - L["left"] - L["right"], L["height"] - L["top"] - L["bottom"])
    for limit in CFG["threshold_names"]:
        ax.axvline(limit, **ref_line(T["threshold_line"]), zorder=1)
        limit_name(ax, limit, (limit, 1.0), (0, T["threshold_text"]["pad_mm"]), ("data", "axes fraction"), "center", "bottom")
    handles = []
    for r in REGIONS:
        share = share_at_or_below(levels, no2, residents[r].to_numpy())
        style = dict(color=REGION_COLORS[r], lw=C["lw"]["study_area" if r == "study_area" else "ring"], ls=dash(T["ring_lines"][r]["dash"]))
        ax.plot(levels, 100 * share, zorder=3 if r == "study_area" else 2, solid_joinstyle="round", **style)
        handles.append(Line2D([], [], label=REGION_LABELS[r], **style))
    ax.set_xlim(x0, x1)
    ax.set_ylim(0, 100)
    ax.set_xticks(np.arange(x0, x1 + 1e-9, C["x_tick"]))
    ax.set_xlabel(f"Four-year mean NO$_2$ at residence ({UNIT})")
    ax.set_ylabel("Residents at or below (%)")
    grid(ax, "y")
    top_legend(fig, handles, **C["legend"])
    save(fig, "fig6_2_population_cdf")


if __name__ == "__main__":
    draw()
