"""Figure 5.1: observed NO2 against the prediction of a model trained without the station, (a) station-months, (b) station means.

Data: leave-one-station-out predictions (data/derived/ensembles/loso_predictions.parquet), averaged over the 20 seeds, and the
monthly means of the observations. The numbers in (b) are the station numbers of figure 3.1.
"""
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.ticker import MultipleLocator

from shared import data
from shared.charts import T, panel_label, top_legend
from shared.style import CFG, FS, TYPE_COLORS, TYPE_MARKERS, UNIT, WIDTH, axes, figure, pt, save

C, L = CFG["fig5_1"], CFG["fig5_1"]["layout"]


def draw():
    months = data.held_out_predictions()
    means = months.groupby("sensor_id").agg(obs=("obs", "mean"), pred=("pred", "mean"), number=("number", "first"), type=("station_type", "first"))
    side = (WIDTH - L["left"] - L["gap"] - L["right"]) / 2
    fig = figure(L["top"] + side + L["bottom"])
    diagonal = dict(color=T["diagonal"]["color"], lw=T["diagonal"]["lw"])

    a = axes(fig, L["left"], L["top"], side, side)
    m = C["month_marker"]
    for t in ("background", "traffic"):
        d = months[months["station_type"] == t]
        a.scatter(d["obs"], d["pred"], s=m["area_pt2"], marker=TYPE_MARKERS[t], facecolor=TYPE_COLORS[t], edgecolor="none", alpha=m["alpha"], zorder=3)
    upper = C["axis_step"] * np.ceil(months[["obs", "pred"]].max().max() / C["axis_step"])

    b = axes(fig, L["left"] + side + L["gap"], L["top"], side, side)
    for s in means.itertuples():
        b.scatter(s.obs, s.pred, s=C["mean_marker_pt2"], marker=TYPE_MARKERS[s.type], facecolor=TYPE_COLORS[s.type], edgecolor="none", zorder=3)
        dx, dy, ha = C["label_offsets_mm"].get(s.number, C["label_offset_mm"])
        b.annotate(str(s.number), (s.obs, s.pred), xytext=(pt(dx), pt(dy)), textcoords="offset points", ha=ha, va="center", fontsize=FS, zorder=4)

    for ax, letter, limits, step in ((a, "a", [0, upper], C["axis_step"]), (b, "b", C["means_range"], C["means_step"])):
        ax.plot(limits, limits, **diagonal, zorder=2)
        ax.set_xlim(limits)
        ax.set_ylim(limits)
        ax.set_aspect("equal", adjustable="box")
        ax.set_xlabel(f"Observed NO$_2$ ({UNIT})")
        ax.set_ylabel(f"Predicted NO$_2$ ({UNIT})")
        ax.xaxis.set_major_locator(MultipleLocator(step))
        ax.yaxis.set_major_locator(MultipleLocator(step))
        panel_label(ax, letter)
    top_legend(fig, [Line2D([], [], ls="none", marker=TYPE_MARKERS[t], color=TYPE_COLORS[t], ms=C["legend_marker"], mew=0,
                            label=f"{t.capitalize()} station") for t in ("traffic", "background")] + [Line2D([], [], **diagonal, label="1:1 line")])
    save(fig, "fig5_1_observed_predicted")


if __name__ == "__main__":
    draw()
