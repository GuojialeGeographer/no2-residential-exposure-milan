"""Figure 6.5: PWE inside the city of Milan: (a) position of the city, (b) the nine Municipi, (c) bands of 1 km around the Duomo.

Data: data/reference/tables/table_A_1_municipalities.csv and table_A_5_municipi_exposure.csv, bands from
data/reference/reference_values.csv. Boundaries of the Municipi: Comune di Milano. Roads and rivers: OpenStreetMap.
"""
import geopandas as gpd
import numpy as np
import pandas as pd
from matplotlib.patches import Patch

from fig6_4_municipal_pwe import municipal_pwe
from shared import data
from shared import maps as mp
from shared.charts import NO2_LABEL, dot_handle, grid, panel_label
from shared.style import CFG, FS, INK, PAPER, UNIT, WIDTH, YEARS, axes, figure, no2_classes, save

C, L = CFG["fig6_5"], CFG["fig6_5"]["layout"]


def position_map(fig, x, y, width):
    """(a) PWE of all municipalities; black line = city of Milan, blue = extent of (b)."""
    O = C["overview"]
    ax = mp.setup(fig, x, y, width, O["extent"])
    m, (cmap, norm) = municipal_pwe(), no2_classes()
    m.plot(ax=ax, color=[cmap(norm(v)) for v in m["pwe"]], ec=mp.MUNICIPALITY, lw=O["municipality_lw"], zorder=2)
    mp.outline(ax, O["outline_lw"])
    mp.lines(ax, m[m["ring"] == "urban_core"].boundary, colors=INK, linewidths=O["milan_lw"], zorder=10, joinstyle="round")
    mp.frame_box(ax, C["extent"], O["box_lw"])
    mp.set_extent(ax)
    mp.outside_names(ax, O["label_positions"], provinces=False, rivers=False)
    mp.graticule(ax, 15, 15, skip=[O["drop_longitude"]])
    mp.north(ax, *O["north"]["xy"], h_mm=O["north"]["h_mm"])
    mp.scalebar(ax, *O["scalebar"]["xy"], O["scalebar"]["km"])
    mp.title(ax, "(a) Metropolitan City")
    return ax


def municipi_map(fig, x, y, width):
    """(b) number and PWE of the nine Municipi."""
    ax = mp.setup(fig, x, y, width, C["extent"])
    t = data.table("A_5_municipi_exposure")[["municipio", "pwe"]]
    t = t[pd.to_numeric(t["municipio"], errors="coerce").notna()].astype({"municipio": int})
    m = gpd.read_file(data.DERIVED / "study_area" / "municipi.gpkg").merge(t, on="municipio", validate="one_to_one")
    cmap, norm = no2_classes()
    m.plot(ax=ax, color=[cmap(norm(v)) for v in m["pwe"]], ec="none", zorder=2)
    others = data.municipalities().query("ring != 'urban_core'")
    mp.lines(ax, others.boundary, colors=mp.MUNICIPALITY, linewidths=C["neighbor_lw"], zorder=5)
    mp.basemap_lines(ax, outside=False)
    mp.lines(ax, m.boundary, colors=INK, linewidths=C["municipio_lw"], zorder=8, joinstyle="round")
    mp.set_extent(ax)
    for r in m.itertuples():
        center, style = r.geometry.centroid, dict(ha="center", va="center", color=INK, zorder=25)
        ax.text(center.x, center.y, str(r.municipio), fontsize=C["number"]["pt"], fontweight="bold", path_effects=mp.halo(C["number"]["halo"]), **style)
        ax.text(center.x, center.y - C["value"]["dy_mm"] * ax.m_per_mm, f"{r.pwe:.1f}", fontsize=C["value"]["pt"],
                path_effects=mp.halo(C["value"]["halo"]), **style)
    mp.graticule(ax, 5, 5, sides=("bottom", "right"))
    mp.north(ax, *C["north_xy"])
    mp.scalebar(ax, *C["scalebar"]["xy"], C["scalebar"]["km"], white_box=True)
    mp.title(ax, "(b) Municipi of the City of Milan")
    return ax


def band_chart(fig, x, y, width):
    """(c) AM and PWE (left axis) and share of the residents of Milan (right axis) by distance to the Duomo."""
    B = C["bands"]
    n = 12
    am, pwe, residents = (np.array([data.value(f"milan_band{k}_{q}") for k in range(n)]) for q in ("am", "pwe", "population"))
    center = np.arange(n) + 0.5
    ax = axes(fig, x, y, width, B["layout"]["height"])
    right = ax.twinx()
    right.bar(center, 100 * residents / residents.sum(), width=B["bar_width_km"], color=B["bar_color"], ec="none", zorder=1)
    right.set_ylim(B["share_ticks"][0], B["share_ticks"][-1])
    right.set_yticks(B["share_ticks"])
    right.set_ylabel("Share of Milan residents (%)")
    ax.set_zorder(right.get_zorder() + 1)                    # points in front of the bars
    ax.patch.set_visible(False)
    dx, dashed = B["point_dx_mm"] * n / width, (0, (3, 2))
    dot = dict(ls="none", marker="o", ms=B["marker"], mec=INK, mew=B["edge_lw"], zorder=3)
    for xs, values, fill, ls in ((center - dx, am, PAPER, dashed), (center + dx, pwe, INK, "-")):
        ax.plot(xs, values, color=INK, lw=0.6, ls=ls, zorder=2)
        ax.plot(xs, values, mfc=fill, **dot)
    ax.set_ylim(B["conc_lim"])
    ax.set_yticks(B["conc_ticks"])
    ax.set_xlim(0, n)
    ax.set_xticks(range(0, n + 1, 2))
    ax.set_xlabel("Distance to the city center (Duomo), 1 km bands (km)")
    ax.set_ylabel(NO2_LABEL)
    grid(ax, "y")
    am_handle = dot_handle(False, "AM (area mean)", B["marker"], B["edge_lw"], line_lw=0.6)
    am_handle.set_linestyle(dashed)
    ax.legend(handles=[dot_handle(True, "PWE (population-weighted exposure)", B["marker"], B["edge_lw"], line_lw=0.6), am_handle,
                       Patch(fc=B["bar_color"], ec="none", label="Residents in band (right axis)")],
              loc="lower left", bbox_to_anchor=(0.0, 1.0), ncol=3, frameon=False, borderaxespad=0.2, handlelength=1.8, columnspacing=1.6)
    panel_label(ax, "c")


def draw():
    O, P = C["overview"], C["bands"]["layout"]
    x_b = L["left"] + L["a_w"] + L["gap_ab"]
    w_b = WIDTH - x_b - L["right"]
    h_a, h_b = mp.height_of(O["extent"], L["a_w"]), mp.height_of(C["extent"], w_b)
    y_legend = L["top"] + h_b + L["band_dy"]
    y_c = y_legend + L["band_h"] + L["band_gap"] + P["legend_top"]
    fig = figure(y_c + P["height"] + P["bottom"])
    a = position_map(fig, L["left"], L["top"], L["a_w"])
    b = municipi_map(fig, x_b, L["top"], w_b)
    mp.zoom_leaders(a, b, C["leader_lw"])

    y = L["top"] + h_a + L["legend_dy"]
    mp.legend_column(mp.blank_axes(fig, L["left"], y, L["legend_w"], L["top"] + h_b - y),
                     [(f"PWE, (a) and (b),\n{YEARS[0]}–{YEARS[-1]} ({UNIT})", mp.no2_handles(), dict(labelspacing=C["legend_labelspacing"]))])
    lines = mp.blank_axes(fig, L["left"], y_legend, WIDTH - L["left"] - L["right"], L["band_h"])
    lines.legend(handles=[mp.line_handle("Metropolitan City, (a)", mp.OUTLINE, O["outline_lw"]), mp.line_handle("City of Milan, (a)", INK, O["milan_lw"]),
                          mp.line_handle("Extent of (b)", CFG["blue"], O["box_lw"]), mp.line_handle("Municipio, (b)", INK, C["municipio_lw"]),
                          mp.line_handle("Other municipality", mp.MUNICIPALITY, C["neighbor_lw"]), *mp.basemap_handles()],
                 loc="upper left", bbox_to_anchor=(0, 1), ncol=4, frameon=False, borderaxespad=0, handlelength=1.8, columnspacing=1.4, labelspacing=0.35)
    lines.text(0, 0, "In (b): $\\mathbf{1}$–$\\mathbf{9}$ are the official Municipio numbers (Comune di Milano); the value below each number is the "
               "Municipio PWE.", transform=lines.transAxes, ha="left", va="bottom", fontsize=FS)
    band_chart(fig, P["left"], y_c, WIDTH - P["left"] - P["right"])
    save(fig, "fig6_5_milan_internal")


if __name__ == "__main__":
    draw()
