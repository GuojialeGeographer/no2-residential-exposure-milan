"""Figure 6.1: area mean (AM) and population-weighted exposure (PWE) of the study area and the rings, 2022-2025.

Data: data/reference/tables/table_6_1_am_pwe.csv.
"""
import numpy as np
from matplotlib.lines import Line2D

from shared import data
from shared.charts import GRAY, NO2_LABEL, T, dot_handle, grid, h_interval, interval_handle, limit_name, no_y_axis, ref_line, top_legend
from shared.style import CFG, INK, PAPER, REGION_COLORS, REGION_LABELS, REGIONS, WIDTH, axes, figure, save

C, L = CFG["fig6_1"], CFG["fig6_1"]["layout"]
LIMIT = 20


def draw():
    t = data.table("6_1_am_pwe").query("period == 'four_year'").set_index("region").loc[REGIONS]
    fig = figure(L["height"])
    ax = axes(fig, L["left"], L["top"], WIDTH - L["left"] - L["right"], L["height"] - L["top"] - L["bottom"])
    m, iv, lw = C["marker"], C["interval"], T["interval"]["lw"]
    rows = np.arange(len(REGIONS))[::-1]
    for y, region in zip(rows, REGIONS):
        s, color = t.loc[region], REGION_COLORS[region]
        ax.plot([s["am"], s["pwe"]], [y, y], color=color, lw=C["bar_lw"], solid_capstyle="butt", zorder=2)
        # intervals next to the line, AM below and PWE above, with a small symbol at the estimate
        for c, fill in (("am", PAPER), ("pwe", GRAY)):
            h_interval(ax, (s[f"{c}_ci_lo"], s[f"{c}_ci_hi"]), y + iv[c])
            ax.plot([s[c]], [y + iv[c]], ls="none", marker="o", ms=iv["marker"], mfc=fill, mec=GRAY, mew=lw, zorder=5)
        for c, fill in (("am", PAPER), ("pwe", color)):
            ax.scatter([s[c]], [y], s=m["area_pt2"], marker="o", facecolor=fill, edgecolor=color, linewidths=m["edge_lw"], zorder=3)
    lo = min(LIMIT, t["am"].min(), t["am_ci_lo"].min(), t["pwe_ci_lo"].min()) - C["x_margin"]
    hi = max(t["pwe"].max(), t["am_ci_hi"].max(), t["pwe_ci_hi"].max()) + C["x_margin"]
    ax.set_xlim(lo, hi)
    ax.set_xticks(np.arange(C["x_tick"] * np.ceil(lo / C["x_tick"]), hi + 1e-9, C["x_tick"]))
    ax.axvline(LIMIT, **ref_line(T["threshold_line"]), zorder=1)
    pad = T["threshold_text"]["pad_mm"]
    limit_name(ax, LIMIT, (LIMIT, 1.0), (pad, -pad), ("data", "axes fraction"), "left", "top")
    ax.set_ylim(-C["y_pad"] + iv["am"], len(REGIONS) - 1 + C["y_pad"] + iv["pwe"])
    ax.set_yticks(rows)
    ax.set_yticklabels([REGION_LABELS[r] for r in REGIONS])
    no_y_axis(ax)
    grid(ax, "x")
    ax.set_xlabel(NO2_LABEL)
    top_legend(fig, [dot_handle(False, "Area mean (AM)", m["legend"], m["edge_lw"]),
                     dot_handle(True, "Population-weighted exposure (PWE)", m["legend"], m["edge_lw"]),
                     Line2D([], [], color=INK, lw=C["bar_lw"], label="PWE − AM"),
                     interval_handle("95% interval of AM (below line)", marker="o", ms=iv["marker"], mfc=PAPER, mec=GRAY, mew=lw),
                     interval_handle("95% interval of PWE (above line)", marker="o", ms=iv["marker"], mfc=GRAY, mec=GRAY, mew=lw)], columns=3)
    save(fig, "fig6_1_am_pwe")


if __name__ == "__main__":
    draw()
