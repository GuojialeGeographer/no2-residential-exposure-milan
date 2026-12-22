"""Figure 5.4: modeled mean NO2 of the four seasons, 2022-2025.

Data: data/derived/no2_surfaces_100m.tif. The color scale has two more classes than the one of the other maps. Roads and rivers:
OpenStreetMap.
"""
from shared import data
from shared import maps as mp
from shared.charts import NO2_LABEL
from shared.style import CFG, WIDTH, classes, figure, save

C, L = CFG["fig5_4"], CFG["fig5_4"]["layout"]


def draw():
    cmap, norm = classes(C["colors"], C["breaks"])
    extent = mp.default_extent()
    w = (WIDTH - L["left"] - L["right"] - L["gap"]) / 2
    h = mp.height_of(extent, w)
    H = L["top"] + 2 * h + L["vgap"] + L["bottom"] + L["legend_h"]
    fig = figure(H)
    s = C["station_mm"]
    maps = [mp.setup(fig, L["left"] + (i % 2) * (w + L["gap"]), L["top"] + (i // 2) * (h + L["vgap"]), w, extent) for i in range(4)]
    for ax, (season, title) in zip(maps, C["titles"].items()):
        mp.raster(ax, data.surface(season), cmap, norm)
        mp.basemap_lines(ax)
        mp.municipality_lines(ax, C["municipality_lw"])
        mp.outline(ax)
        mp.ring_lines(ax, C["ring_lw"])
        mp.outside_names(ax, C["label_positions"], exclave_halo=True)
        mp.town_names(ax, C["town_offsets_mm"])
        mp.stations(ax, s["size"], s["lw"], s["small"], s["small_lw"], s["small_halo"])
        mp.graticule(ax, 15, 10)
        mp.title(ax, title)
        mp.north(ax, *C["north"]["xy"], h_mm=C["north"]["h_mm"])
    mp.scalebar(maps[0], *CFG["map"]["scalebar_xy"], CFG["map"]["scalebar_km"])

    legend, g = mp.blank_axes(fig, 0, H - L["legend_h"], WIDTH, L["legend_h"]), C["legend"]
    mp.legend_row(legend, mp.class_handles(C["colors"], C["labels"], reverse=False), g["x"], g["rows_y"][0], heading=NO2_LABEL,
                  handlelength=g["handlelength"], columnspacing=g["columnspacing"][0])
    mp.legend_row(legend, mp.station_handles(C["legend_station_size"], s["lw"], note=" (location only)"), g["x"], g["rows_y"][1],
                  columnspacing=g["columnspacing"][1])
    mp.legend_row(legend, mp.boundary_handles(C["ring_lw"], C["municipality_lw"]) + mp.basemap_handles(), g["x"], g["rows_y"][2],
                  columnspacing=g["columnspacing"][1])
    save(fig, "fig5_4_winter_summer")


if __name__ == "__main__":
    draw()
