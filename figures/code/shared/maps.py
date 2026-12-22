"""Parts of the maps: frame with coordinates, raster, boundaries, base map with names, stations, legend, north arrow, scale bar.

All maps are in EPSG:32632. setup() stores two values on the axes that the other functions use: ax.extent (west, south, east,
north in meters) and ax.m_per_mm (meters on the ground per millimeter on the page). Drawing order (zorder): lines outside the study
area 1-1.5, raster 2, names outside 3, municipalities 5, rivers 6, roads 6.5-7, ring and outer boundary 9, stations 20, names of towns 25,
north arrow and scale bar 30, frame 40.
"""
import re

import matplotlib.patheffects as pe
import numpy as np
from matplotlib.collections import LineCollection
from matplotlib.lines import Line2D
from matplotlib.patches import ConnectionPatch, Patch, Polygon, Rectangle
from matplotlib.path import Path
from pyproj import Transformer
from shapely.geometry import Point, box
from shapely.ops import nearest_points

from . import data
from .style import CFG, FS, INK, PAPER, STUDY, TITLE_FS, TYPE_MARKERS, axes, dash, figure

M = CFG["map"]
OUTLINE, MUNICIPALITY = M["colors"]["outline"], M["colors"]["municipality"]


# ---------------------------------------------------------------- frame
def default_extent():
    (cx, cy), (w, h) = M["center"], M["size_mm"]
    hw, hh = w / 1000 * M["scale"] / 2, h / 1000 * M["scale"] / 2
    return cx - hw, cy - hh, cx + hw, cy + hh


def height_of(extent, width):
    """Height in mm of a map of this extent and width."""
    return width * (extent[3] - extent[1]) / (extent[2] - extent[0])


def set_extent(ax):
    ax.set_xlim(ax.extent[0], ax.extent[2])
    ax.set_ylim(ax.extent[1], ax.extent[3])


def setup(fig, x, y, width, extent, height=None):
    """Axes of a map; x, y (upper left corner) and width in mm."""
    ax = axes(fig, x, y, width, height or height_of(extent, width))
    ax.extent, ax.m_per_mm = extent, (extent[2] - extent[0]) / width
    set_extent(ax)
    ax.set_aspect("equal")
    ax.set_facecolor(PAPER)
    for s in ax.spines.values():
        s.set_visible(True)
        s.set(linewidth=M["frame_lw"], color=INK, zorder=40)
    return ax


def blank_axes(fig, x, y, w, h):
    """Axes without frame, for legends."""
    ax = axes(fig, x, y, w, h)
    ax.set_axis_off()
    return ax


def overview(extra_h=0.0):
    """Figure with one map of the whole area and a column for the legend. Returns figure, map axes, legend axes."""
    o, (w, h) = M["overview_mm"], M["size_mm"]
    fig = figure(o["top"] + h + o["bottom"] + extra_h)
    ax = setup(fig, o["left"], o["top"], w, default_extent(), h)
    return fig, ax, blank_axes(fig, o["left"] + w + o["legend_gap"], o["top"], o["legend_w"], h)


def degrees(value, hemisphere):
    minutes = int(round(abs(value) * 60))
    return f"{minutes // 60}°{minutes % 60:02d}′{hemisphere}"


def graticule(ax, lon_step, lat_step, sides=("bottom", "left"), skip=()):
    """Ticks and labels of longitude and latitude outside the frame; steps in minutes. skip = labels to leave out.

    The meridians and parallels are not parallel to the frame, so each tick is found where the line crosses that side.
    """
    to_lonlat = Transformer.from_crs(data.CRS, 4326, always_xy=True)
    to_xy = Transformer.from_crs(4326, data.CRS, always_xy=True)
    x0, y0, x1, y1 = ax.extent
    lon, lat = to_lonlat.transform([x0, x1, x0, x1], [y0, y0, y1, y1])
    dlon, dlat = lon_step / 60, lat_step / 60
    lons = np.arange(np.floor(min(lon) / dlon) * dlon, max(lon) + dlon, dlon)
    lats = np.arange(np.floor(min(lat) / dlat) * dlat, max(lat) + dlat, dlat)
    along_lat = np.linspace(min(lat) - 0.05, max(lat) + 0.05, 200)
    along_lon = np.linspace(min(lon) - 0.05, max(lon) + 0.05, 200)
    G = M["graticule"]
    tick, pad = G["tick_mm"] * ax.m_per_mm, G["pad_mm"] * ax.m_per_mm
    style = dict(fontsize=FS, color=INK, clip_on=False, zorder=41)
    ticks = []
    for value in lons:
        xs, ys = to_xy.transform(np.full_like(along_lat, value), along_lat)
        x, label = float(np.interp(y0, ys, xs)), degrees(value, "E")
        if "bottom" in sides and x0 + 1 < x < x1 - 1 and label not in skip:
            ticks.append([(x, y0), (x, y0 - tick)])
            ax.text(x, y0 - (tick + pad), label, ha="center", va="top", **style)
    for value in lats:
        xs, ys = to_xy.transform(along_lon, np.full_like(along_lon, value))
        for side, x, sign in (("left", x0, -1), ("right", x1, 1)):
            y = float(np.interp(x, xs, ys))
            if side in sides and y0 + 1 < y < y1 - 1:
                ticks.append([(x, y), (x + sign * tick, y)])
                ax.text(x + sign * (tick + pad), y, degrees(value, "N"), rotation=90, va="center", ha="right" if sign < 0 else "left", **style)
    ax.add_collection(LineCollection(ticks, colors=INK, linewidths=G["lw"], clip_on=False, zorder=41))
    ax.set_xticks([])
    ax.set_yticks([])


def bold_letter(text):
    """'(a) Winter' with the part in parentheses in bold."""
    letter, rest = re.match(r"\((\w+)\)(.*)", text, flags=re.S).groups()
    return f"$\\mathbf{{({letter})}}$" + rest


def title(ax, text):
    ax.text(ax.extent[0], ax.extent[3] + M["title_dy_mm"] * ax.m_per_mm, bold_letter(text), ha="left", va="bottom", fontsize=TITLE_FS,
            clip_on=False, zorder=41)


# ---------------------------------------------------------------- raster and lines
def clip_to(ax, artist, geometry):
    """Show only the part of an artist inside a polygon."""
    vertices, codes = [], []
    for polygon in getattr(geometry, "geoms", [geometry]):
        for ring in [polygon.exterior, *polygon.interiors]:
            xy = np.asarray(ring.coords)
            vertices.extend(xy.tolist())
            codes.extend([Path.MOVETO] + [Path.LINETO] * (len(xy) - 2) + [Path.CLOSEPOLY])
    artist.set_clip_path(Path(vertices, codes), ax.transData)


def raster(ax, array, cmap, norm, clip=None, extent=data.GRID_EXTENT):
    """Array on the study grid, cut at the boundary of the study area (or of the geometry clip)."""
    image = ax.imshow(array, extent=extent, cmap=cmap, norm=norm, interpolation="nearest", zorder=2, origin="upper")
    set_extent(ax)
    clip_to(ax, image, data.study_area() if clip is None else clip)
    return image


def lines(ax, geometries, **style):
    """Lines, or outlines of polygons."""
    parts = []
    for g in geometries:
        for q in getattr(g, "geoms", [g]):
            if q.is_empty:
                continue
            if q.geom_type == "Polygon":
                parts += [np.asarray(ring.coords) for ring in [q.exterior, *q.interiors]]
            else:
                parts.append(np.asarray(q.coords))
    ax.add_collection(LineCollection(parts, **style))


def municipality_lines(ax, lw=M["municipality_lw"]):
    lines(ax, data.municipalities().boundary, colors=MUNICIPALITY, linewidths=lw, zorder=5)


def outline(ax, lw=M["outline_lw"]):
    """Boundary of the Metropolitan City."""
    lines(ax, [data.study_area()], colors=OUTLINE, linewidths=lw, zorder=9, capstyle="round")


def ring_lines(ax, lw=M["ring_lw"]):
    """Outer limits of the urban core and of the first ring: dashed on a white line."""
    limits = [g.boundary for g in data.ring_limits().values()]
    R = M["ring"]
    lines(ax, limits, colors=PAPER, linewidths=lw + R["halo_extra"], zorder=8.9)
    lines(ax, limits, colors=R["color"], linewidths=lw, linestyles=[dash(R["dash"])], zorder=9)


def frame_box(ax, extent, lw):
    """Blue rectangle that shows the extent of another map."""
    ax.add_patch(Rectangle(extent[:2], extent[2] - extent[0], extent[3] - extent[1], fc="none", ec=CFG["blue"], lw=lw, zorder=12))


def zoom_leaders(ax, detail, lw):
    """Lines from the right corners of the blue rectangle to the left corners of the detail map."""
    e = detail.extent
    for y in (e[3], e[1]):
        ax.figure.add_artist(ConnectionPatch(xyA=(e[2], y), coordsA=ax.transData, xyB=(e[0], y), coordsB=detail.transData, color=CFG["blue"],
                                             lw=lw, zorder=3))


def basemap_lines(ax, outside=True, motorways=True, main_roads=False):
    """Rivers and roads; outside = provinces and motorways outside the study area."""
    if outside:
        P, O = M["province"], M["motorway_outside"]
        lines(ax, data.basemap("province_lines").geometry, colors=P["color"], linewidths=P["lw"], zorder=1)
        lines(ax, data.basemap("motorways_outside").geometry, colors=O["color"], linewidths=O["lw"], zorder=1.5, capstyle="round")
    todo = [("river", data.basemap("rivers").geometry, 6)]
    if main_roads or motorways:
        roads = data.main_roads()
        is_motorway = roads["highway"] == "motorway"
    if main_roads:
        todo.append(("main_road", roads[~is_motorway].geometry, 6.5))
    if motorways:
        todo.append(("motorway", roads[is_motorway].geometry, 7))
    for key, geometries, z in todo:
        S = M[key]
        ends = dict(capstyle="round", joinstyle="round")
        lines(ax, geometries, colors=PAPER, linewidths=S["lw"] + S["casing"], zorder=z - 0.05, **ends)      # white line below
        lines(ax, geometries, colors=S["color"], linewidths=S["lw"], zorder=z, **ends)


# ---------------------------------------------------------------- names
def halo(width):
    return [pe.withStroke(linewidth=width, foreground=PAPER)]


def _text_box(ax, text):
    """Rectangle of a drawn text in map coordinates."""
    ax.figure.canvas.draw()
    b = text.get_window_extent(ax.figure.canvas.get_renderer()).transformed(ax.transData.inverted())
    return box(b.x0, b.y0, b.x1, b.y1)


def _leader(ax, text, target, spec):
    """Short line from a name to its place, unless the name covers the place."""
    text_box, p = _text_box(ax, text), Point(target)
    if text_box.contains(p):
        return
    wider = text_box.buffer(spec["gap_mm"] * ax.m_per_mm, join_style=2)
    q = nearest_points((text_box if wider.contains(p) else wider).exterior, p)[0]
    ax.plot([q.x, p.x], [q.y, p.y], color=INK, lw=spec["lw"], zorder=text.get_zorder() - 0.5, solid_capstyle="round",
            path_effects=halo(spec["lw"] + M["leader_halo"]))


def outside_names(ax, positions=None, provinces=True, rivers=True, exclave_halo=False):
    """Names of the provinces, the rivers and the exclave. positions = {name: [x, y, alignment, other text]} changes some of
    them; the last item may be omitted."""
    positions = positions or {}
    names = []
    if provinces:
        names += [(p, dict(color=M["province"]["label_color"], rotation=p.get("rot", 0))) for p in M["province_labels"]]
    if rivers:
        names += [(r, dict(color=M["river"]["label_color"], rotation=r["rot"], rotation_mode="anchor", style="italic",
                           path_effects=halo(M["label_halo"]))) for r in M["river_labels"]]
    for spec, style in names:
        _outside_name(ax, spec, positions.get(spec["name"]), style)
    text = _outside_name(ax, M["exclave_label"], positions.get("exclave"),
                         dict(color=INK, path_effects=halo(M["label_halo"]) if exclave_halo else None))
    L, m = M["exclave_leader"], data.municipalities().set_index("name").geometry
    inside = m[STUDY["study_area"]["exclave"]].buffer(-L["inset_m"])
    target = nearest_points(inside, _text_box(ax, text))[0]
    _leader(ax, text, (target.x, target.y), L)


def _outside_name(ax, spec, position, style):
    x, y, ha, text = (*(position or [*spec["xy"], "center"]), spec["name"])[:4]
    return ax.text(x, y, text.replace("|", "\n"), ha=ha, va="center", fontsize=FS, linespacing=1.0, zorder=3, **style)


def town_names(ax, offsets=None, anchors=None):
    """Names of the towns; offsets (mm) and anchors (map coordinates) change the values of figures.yml."""
    m = data.municipalities().set_index("name").geometry
    for t in M["towns"]:
        label = t["label"]
        x, y = (anchors or {}).get(label, t["anchor"] if t["anchor"] != "rep" else m[t["municipality"]].representative_point().coords[0])
        dx, dy = (offsets or {}).get(label, t.get("offset_mm", (0, 0)))
        text = ax.text(x + dx * ax.m_per_mm, y + dy * ax.m_per_mm, label, ha="center", va="center", fontsize=FS, color=INK,
                       fontweight="bold" if t.get("bold") else "normal", zorder=25, path_effects=halo(M["label_halo"]))
        if dx or dy:
            _leader(ax, text, (x, y), M["town_leader"])


# ---------------------------------------------------------------- stations
def stations(ax, size_mm, lw, small_mm, small_lw, small_halo, colors=None, only=None):
    """Symbols of the stations at their coordinates, white or filled with colors[sensor_id].

    The two stations in Milan that are less than 1 km apart have smaller symbols with a thinner outline. only = numbers of the
    sensors to draw.
    """
    S = M["station_symbol"]
    for s in data.stations().itertuples():
        if only is not None and s.sensor_id not in only:
            continue
        diameter, edge, white = (small_mm, small_lw, small_halo) if s.sensor_id in M["close_stations"] else (size_mm, lw, S["halo_extra"])
        triangle = s.station_type == "traffic"
        area = (diameter * 72 / 25.4 * (S["triangle_scale"] if triangle else 1.0)) ** 2 * (S["triangle_area"] if triangle else S["circle_area"])
        fill = PAPER if colors is None else colors[s.sensor_id]
        ax.scatter(s.x, s.y, marker=TYPE_MARKERS[s.station_type], s=area, fc=PAPER, ec=PAPER, lw=edge + white, zorder=19.9)
        ax.scatter(s.x, s.y, marker=TYPE_MARKERS[s.station_type], s=area, fc=fill, ec=INK, lw=edge, zorder=20)


def station_colors(cmap, norm):
    """Color of the observed four-year mean of each station."""
    return {sensor: cmap(norm(v)) for sensor, v in data.station_means().items()}


def station_handles(size=M["legend_station"]["size"], edge_lw=M["legend_station"]["edge_lw"], fill=PAPER, note=""):
    extra = M["legend_station"]["traffic_extra"]
    return [Line2D([], [], marker=TYPE_MARKERS[t], ls="", mfc=fill, mec="black", mew=edge_lw, ms=ms, label=f"{t.capitalize()} station{note}")
            for t, ms in (("traffic", size + extra), ("background", size))]


# ---------------------------------------------------------------- legend
def class_handles(colors, labels, reverse=True):
    """Boxes of the classes; reverse = highest class first."""
    e = M["patch_edge"]
    handles = [Patch(fc=c, ec=e["color"], lw=e["lw"], label=label) for c, label in zip(colors, labels)]
    return handles[::-1] if reverse else handles


def no2_handles():
    return class_handles(CFG["concentration"]["colors"], CFG["concentration"]["labels"])


def line_handle(label, color, lw):
    return Line2D([], [], color=color, lw=lw, label=label)


def ring_handle(lw=M["ring_lw"]):
    R = M["ring"]
    return Line2D([], [], color=R["color"], lw=lw, ls=dash(R["dash"]), label="Ring boundary",
                  path_effects=[pe.Stroke(linewidth=lw + R["halo_extra"], foreground=PAPER), pe.Normal()])


def boundary_handles(ring_lw=M["ring_lw"], municipality_lw=M["municipality_lw"]):
    return [line_handle("Metropolitan City", OUTLINE, M["outline_lw"]), ring_handle(ring_lw), line_handle("Municipality", MUNICIPALITY, municipality_lw)]


def basemap_handles(motorway=True, main_road=None):
    """main_road = label of the main roads, if they are drawn."""
    keys = [("motorway", "Motorway")] * motorway + [("main_road", main_road)] * bool(main_road) + [("river", "River")]
    return [line_handle(label, M[key]["color"], M[key]["lw"]) for key, label in keys]


def legend_block(ax, handles, heading=None, **kw):
    """One legend without frame; kw as in matplotlib."""
    L = M["legend"]
    opt = dict(fontsize=FS, title_fontsize=TITLE_FS, frameon=False, borderaxespad=0, borderpad=0, handlelength=L["handlelength"],
               handleheight=L["handleheight"], labelspacing=L["labelspacing"], handletextpad=L["handletextpad"], loc="upper left", alignment="left")
    legend = ax.legend(handles=handles, title=heading, **{**opt, **kw})
    ax.add_artist(legend)
    ax.legend_ = None                                        # keep it as an artist only, otherwise it is drawn twice
    return legend


def legend_column(ax, blocks, gap_mm=M["legend"]["block_gap_mm"], x=0.0):
    """Legends below each other; blocks = [(heading or None, handles, options)]."""
    fig, y = ax.figure, 1.0
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    height = ax.get_window_extent(renderer).height
    for heading, handles, kw in blocks:
        legend = legend_block(ax, handles, heading, bbox_to_anchor=(x, y), **kw)
        fig.canvas.draw()
        y -= (legend.get_window_extent(renderer).height + gap_mm / 25.4 * fig.dpi) / height


def legend_row(ax, handles, x, y, heading=None, **kw):
    """Entries side by side."""
    L = M["legend"]
    opt = dict(columnspacing=L["row_columnspacing"], handletextpad=L["row_handletextpad"], labelspacing=None)
    legend_block(ax, handles, heading, bbox_to_anchor=(x, y), ncol=len(handles), **{**opt, **kw})


# ---------------------------------------------------------------- north arrow and scale bar
def north(ax, x, y, h_mm=M["north"]["h_mm"]):
    """(x, y) = middle of the foot, in map coordinates."""
    N, k = M["north"], ax.m_per_mm
    h, hw = h_mm * k, N["half_width"] * h_mm * k
    for side, fill in ((-1, INK), (1, PAPER)):
        ax.add_patch(Polygon([[x, y + h], [x + side * hw, y], [x, y + N["notch"] * h]], closed=True, fc=fill, ec=INK, lw=N["lw"], zorder=30))
    ax.text(x, y + h + N["label_gap_mm"] * k, "N", ha="center", va="bottom", fontsize=FS, fontweight="bold", zorder=30)


def scalebar_box(ax, x, y, km):
    """White box behind a scale bar: (west, south, east, north)."""
    m, k = M["scalebar"]["mask_mm"], ax.m_per_mm
    west, south = x - m["left"] * k, y - m["below"] * k
    return west, south, west + (km[-1] - km[0]) * 1000 + m["extra_w"] * k, south + m["h"] * k


def scalebar(ax, x, y, km, white_box=False, clip=True):
    """(x, y) = zero of the bar, km = its labels."""
    B, k = M["scalebar"], ax.m_per_mm
    if white_box:
        w, s, e, n = scalebar_box(ax, x, y, km)
        ax.add_patch(Rectangle((w, s), e - w, n - s, fc=PAPER, ec="none", zorder=29))
    xs = [x + v * 1000.0 for v in km]
    parts = [[(xs[0], y), (xs[-1], y)]] + [[(q, y), (q, y + B["tick_mm"] * k)] for q in xs]
    ax.add_collection(LineCollection(parts, colors=INK, linewidths=B["lw"], zorder=30, capstyle="butt", clip_on=clip))
    y_text = y + (B["tick_mm"] + B["label_gap_mm"]) * k
    for q, v in zip(xs, km):
        ax.text(q, y_text, f"{v:g}", ha="center", va="bottom", fontsize=FS, zorder=30)
    digits = len(f"{km[-1]:g}")
    ax.text(xs[-1] + B["unit_gap_mm"] * k * (1 + B["unit_gap_per_digit"] * (digits - 1)), y_text, "km", ha="left", va="bottom", fontsize=FS, zorder=30)


def north_and_scale(ax):
    """At the usual place of the maps of the whole area."""
    north(ax, *M["north_xy"])
    scalebar(ax, *M["scalebar_xy"], M["scalebar_km"])
