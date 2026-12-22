"""Figure 6.6: six indicators of the four-year mean NO2, from station averages to PWE on the 100 m surface.

Data: data/reference/reference_values.csv; the interval of the municipal means comes from the 500 station samples
(data/derived/ensembles/resample_summaries.parquet). The station means are observations and have no interval.
"""
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D

from shared import data
from shared.charts import NO2_LABEL, T, h_interval, interval_handle, no_y_axis, ref_line, top_legend
from shared.style import CFG, FS, INK, TYPE_COLORS, WIDTH, axes, figure, pt, save

C, L = CFG["fig6_6"], CFG["fig6_6"]["layout"]


def municipal_mean_interval():
    """PWE minus the part within municipalities is the mean of the municipal area means, weighted by residents."""
    s = pd.read_parquet(data.DERIVED / "ensembles" / "resample_summaries.parquet", columns=["pwe_four_year_study_area", "w_four_year"])
    return np.quantile(s["pwe_four_year_study_area"] - s["w_four_year"], [0.025, 0.975])


def draw():
    background = data.stations().query("station_type == 'background'")
    n_urban = int((background["station_area"] == "urban").sum())
    v, ci = data.value, data.interval
    rows = [(f"Urban background stations (n = {n_urban}), mean", v("bg_obs_mean_urban_background_four_year"), None),
            (f"All background stations (n = {len(background)}), mean", v("bg_obs_mean_all_background_four_year"), None),
            ("Area mean, 100 m surface", v("am_four_year_study_area"), ci("am_four_year_study_area")),
            ("Municipal area means, population-weighted", v("ladder_municipal_mean_four_year"), municipal_mean_interval()),
            ("PWE, 1 km surface", v("coarse_pwe_four_year_study_area"), ci("coarse_pwe_four_year_study_area")),
            ("PWE, 100 m surface", v("pwe_four_year_study_area"), ci("pwe_four_year_study_area"))]
    rows.sort(key=lambda r: r[1])
    pwe = v("pwe_four_year_study_area")
    observed = dict(marker="o", color=TYPE_COLORS["background"], ms=C["marker"], mew=0, ls="none")
    modeled = dict(marker="D", color=INK, ms=C["marker"], mew=0, ls="none")

    fig = figure(L["height"])
    ax = axes(fig, L["left"], L["top"], WIDTH - L["left"] - L["right"], L["height"] - L["top"] - L["bottom"])
    everything = np.concatenate([[value] if limits is None else [value, *limits] for _, value, limits in rows])
    lo, hi = C["x_step"] * np.floor(everything.min() / C["x_step"]), C["x_step"] * np.ceil(everything.max() / C["x_step"])
    y_positions = np.arange(len(rows))[::-1]
    column = dict(xytext=(pt(C["value_column_mm"]), 0), textcoords="offset points", ha="right", fontsize=FS, annotation_clip=False)
    for y, (_, value, limits) in zip(y_positions, rows):
        ax.plot([lo, value], [y, y], color=T["year_line"]["color"], lw=T["year_line"]["lw"], zorder=1)
        if limits is not None:
            h_interval(ax, limits, y, zorder=2)
        ax.plot([value], [y], zorder=3, **(observed if limits is None else modeled))
        ax.annotate(f"{value:.1f}", (1.0, y), xycoords=("axes fraction", "data"), va="center", **column)
    ax.axvline(pwe, **ref_line(T["ref_line"]), zorder=1)
    ax.set_xlim(lo, hi)
    ax.set_ylim(-C["y_pad"], len(rows) - 1 + C["y_pad"])
    ax.annotate("Estimate", (1.0, 1.0), xycoords="axes fraction", va="bottom", **column)
    ax.set_yticks(y_positions)
    ax.set_yticklabels([label for label, _, _ in rows])
    no_y_axis(ax)
    ax.set_xlabel(NO2_LABEL)
    top_legend(fig, [Line2D([], [], label="Station observations", **observed), Line2D([], [], label="Modeled surface", **modeled),
                     interval_handle("95% interval (modeled surface)"), Line2D([], [], **ref_line(T["ref_line"]), label="PWE, 100 m")],
               handlelength=C["legend_handlelength"])
    save(fig, "fig6_6_indicator_ladder")


if __name__ == "__main__":
    draw()
