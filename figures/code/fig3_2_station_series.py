"""Figure 3.2: monthly mean NO2 at the 16 stations, 2022-2025.

Data: hourly observations of ARPA Lombardia (data/derived/observations). A month is shown when at least 75 % of its hours
are valid; the line is interrupted at the other months.
"""
import numpy as np
from matplotlib.lines import Line2D

from shared import data
from shared.charts import NO2_LABEL, T, annual_limits
from shared.style import CFG, FS, TITLE_FS, TYPE_COLORS, TYPE_MARKERS, WIDTH, YEARS, axes, figure, save

C, L = CFG["fig3_2"], CFG["fig3_2"]["layout"]


def draw():
    months = data.monthly_means()
    months["t"] = (months["year"] - YEARS[0]) * 12 + months["month"] - 1
    n = 12 * len(YEARS)
    y_max = C["y_step"] * np.ceil(months.loc[months["included"], "no2"].max() / C["y_step"])
    stations = data.stations().sort_values("number")

    ncol, ph = L["ncol"], L["panel_h"]
    nrow = -(-len(stations) // ncol)
    pw = (WIDTH - L["left"] - L["right"] - L["gap"] * (ncol - 1)) / ncol
    panels_h = nrow * ph + (nrow - 1) * L["vgap"]
    H = L["top"] + panels_h + L["bottom"]
    fig = figure(H)
    titles = []
    for k, s in enumerate(stations.itertuples()):
        r, c = divmod(k, ncol)
        ax = axes(fig, L["left"] + c * (pw + L["gap"]), L["top"] + r * (ph + L["vgap"]), pw, ph)
        d = months[months["sensor_id"] == s.sensor_id].sort_values("t")
        y = np.where(d["included"], d["no2"], np.nan)
        color, marker = TYPE_COLORS[s.station_type], TYPE_MARKERS[s.station_type]
        ax.plot(d["t"], y, color=color, lw=C["line_lw"], zorder=3)
        ax.scatter(d["t"], y, s=C["marker_pt2"], color=color, marker=marker, linewidths=0, zorder=4)
        for january in range(12, n, 12):
            ax.axvline(january - 0.5, color=T["year_line"]["color"], lw=T["year_line"]["lw"], zorder=1)
        limits = annual_limits(ax)
        ax.set_xlim(-0.8, n - 0.2)
        ax.set_ylim(0, y_max)
        ax.set_yticks(np.arange(0, y_max + 1, C["y_step"]))
        ax.set_xticks([6 + 12 * i - 0.5 for i in range(len(YEARS))])
        ax.tick_params(axis="x", length=0, pad=2.0)
        ax.set_xticklabels([str(v) for v in YEARS] if r == nrow - 1 else [])
        if c != 0:
            ax.set_yticklabels([])
        ax.grid(axis="y", color=T["grid"]["color"], lw=T["grid"]["lw"], zorder=0)
        ax.set_axisbelow(True)
        title = ax.set_title(f"$\\bf{{{s.number}}}$  {s.name}", loc="left", fontsize=TITLE_FS, pad=2.0)
        titles.append((title, color, marker))

    # the symbol of the station type after each title; its place follows from the drawn width of the text
    fig.canvas.draw()
    m = C["title_marker"]
    for title, color, marker in titles:
        box = title.get_window_extent(fig.canvas.get_renderer())
        x, y = fig.transFigure.inverted().transform((box.x1 + m["gap_mm"] / 25.4 * fig.dpi, (box.y0 + box.y1) / 2))
        fig.add_artist(Line2D([x], [y], transform=fig.transFigure, marker=marker, ls="", ms=m["size"], mfc=color, mec="black", mew=m["edge"]))
    fig.text(1.0 / WIDTH, 1 - (L["top"] + panels_h / 2) / H, f"Monthly mean {NO2_LABEL}", rotation=90, va="center", ha="left", fontsize=FS)
    handles = [Line2D([], [], color=TYPE_COLORS[t], lw=C["line_lw"], marker=TYPE_MARKERS[t], ms=C["legend_marker"][t], mew=0,
                      label=f"{t.capitalize()} station") for t in ("traffic", "background")] + limits
    fig.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, 1 - 0.8 / H), ncol=len(handles), fontsize=FS, frameon=False,
               handlelength=2.0, columnspacing=2.0, borderaxespad=0)
    save(fig, "fig3_2_station_series")


if __name__ == "__main__":
    draw()
