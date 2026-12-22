"""Figure 8.1: residents by the difference between the 2025 annual mean NO2 at their residence and 20 µg m-3.

Data: surface of 2025 (data/derived/no2_surfaces_100m.tif) and residents by cell and ring (prepare.py).
"""
import numpy as np
from matplotlib.patches import Patch

from shared import data
from shared.charts import T, grid, limit_name, top_legend
from shared.style import CFG, INK, PAPER, REGION_COLORS, REGION_LABELS, RINGS, UNIT, WIDTH, axes, figure, save

C, L = CFG["fig8_1"], CFG["fig8_1"]["layout"]


def draw():
    residents = data.residents_by_ring()
    row, col = residents.index.get_level_values("row"), residents.index.get_level_values("col")
    difference = data.surface("year_2025")[row, col] - C["reference"]
    width = C["bin"]
    k = np.ceil(difference / width).astype(int) - 1          # bins contain their upper edge
    left = np.arange(k.min(), k.max() + 1) * width

    fig = figure(L["height"])
    ax = axes(fig, L["left"], L["top"], WIDTH - L["left"] - L["right"], L["height"] - L["top"] - L["bottom"])
    total = np.zeros(len(left))
    handles = []
    for r in RINGS:
        thousands = np.bincount(k - k.min(), weights=residents[r]) / 1e3
        style = dict(edgecolor=PAPER, hatch=T["ring_hatches"][r], linewidth=C["bar_edge_lw"])
        ax.bar(left, thousands, width=width, align="edge", bottom=total, color=REGION_COLORS[r], zorder=2, **style)
        handles.append(Patch(facecolor=REGION_COLORS[r], label=REGION_LABELS[r], **style))
        total += thousands
    ax.axvline(0, color=INK, lw=C["zero_line_lw"], zorder=3)
    limit_name(ax, C["reference"], (0, 1.0), (T["threshold_text"]["pad_mm"], C["zero_label_dy_mm"]), ("data", "axes fraction"), "left", "top")
    ax.set_xlim(left[0] - width, left[-1] + 2 * width)
    ax.set_ylim(0, C["y_step"] * np.ceil(total.max() / C["y_step"]))
    ax.set_xlabel(f"2025 annual mean NO$_2$ at residence − {C['reference']} ({UNIT})")
    ax.set_ylabel("Residents (thousands)")
    grid(ax, "y")
    top_legend(fig, handles, handlelength=C["legend_handlelength"])
    save(fig, "fig8_1_excess_2025")


if __name__ == "__main__":
    draw()
