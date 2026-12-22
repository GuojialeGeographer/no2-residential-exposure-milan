"""Figure 5.2: modeled four-year mean NO2, (a) Metropolitan City, (b) city of Milan and surroundings.

Data: data/derived/no2_surfaces_100m.tif; the stations are filled with the color of their observed mean. Roads and rivers:
OpenStreetMap.
"""
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

from shared import data
from shared import maps as mp
from shared.charts import NO2_LABEL
from shared.style import CFG, TYPE_MARKERS, WIDTH, figure, no2_classes, save

C, L = CFG["fig5_2"], CFG["fig5_2"]["layout"]


def draw():
    no2, (cmap, norm) = data.surface("four_year"), no2_classes()
    colors = mp.station_colors(cmap, norm)
    pad, core = C["zoom_pad_m"], data.ring_limits()["core"].bounds
    zoom = (core[0] - pad["w"], core[1] - pad["s"], core[2] + pad["e"], core[3] + pad["n"])
    x_b = L["left"] + L["main_w"] + L["zoom_gap"]
    w_b = WIDTH - x_b - L["right"]
    h_a, h_b = mp.height_of(mp.default_extent(), L["main_w"]), mp.height_of(zoom, w_b)
    H = L["top"] + max(h_a, h_b) + L["bottom"]
    fig = figure(H)
    a = mp.setup(fig, L["left"], L["top"], L["main_w"], mp.default_extent())
    b = mp.setup(fig, x_b, L["top"], w_b, zoom)
    s, lw = C["station_mm"], CFG["map"]["station_lw"]
    for ax, size in ((a, "main"), (b, "zoom")):
        mp.raster(ax, no2, cmap, norm)
        mp.basemap_lines(ax, main_roads=ax is b)
        mp.municipality_lines(ax)
        mp.outline(ax)
        mp.ring_lines(ax)
        mp.stations(ax, s[size], lw, s[f"{size}_small"], s["small_lw"], s["small_halo"], colors)
    mp.frame_box(a, zoom, C["zoom_box_lw"])
    mp.zoom_leaders(a, b, C["zoom_leader_lw"])
    mp.outside_names(a, C["label_positions"])
    mp.town_names(a)
    mp.graticule(a, 10, 10)
    mp.graticule(b, 5, 5)
    mp.north_and_scale(a)
    bar = C["zoom_scalebar"]
    mp.scalebar(b, zoom[2] - bar["dx_mm"] * b.m_per_mm, zoom[1] - bar["below_mm"] * b.m_per_mm, bar["km"], clip=False)
    mp.title(a, C["titles"]["main"])
    mp.title(b, C["titles"]["zoom"])

    y = L["top"] + h_b + L["legend_top_gap"]
    legend = mp.blank_axes(fig, x_b, y, w_b, H - y - L["legend_bottom"])
    spacing, g = dict(labelspacing=C["legend_labelspacing"]), C["legend_station"]
    mp.legend_column(legend, [(NO2_LABEL, mp.no2_handles(), spacing)])
    station_types = [Line2D([], [], marker=TYPE_MARKERS[t], ls="", mfc=g["fill"], mec="black", mew=lw, ms=g[t], label=f"{t.capitalize()} station")
                     for t in ("traffic", "background")]
    extent_of_b = Patch(fc="none", ec=CFG["blue"], lw=C["zoom_box_lw"], label="Extent of (b)")
    mp.legend_column(legend, [(None, station_types, spacing),
                              (None, mp.boundary_handles() + mp.basemap_handles(main_road="Main road, (b)") + [extent_of_b],
                               dict(**spacing, handlelength=C["legend_handlelength"]))], gap_mm=L["legend_block_gap"], x=L["legend_col2_x"])
    save(fig, "fig5_2_mean_surface")


if __name__ == "__main__":
    draw()
