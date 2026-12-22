"""Figure 7.2: distribution of (a) PWE and (b) PWE - AM over the 133 municipalities, by ring.

Data: data/reference/tables/table_A_1_municipalities.csv. Each point is a municipality; the points are moved sideways so that they
do not overlap.
"""
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.ticker import MultipleLocator

from shared import data
from shared.charts import grid, no_y_axis, panel_label, swarm_offsets, top_legend
from shared.style import CFG, FS, INK, PAPER, REGION_COLORS, REGION_LABELS, RINGS, UNIT, WIDTH, axes, figure, pt, save

C, L = CFG["fig7_2"], CFG["fig7_2"]["layout"]
LABELS = {"pwe": f"Municipal PWE ({UNIT})", "diff": f"Within-municipality difference, PWE$_j$ − AM$_j$ ({UNIT})"}


def draw():
    # the order decides which of two equal values is placed first: largest contribution to the total difference first
    t = data.table("A_1_municipalities").sort_values("within_contribution", ascending=False, kind="mergesort")
    width, ph, med = WIDTH - L["left"] - L["right"], L["panel_h"], C["median"]
    band = ph / len(RINGS)                                    # height of a ring in mm; one unit of the y axis
    size = C["point_mm"]
    radius = (size * np.sqrt(C["point_area_scale"]) + C["point_edge_lw"] * 25.4 / 72) / 2
    fig = figure(L["top"] + 2 * ph + L["gap"] + L["bottom"])
    for i, (column, xlabel) in enumerate(LABELS.items()):
        ax = axes(fig, L["left"], L["top"] + i * (ph + L["gap"]), width, ph)
        tick = C["ticks"][column]
        lo = 0.0 if column == "diff" else tick * np.floor(t[column].min() / tick)
        hi = tick * np.ceil(t[column].max() / tick)
        position = {}
        for y, ring in zip((2, 1, 0), RINGS):
            d = t[t["ring"] == ring]
            points = y + swarm_offsets(d[column], size, width / (hi - lo), C["swarm_half_width"] * band) / band
            position.update(zip(d["name"], zip(d[column], points)))
            ax.scatter(d[column], points, s=pt(size) ** 2 * C["point_area_scale"], color=REGION_COLORS[ring], edgecolor=PAPER,
                       linewidths=C["point_edge_lw"], zorder=3)
            if len(d) > 1:
                m = np.median(d[column])
                ax.plot([m, m], [y - med["half_height"], y + med["half_height"]], color=INK, lw=med["lw"], zorder=2)
        ax.set_xlim(lo, hi)
        ax.set_ylim(-0.5, len(RINGS) - 0.5)
        ax.xaxis.set_major_locator(MultipleLocator(tick))
        ax.set_yticks(range(len(RINGS)))
        ax.set_yticklabels([f"{REGION_LABELS[r]} (n = {(t['ring'] == r).sum()})" for r in RINGS[::-1]])
        no_y_axis(ax)
        grid(ax, "x")
        ax.set_xlabel(xlabel)
        panel_label(ax, "ab"[i], dx_mm=-L["left"] + C["panel_label_mm"][0], dy_mm=C["panel_label_mm"][1])
        for name, dx, dy, ha in C["names"][column]:
            ax.annotate("Milan" if name == "Milano" else name, position[name], xytext=(pt(dx), pt(dy)), textcoords="offset points", ha=ha, va="center", fontsize=FS, zorder=6,
                        arrowprops=dict(arrowstyle="-", lw=C["leader"]["lw"], color=C["leader"]["color"], shrinkA=1.0, shrinkB=pt(radius) + 0.5))
    top_legend(fig, [Line2D([], [], color=INK, lw=med["lw"], marker="|", ms=med["legend_size"], mew=med["lw"], ls="none",
                            label="Median across municipalities (unweighted)")])
    save(fig, "fig7_2_municipal_distribution")


if __name__ == "__main__":
    draw()
