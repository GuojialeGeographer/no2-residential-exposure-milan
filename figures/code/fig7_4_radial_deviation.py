"""Figure 7.4: modeled four-year mean NO2 minus a reference that depends only on the distance to the city center.

Data: data/derived/no2_surfaces_100m.tif. The reference is computed here as in notebook 06: mean of each 1 km band, made
non-increasing with distance, interpolated between the bands. Industrial and commercial land: DUSAF 7.0, Regione Lombardia.
Roads and rivers: OpenStreetMap.
"""
import geopandas as gpd
import numpy as np
from matplotlib.legend_handler import HandlerTuple
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from pyproj import Transformer
from scipy import ndimage
from scipy.interpolate import PchipInterpolator
from sklearn.isotonic import IsotonicRegression

from shared import data
from shared import maps as mp
from shared.charts import NO2_LABEL
from shared.style import CFG, FS, PAPER, STUDY, UNIT, WIDTH, axes, classes, pt, save

C, L = CFG["fig7_4"], CFG["fig7_4"]["layout"]


def radial_profile(no2):
    """Distance (km), mean and reference of each band, and the deviation from the reference as a grid."""
    row, col = np.nonzero(np.isfinite(no2))
    px = (data.municipality_10m() > 0).reshape(data.SHAPE_100M[0], 10, data.SHAPE_100M[1], 10).sum(axis=(1, 3))[row, col]
    center = STUDY["study_area"]["city_center"]
    cx, cy = Transformer.from_crs(4326, data.CRS, always_xy=True).transform(center["lon"], center["lat"])
    distance = np.hypot(data.GRID["xmin"] + (col + 0.5) * 100 - cx, data.GRID["ymax"] - (row + 0.5) * 100 - cy)
    band = (distance // STUDY["radial"]["band_width_m"]).astype(int)
    weight = np.bincount(band, px)
    band_distance = np.bincount(band, px * distance) / weight
    band_mean = np.bincount(band, px * no2[row, col]) / weight
    smooth = IsotonicRegression(increasing=False).fit(band_distance, band_mean, sample_weight=weight).predict(band_distance)
    reference = PchipInterpolator(band_distance, smooth)(np.clip(distance, band_distance[0], band_distance[-1]))
    of_band = np.bincount(band, px * reference) / weight     # area mean of the reference, as the points are area means
    return band_distance / 1000, band_mean, of_band, data.to_grid(no2[row, col] - reference, row, col)


def sign_positions(deviation, clearance_m):
    """'+' and '−' in the largest groups of touching cells with a large deviation: the cell farthest from the edge of the
    group, at least clearance_m from the edge of the study area."""
    S = C["signs"]
    inside = ndimage.distance_transform_edt(np.isfinite(deviation)) * 100
    for sign, large in (("+", deviation >= S["threshold"]), ("−", deviation <= -S["threshold"])):
        group, n = ndimage.label(large, structure=np.ones((3, 3)))
        size = ndimage.sum(large, group, index=np.arange(1, n + 1))
        for k in [k for k in np.argsort(-size) if size[k] >= S["min_cells"]][:S["n"]]:
            depth = np.where(inside >= clearance_m, ndimage.distance_transform_edt(group == k + 1), 0.0)
            r, c = np.unravel_index(np.argmax(depth), depth.shape)
            yield sign, data.GRID["xmin"] + (c + 0.5) * 100, data.GRID["ymax"] - (r + 0.5) * 100


def profile_chart(fig, legend_ax, distance, mean, reference):
    """Small chart below the legend."""
    P, Q = C["profile"], C["profile"]["layout"]
    height = fig.get_size_inches()[1] * 25.4
    p = legend_ax.get_position()
    x = p.x0 * WIDTH + Q["dx"]
    ax = axes(fig, x, (1 - p.y0) * height - Q["bottom_up"], WIDTH - x - Q["right"], Q["height"])
    points, = ax.plot(distance, mean, ls="", marker="o", ms=P["marker"], mfc=PAPER, mec=C["ink"], mew=P["marker_edge"], zorder=3,
                      label="1 km band\narea mean\n(modeled)")
    line, = ax.plot(distance, reference, color=P["line_color"], lw=P["line_lw"], zorder=2, label="Radial\nreference")
    ax.set_xlim(0, P["xlim_km"])
    ax.set_ylim(P["y_step"] * np.floor(mean.min() / P["y_step"]), P["y_step"] * np.ceil(mean.max() / P["y_step"]))
    ax.set_xticks(np.arange(0, P["xlim_km"] + 1, P["x_step"]))
    ax.set_xlabel("Distance to center (km)", labelpad=1.5)
    ax.set_ylabel(NO2_LABEL, labelpad=1.5)
    fig.legend(handles=[points, line], loc="upper left", bbox_to_anchor=(P["legend_xy"][0] / WIDTH, 1 - P["legend_xy"][1] / height),
               bbox_transform=fig.transFigure, fontsize=FS, frameon=False, handlelength=1.4, borderaxespad=0, labelspacing=0.25, handletextpad=0.4)


def draw():
    distance, mean, reference, deviation = radial_profile(data.surface("four_year"))
    ink, S = C["ink"], C["signs"]
    fig, ax, legend = mp.overview(extra_h=L["extra_h"])
    mp.raster(ax, deviation, *classes(C["colors"], C["breaks"]))
    roads = data.main_roads_near(data.study_area()).clip(data.study_area())
    for kind, lw in C["road_lw"].items():
        mp.lines(ax, roads.loc[roads["highway"] == kind].geometry, colors=ink, linewidths=lw, zorder=6)
    sites = gpd.read_parquet(data.DERIVED / "landuse" / "industrial_sites.parquet")      # at least 2 ha each
    mp.lines(ax, sites.geometry, colors=C["industry"]["color"], linewidths=C["industry"]["lw"], zorder=7)
    mp.basemap_lines(ax, motorways=False)
    mp.municipality_lines(ax, C["municipality_lw"])
    mp.outline(ax)
    mp.ring_lines(ax, C["ring_lw"])
    mp.outside_names(ax)
    mp.town_names(ax, anchors=C["town_anchors"])
    clearance_mm = S["badge_mm"] / 2 + (S["badge_lw"] + mp.M["outline_lw"]) / 2 * 25.4 / 72 + S["outline_gap_mm"]
    for sign, x, y in sign_positions(deviation, clearance_mm * ax.m_per_mm):
        ax.scatter(x, y, s=(S["badge_mm"] * 72 / 25.4) ** 2, marker="o", fc="white", ec=ink, lw=S["badge_lw"], zorder=30)
        ax.text(x, y, sign, ha="center", va="center_baseline", fontsize=S["font_pt"], fontweight="bold", color=ink, zorder=31)
    mp.graticule(ax, 15, 10)
    mp.north_and_scale(ax)

    spacing, length = C["legend_labelspacing"], dict(handlelength=C["legend_handlelength"])
    badge = Line2D([], [], ls="", marker="o", mfc="white", mec=ink, mew=S["badge_lw"], ms=pt(S["badge_mm"]))
    signs = [(badge, Line2D([], [], ls="", marker=f"${sign}$", color=ink, ms=S["legend_size"])) for sign in "+−"]
    lines = [mp.line_handle("Motorways, trunk roads\nand primary roads", ink, C["road_lw"]["motorway"]),
             Patch(fc="none", ec=C["industry"]["color"], lw=C["industry"]["lw"], label="Industrial and\ncommercial land"),
             *mp.boundary_handles(C["ring_lw"], C["municipality_lw"]), *mp.basemap_handles(motorway=False)]
    mp.legend_column(legend, [(f"Modeled − radial\nreference ({UNIT})", mp.class_handles(C["colors"], C["labels"]), dict(labelspacing=spacing["classes"])),
                              (None, signs, dict(labels=[f"Large area ≥ {S['threshold']}", f"Large area ≤ −{S['threshold']}"],
                                                 labelspacing=spacing["signs"], handler_map={tuple: HandlerTuple(ndivide=1)}, **length)),
                              (None, lines, dict(labelspacing=spacing["lines"], **length))], gap_mm=L["legend_gap"])
    profile_chart(fig, legend, distance, mean, reference)
    save(fig, "fig7_4_radial_deviation")


if __name__ == "__main__":
    draw()
