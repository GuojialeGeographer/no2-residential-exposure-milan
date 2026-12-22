"""Figure 5.5: (a) network-wide annual scaling factors with 95 % intervals and the annual ratio of each station, (b) annual mean
of the network.

Data: factors, intervals and network means from data/reference; station ratios computed here from the monthly means.
"""
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D

from shared import data
from shared.charts import T, grid, panel_label, ref_line, swarm_offsets, year_axis
from shared.style import CFG, FS, INK, PAPER, TYPE_COLORS, TYPE_MARKERS, UNIT, WIDTH, YEARS, axes, figure, pt, save

C, L = CFG["fig5_5"], CFG["fig5_5"]["layout"]


def station_ratios():
    """Annual level of each station relative to its own four-year mean, free of the seasonal cycle.

    log(monthly mean) = station + year + month is fitted by least squares to all included months, as for the network factor.
    The ratio is the mean of log(value) - month over the months of a year, minus its mean over the four years, exponentiated.
    """
    m = data.monthly_means().query("included").copy()
    y = np.log(m["no2"].to_numpy())
    design = np.hstack([pd.get_dummies(m["sensor_id"]).to_numpy(float), pd.get_dummies(m["year"]).to_numpy(float)[:, 1:],
                        pd.get_dummies(m["month"]).to_numpy(float)[:, 1:]])
    month_term = np.r_[0.0, np.linalg.lstsq(design, y, rcond=None)[0][-11:]]
    m["level"] = y - (month_term - month_term.mean())[m["month"] - 1]
    level = m.groupby(["sensor_id", "year"])["level"].mean().unstack()
    return np.exp(level.sub(level.mean(axis=1), axis=0))


def draw():
    ratios = station_ratios()
    station_type = data.stations().set_index("sensor_id").loc[ratios.index, "station_type"]
    factors = np.array([data.value(f"factor_{y}") for y in YEARS])
    lo, hi = np.array([data.interval(f"factor_{y}") for y in YEARS]).T
    network = np.array([data.value(f"network_annual_mean_{y}") for y in YEARS])

    H, w_b = L["height"], L["panel_b_w"]
    w_a, h = WIDTH - L["left"] - L["right"] - L["gap"] - w_b, H - L["top"] - L["bottom"]
    fig = figure(H)
    a = axes(fig, L["left"], L["top"], w_a, h)
    a.axhline(1.0, **ref_line(T["ref_line"]), zorder=1)
    y0, y1 = C["ylim"]
    x_span = YEARS[-1] - YEARS[0] + 2 * C["x_pad"]
    p = C["station_points"]
    for y in YEARS:
        offset = swarm_offsets(ratios[y], p["point_mm"], h / (y1 - y0), p["max_half_width_mm"])
        x = y + p["dx"] + offset / (w_a / x_span)
        for t in ("traffic", "background"):
            of_type = (station_type == t).to_numpy()
            a.scatter(x[of_type], ratios[y].to_numpy()[of_type], s=p["area_pt2"], marker=TYPE_MARKERS[t], color=TYPE_COLORS[t], alpha=p["alpha"],
                      linewidths=0, zorder=2)
    f = C["factor"]
    x = np.array(YEARS, float) + f["dx"]
    a.errorbar(x, factors, yerr=[factors - lo, hi - factors], fmt="o", ms=f["marker"], color=INK, mfc=INK, ecolor=INK, elinewidth=f["lw"],
               capsize=f["capsize"], capthick=f["lw"], zorder=4)
    for xi, v in zip(x, factors):
        a.annotate(f"{v:.3f}", (xi, v), xytext=(pt(f["label_dx_mm"]), 0), textcoords="offset points", ha="left", va="center", fontsize=FS, zorder=5)
    a.set_ylim(y0, y1)
    a.set_yticks(np.round(np.arange(y0, y1 + 1e-9, C["y_step"]), 10))
    a.set_ylabel("Annual scaling factor")

    b = axes(fig, WIDTH - L["right"] - w_b, L["top"], w_b, h)
    nw = C["network"]
    b.plot(YEARS, network, color=INK, lw=nw["lw"], marker="s", ms=nw["marker"], mfc=PAPER, mec=INK, mew=nw["edge_lw"], zorder=3)
    for y, v in zip(YEARS, network):
        b.annotate(f"{v:.1f}", (y, v), xytext=(0, pt(nw["label_dy_mm"])), textcoords="offset points", ha="center", va="bottom", fontsize=FS, zorder=5)
    b.set_ylim(nw["ylim"])
    b.set_yticks(range(nw["ylim"][0], nw["ylim"][1] + 1, nw["y_step"]))
    b.set_ylabel(f"Network annual mean NO$_2$ ({UNIT})")
    grid(b, "y")
    for ax, letter in ((a, "a"), (b, "b")):
        year_axis(ax, YEARS, C["x_pad"])
        panel_label(ax, letter)

    g = C["legend"]
    handles = [Line2D([], [], ls="none", marker=TYPE_MARKERS[t], color=TYPE_COLORS[t], alpha=p["alpha"], ms=g["marker"], mew=0,
                      label=f"{t.capitalize()} station") for t in ("traffic", "background")]
    handles.append(Line2D([], [], color=INK, lw=f["lw"], marker="o", ms=f["marker"], label="Network factor, 95% interval"))
    fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(L["left"] / WIDTH, 1 - T["legend"]["top_mm"] / H), ncol=3, frameon=False,
               borderaxespad=0, handlelength=g["handlelength"], columnspacing=g["columnspacing"])
    save(fig, "fig5_5_annual_factors")


if __name__ == "__main__":
    draw()
