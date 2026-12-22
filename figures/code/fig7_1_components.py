"""Figure 7.1: PWE - AM of the study area split into the parts between rings, between municipalities of a ring and within
municipalities, for the four-year mean, winter and summer.

Data: data/reference/reference_values.csv (b1, b2, w and their shares).
"""
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

from shared import data
from shared.charts import GRAY, T, grid, h_interval, no_y_axis, top_legend
from shared.style import CFG, FS, PAPER, UNIT, WIDTH, axes, figure, save

C, L = CFG["fig7_1"], CFG["fig7_1"]["layout"]
PARTS = {"b1": "Between rings", "b2": "Between municipalities within rings", "w": "Within municipalities"}
GROUPS = [{"four_year": "Four-year mean"}, {"winter": "Winter\n(December–February)", "summer": "Summer\n(June–August)"}]


def draw():
    bar = C["bar"]
    rows, y = [], 0.0
    for group in GROUPS:
        for period, label in group.items():
            rows.append((period, label, y))
            y -= bar["step"]
        y -= bar["group_gap"]
    bottom_row = rows[-1][2]
    diff = {p: data.value(f"diff_{p}_study_area") for p, _, _ in rows}
    limits = {p: data.interval(f"diff_{p}_study_area") for p, _, _ in rows}
    H = L["top"] + L["bottom"] + (1.0 - bottom_row) * L["row"]
    fig = figure(H)
    ax = axes(fig, L["left"], L["top"], WIDTH - L["left"] - L["right"], H - L["top"] - L["bottom"])
    for period, _, y in rows:
        x = 0.0
        for part in PARTS:
            v = data.value(f"{part}_{period}")
            ax.barh(y, v, left=x, height=bar["height"], color=C["colors"][part], edgecolor=PAPER, linewidth=bar["edge_lw"], zorder=2)
            ax.text(x + v / 2, y, f"{data.value(f'share_{part}_{period}_pct'):.1f}%", ha="center", va="center", fontsize=FS,
                    color=C["text_colors"][part], zorder=3)
            x += v
        # interval of the total, halfway between the bar and the row above
        y_interval = y + bar["height"] / 2 + (bar["step"] - bar["height"]) / 2
        h_interval(ax, limits[period], y_interval)
        ax.plot([diff[period]], [y_interval], ls="none", marker="D", ms=C["total_marker"], mfc=GRAY, mec=GRAY, zorder=5)
    ax.set_yticks([y for _, _, y in rows])
    ax.set_yticklabels([label for _, label, _ in rows])
    no_y_axis(ax)
    ax.set_ylim(bottom_row - C["y_pad"], C["y_pad"])
    x_max = C["x_limit_step"] * np.ceil(max(hi for _, hi in limits.values()) / C["x_limit_step"])
    ax.set_xlim(0, x_max)
    ax.set_xticks(np.arange(0, x_max + 1e-9, C["x_step"]))
    ax.set_xlabel(f"Population–area difference, PWE − AM ({UNIT})")
    grid(ax, "x")
    top_legend(fig, [Patch(facecolor=C["colors"][part], edgecolor="none", label=label) for part, label in PARTS.items()]
               + [Line2D([], [], color=GRAY, lw=T["interval"]["lw"], marker="D", ms=C["total_marker"], mfc=GRAY, mec=GRAY,
                         label="Total, with 95% interval")], handlelength=C["legend_handlelength"])
    save(fig, "fig7_1_components")


if __name__ == "__main__":
    draw()
