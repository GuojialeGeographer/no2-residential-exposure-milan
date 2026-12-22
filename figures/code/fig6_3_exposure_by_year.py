"""Figure 6.3: (a) AM and PWE of the study area by year, (b) share of residents above 20 µg m-3.

Data: data/reference/tables/table_6_3_exposure_by_year.csv and data/reference/reference_values.csv.
"""
import numpy as np

from shared import data
from shared.charts import NO2_LABEL, T, dot_handle, grid, interval_handle, limit_name, panel_label, ref_line, v_interval, year_axis
from shared.style import CFG, INK, PAPER, UNIT, WIDTH, YEARS, axes, figure, save

C, L = CFG["fig6_3"], CFG["fig6_3"]["layout"]
LIMIT = 20


def draw():
    t = data.table("6_3_exposure_by_year").query("region == 'study_area'").set_index("year").loc[YEARS]
    share = [data.value(f"pop_share_above_{LIMIT}_year_{y}_study_area_pct") for y in YEARS]
    w, h = (WIDTH - L["left"] - L["gap"] - L["right"]) / 2, L["height"] - L["top"] - L["bottom"]
    fig = figure(L["height"])
    a = axes(fig, L["left"], L["top"], w, h)
    b = axes(fig, L["left"] + w + L["gap"], L["top"], w, h)
    m, lw = C["marker"], C["line_lw"]
    for c, fill in (("am", PAPER), ("pwe", INK)):
        x = [y + C["dx"][c] for y in YEARS]
        for xi, y in zip(x, YEARS):
            v_interval(a, (t.at[y, f"{c}_ci_lo"], t.at[y, f"{c}_ci_hi"]), xi, zorder=1)
        a.plot(x, t[c], color=INK, lw=lw, zorder=2)
        a.plot(x, t[c], ls="none", marker="o", ms=m["circle"], mfc=fill, mec=INK, mew=m["edge_lw"], zorder=3)
    a.axhline(LIMIT, **ref_line(T["threshold_line"]), zorder=1)
    limit_name(a, LIMIT, (1.0, LIMIT), C["limit_label_mm"], ("axes fraction", "data"), "right", "top")
    a.set_ylim(0, C["y_step"] * np.ceil(max(t["pwe"].max(), t["am_ci_hi"].max(), t["pwe_ci_hi"].max()) / C["y_step"]))
    a.set_ylabel(NO2_LABEL)

    b.plot(YEARS, share, color=INK, lw=lw, zorder=2)
    b.plot(YEARS, share, ls="none", marker="s", ms=m["square"], mfc=INK, mec=INK, mew=m["edge_lw"], zorder=3)
    lo, hi = C["share_ylim"]
    b.set_ylim(lo, hi + C["share_headroom"])                 # room for a symbol at 100 %
    b.set_yticks(np.arange(lo, hi + 1e-9, C["share_y_step"]))
    b.spines["left"].set_bounds(lo, hi)
    b.set_ylabel(f"Residents above {LIMIT} {UNIT} (%)")
    for ax, letter in ((a, "a"), (b, "b")):
        year_axis(ax, YEARS, C["x_pad"])
        grid(ax, "y")
        panel_label(ax, letter)
    a.legend(handles=[dot_handle(False, "Area mean (AM)", m["circle"], m["edge_lw"], line_lw=lw),
                      dot_handle(True, "Population-weighted exposure (PWE)", m["circle"], m["edge_lw"], line_lw=lw),
                      interval_handle("95% interval of each point")], loc="lower left", frameon=False, **C["legend"])
    save(fig, "fig6_3_exposure_by_year")


if __name__ == "__main__":
    draw()
