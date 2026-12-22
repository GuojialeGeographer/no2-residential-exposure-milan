"""Plot style and map drawing used by the figures. Nothing here changes a number."""
from functools import lru_cache

import geopandas as gpd
import matplotlib as mpl
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
import numpy as np
from matplotlib import font_manager
from matplotlib.collections import LineCollection
from matplotlib.colors import BoundaryNorm, ListedColormap
from matplotlib.lines import Line2D
from matplotlib.patches import ConnectionPatch, Patch, PathPatch, Polygon, Rectangle
from matplotlib.path import Path
from pyproj import Transformer

from .common import CRS, DERIVED, FIGURES, G

MM = 1 / 25.4
UNIT = "µg m$^{-3}$"
FULL_EXTENT = (474480, 4998470, 545520, 5057030)          # map frame of the study area (xmin, ymin, xmax, ymax)
GRID_EXTENT = (G["xmin"], G["xmax"], G["ymin"], G["ymax"])          # for imshow

TYPE_COLOR = {"traffic": "#D55E00", "background": "#0072B2"}
TYPE_MARKER = {"traffic": "^", "background": "o"}
RINGS = ["urban_core", "first_ring", "outer_ring"]
REGIONS = ["study_area", *RINGS]
REGION_LABEL = {"study_area": "Study area", "urban_core": "Urban core", "first_ring": "First ring", "outer_ring": "Outer ring"}
REGION_COLOR = {"study_area": "#1a1a1a", "urban_core": "#E69F00", "first_ring": "#CC79A7", "outer_ring": "#56B4E9"}
REGION_DASH = {"study_area": "-", "urban_core": "-", "first_ring": (0, (4, 1.6)), "outer_ring": (0, (4, 1.3, 1, 1.3))}
REGION_MARKER = {"study_area": "o", "urban_core": "o", "first_ring": "s", "outer_ring": "^"}
COMPONENT_COLOR = {"b1": "#08519C", "b2": "#6BAED6", "w": "#B35806"}
COMPONENT_LABEL = {"b1": "Between rings", "b2": "Between municipalities, same ring", "w": "Within municipalities"}
NO2_BREAKS = [15, 20, 25, 30, 35, 40]
NO2_COLORS = ["#ffffd4", "#fee391", "#fdc040", "#f88f1c", "#d95f0e", "#a83c04", "#662506"]
LANDUSE = [([1], "#E2957B", "Residential fabric"), ([2], "#9F8AC0", "Production, services\nand transport"),
           ([3], "#5F5F5F", "Extraction, disposal,\nconstruction, derelict"), ([4], "#BFE0A3", "Urban green and recreation"),
           ([5], "#F7F2D6", "Agricultural land"), ([6], "#3B8763", "Woodland and\nsemi-natural areas"),
           ([7, 8], "#86BCE6", "Wetlands and water bodies")]


def use_style():
    fonts = {f.name for f in font_manager.fontManager.ttflist}
    font = next(f for f in ["Times New Roman", "Nimbus Roman", "Liberation Serif", "STIXGeneral"] if f in fonts)
    mpl.rcParams.update({
        "font.family": "serif", "font.serif": [font], "mathtext.fontset": "custom", "mathtext.rm": font,
        "mathtext.it": f"{font}:italic", "mathtext.bf": f"{font}:bold", "font.size": 7.5, "axes.titlesize": 8.5,
        "axes.labelsize": 7.5, "xtick.labelsize": 7.5, "ytick.labelsize": 7.5, "legend.fontsize": 7.5,
        "legend.title_fontsize": 7.5, "axes.linewidth": 0.5, "xtick.major.width": 0.5, "ytick.major.width": 0.5,
        "xtick.major.size": 2.5, "ytick.major.size": 2.5, "lines.linewidth": 1.0, "patch.linewidth": 0.5,
        "hatch.linewidth": 0.4, "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False,
        "figure.dpi": 150, "savefig.dpi": 300, "pdf.fonttype": 42, "axes.titlelocation": "left"})


def figure(width_mm, height_mm, *args, **kw):
    """plt.subplots with the size in millimetres."""
    kw.setdefault("layout", "constrained")
    return plt.subplots(*args, figsize=(width_mm * MM, height_mm * MM), **kw)


def finish(fig, name):
    """Save a figure as PNG in figures/notebooks/ and show it."""
    fig.savefig(FIGURES / f"{name}.png", bbox_inches="tight", pad_inches=0.03)
    plt.show()


def letter(ax, text, rest=""):
    ax.set_title(f"$\\mathbf{{({text})}}$ {rest}".rstrip(), loc="left")


def type_handles(ms=4, line=False, **kw):
    return [Line2D([], [], ls="-" if line else "", lw=0.8, marker=TYPE_MARKER[t], color=TYPE_COLOR[t], ms=ms, mew=0,
                   label=f"{t.capitalize()} station", **kw) for t in ["traffic", "background"]]


def swarm(values, point, half_width):
    """Sideways offsets that keep points of diameter `point` apart; both in units of the value axis."""
    values = np.asarray(values, float)
    out = np.zeros(len(values))
    placed = []
    step = point / 6
    tries = sorted(np.arange(-np.floor(half_width / step), np.floor(half_width / step) + 1) * step, key=lambda t: (abs(t), t))
    for i in np.argsort(values, kind="stable"):
        near = [(v, o) for v, o in placed if values[i] - v < point]
        out[i] = next((t for t in tries if all((values[i] - v) ** 2 + (t - o) ** 2 >= point ** 2 for v, o in near)), 0.0)
        placed.append((values[i], out[i]))
    return out


# ---------------------------------------------------------------------------------------------- maps
@lru_cache(maxsize=None)
def layer(name):
    """municipalities, municipi, major_roads, or a layer of basemap.gpkg."""
    if name in ("municipalities", "municipi"):
        return gpd.read_file(DERIVED / "study_area" / f"{name}.gpkg")
    if name == "major_roads":
        r = gpd.read_parquet(DERIVED / "roads" / "major_roads.parquet")
        return r[r["highway"].isin(["motorway", "trunk", "primary"])].clip(study_area())
    return gpd.read_file(DERIVED / "basemap.gpkg", layer=name)


@lru_cache(maxsize=None)
def study_area():
    return layer("municipalities").union_all()


@lru_cache(maxsize=None)
def ring_limits():
    """Outline of Milan and outer outline of the first ring."""
    m = layer("municipalities")
    return [m[m["ring"] == "urban_core"].union_all().boundary, m[m["ring"] != "outer_ring"].union_all().boundary]


def lines(ax, geometries, color, lw, *, z=5, ls="-", casing=0.0):
    segments = []
    for g in geometries:
        for part in getattr(g, "geoms", [g]):
            if part.geom_type == "Polygon":
                segments += [np.asarray(r.coords) for r in [part.exterior, *part.interiors]]
            elif part.geom_type == "MultiLineString":
                segments += [np.asarray(p.coords) for p in part.geoms]
            elif part.geom_type == "LineString":
                segments.append(np.asarray(part.coords))
    if casing:
        ax.add_collection(LineCollection(segments, colors="white", linewidths=lw + casing, zorder=z - 0.05))
    ax.add_collection(LineCollection(segments, colors=color, linewidths=lw, linestyles=[ls], zorder=z))


def path_of(geometry):
    """Matplotlib path of a polygon."""
    verts, codes = [], []
    for poly in getattr(geometry, "geoms", [geometry]):
        for ring in [poly.exterior, *poly.interiors]:
            xy = np.asarray(ring.coords)
            verts.extend(xy)
            codes += [Path.MOVETO] + [Path.LINETO] * (len(xy) - 2) + [Path.CLOSEPOLY]
    return Path(verts, codes)


def clip_to(ax, artist, geometry):
    """Hide the parts of an image outside a polygon."""
    patch = PathPatch(path_of(geometry), transform=ax.transData, fc="none", ec="none")
    ax.add_patch(patch)
    artist.set_clip_path(patch)


def classes(breaks, colors):
    cmap = ListedColormap(colors)
    return cmap, BoundaryNorm([-1e9, *breaks, 1e9], cmap.N)


def class_handles(breaks, colors):
    labels = [f"< {breaks[0]}"] + [f"{a}–{b}" for a, b in zip(breaks[:-1], breaks[1:])] + [f"≥ {breaks[-1]}"]
    return [Patch(fc=c, ec="#555555", lw=0.3, label=t.replace("-", "−")) for c, t in zip(colors, labels)][::-1]


def no2_image(ax, grid, breaks=NO2_BREAKS, colors=NO2_COLORS, clip=True, z=2):
    cmap, norm = classes(breaks, colors)
    im = ax.imshow(grid, extent=GRID_EXTENT, cmap=cmap, norm=norm, interpolation="nearest", zorder=z)
    if clip:
        clip_to(ax, im, study_area())
    return im


def map_axes(ax, extent=FULL_EXTENT, step=(15, 10), sides=("bottom", "left")):
    """Frame in EPSG:32632 with longitude and latitude ticks (step in minutes) outside the frame."""
    x0, y0, x1, y1 = extent
    ax.set(xlim=(x0, x1), ylim=(y0, y1), aspect="equal", xticks=[], yticks=[])
    for s in ax.spines.values():
        s.set(visible=True, linewidth=0.6, zorder=40)
    to_deg = Transformer.from_crs(CRS, 4326, always_xy=True)
    to_xy = Transformer.from_crs(4326, CRS, always_xy=True)
    lon, lat = to_deg.transform([x0, x1, x0, x1], [y0, y0, y1, y1])
    text = lambda v, h: f"{int(round(v * 60)) // 60}°{int(round(v * 60)) % 60:02d}′{h}"
    ticks, names = [], []
    for v in np.arange(np.ceil(min(lon) * 60 / step[0]), max(lon) * 60 / step[0]) * step[0] / 60:
        x, y = to_xy.transform(np.full(50, v), np.linspace(min(lat), max(lat), 50))
        t = np.interp(y0, y, x)
        if x0 < t < x1:
            ticks.append(t), names.append(text(v, "E"))
    ax.set_xticks(ticks, names)
    ticks, names = [], []
    for v in np.arange(np.ceil(min(lat) * 60 / step[1]), max(lat) * 60 / step[1]) * step[1] / 60:
        x, y = to_xy.transform(np.linspace(min(lon), max(lon), 50), np.full(50, v))
        t = np.interp(x0, x, y)
        if y0 < t < y1:
            ticks.append(t), names.append(text(v, "N"))
    ax.set_yticks(ticks, names, rotation=90, va="center")
    ax.tick_params(length=2.5, pad=1.5, labelbottom="bottom" in sides, labelleft="left" in sides)


def background(ax, roads=("motorway",), outside=True, municipalities=0.25, limits=0.75, outline=0.9, rivers=True):
    """Boundaries, roads and rivers. Line widths in points; 0 leaves a layer out."""
    if outside:
        lines(ax, layer("province_lines").geometry, "#c4c4c4", 0.4, z=1)
        lines(ax, layer("motorways_outside").geometry, "#c2c2c2", 0.45, z=1.5)
    if rivers:
        lines(ax, layer("rivers").geometry, "#3d85c6", 0.6, z=6, casing=0.3)
    r = layer("major_roads")
    if "main" in roads:
        lines(ax, r[r["highway"] != "motorway"].geometry, "#5e5e5e", 0.3, z=6.5, casing=0.25)
    if "motorway" in roads:
        lines(ax, r[r["highway"] == "motorway"].geometry, "#4d4d4d", 0.55, z=7, casing=0.3)
    if municipalities:
        lines(ax, layer("municipalities").geometry, "#8f8f8f", municipalities, z=5)
    if limits:
        lines(ax, ring_limits(), "#1a1a1a", limits, z=9, ls=(0, (3.2, 1.6)), casing=0.3)
    if outline:
        lines(ax, [study_area()], "#1a1a1a", outline, z=9)


HALO = [pe.withStroke(linewidth=1.6, foreground="white")]
PLACES = [("Milan", 510300, 5035900, "bold"), ("Legnano", 490300, 5049300, "normal"), ("Rho", 504300, 5043400, "normal"),
          ("Magenta", 487600, 5031600, "normal"), ("Abbiategrasso", 494300, 5027300, "normal"), ("Melzo", 532200, 5038900, "normal")]
OUTSIDE = [("VARESE", 484800, 5053600), ("MONZA E\nBRIANZA", 516000, 5053250), ("NOVARA\n(Piedmont)", 479600, 5028550),
           ("PAVIA", 510300, 5008550), ("LODI", 539350, 5016250)]
RIVERS = [("Ticino", 484100, 5023950), ("Adda", 541900, 5035300), ("Lambro", 529200, 5011200)]


def place_names(ax, towns=True, outside=True, size=7.5, move={}):
    if towns:
        for name, x, y, weight in PLACES:
            x, y = move.get(name, (x, y))
            ax.text(x, y, name, ha="center", va="center", size=size, weight=weight, path_effects=HALO, zorder=25)
    if outside:
        for name, x, y in OUTSIDE:
            ax.text(x, y, name, ha="center", va="center", size=size, color="#7a7a7a", zorder=25, linespacing=1.0)
        for name, x, y in RIVERS:
            ax.text(x, y, name, ha="center", va="center", size=size, color="#2f6fae", style="italic", path_effects=HALO, zorder=25)
        ax.text(523000, 5002800, "San Colombano\nal Lambro (exclave)", ha="center", va="center", size=size, zorder=25,
                path_effects=HALO, linespacing=1.0)


def north_and_scale(ax, north=(478300, 5048500), scale=(475800, 5001000), km=(0, 10, 20), box=None, unit=None, size=None):
    """North arrow at `north` and scale bar from `scale`, both in map coordinates; None leaves one out.

    box: width of the map in mm; puts a white background behind the scale bar, wide enough for the labels.
    unit: length to which the symbols are scaled (default: 1/100 of the map width). size: font size.
    """
    x0, x1 = ax.get_xlim()
    k = unit or (x1 - x0) / 100
    if north is not None:
        x, y = north
        ax.add_patch(Polygon([[x, y + 4 * k], [x - k, y], [x, y + k]], fc="black", ec="black", lw=0.4, zorder=30))
        ax.add_patch(Polygon([[x, y + 4 * k], [x + k, y], [x, y + k]], fc="white", ec="black", lw=0.4, zorder=30))
        ax.text(x, y + 4.3 * k, "N", ha="center", va="bottom", weight="bold", size=size, zorder=30)
    if scale is not None:
        x, y = scale
        t = [x + v * 1000 for v in km]
        if box:
            mm = (x1 - x0) / box
            ax.add_patch(Rectangle((x - 1.4 * mm, y - 0.8 * mm), t[-1] - x + 5.6 * mm, 4.9 * mm, fc="white", ec="none", zorder=29))
        ax.add_collection(LineCollection([[(t[0], y), (t[-1], y)]] + [[(q, y), (q, y + 0.9 * k)] for q in t],
                                         colors="black", linewidths=0.7, zorder=30))
        for q, v in zip(t, km):
            ax.text(q, y + 1.2 * k, f"{v:g}" + (" km" if v == km[-1] else ""), ha="center", va="bottom", size=size, zorder=30)


def draw_stations(ax, stations, colors="white", size=16, lw=0.6):
    """stations: columns x, y, station_type; triangle = traffic, circle = background."""
    c = np.asarray(colors, dtype=object) if not isinstance(colors, str) else np.array([colors] * len(stations), dtype=object)
    sizes = np.broadcast_to(size, len(stations))
    for t in TYPE_MARKER:
        k = (stations["station_type"] == t).to_numpy()
        ax.scatter(stations["x"][k], stations["y"][k], marker=TYPE_MARKER[t], s=sizes[k], c="white", ec="white", lw=lw + 0.6, zorder=19)
        ax.scatter(stations["x"][k], stations["y"][k], marker=TYPE_MARKER[t], s=sizes[k], c=list(c[k]), ec="black", lw=lw, zorder=20)


def line_handle(what, label=None):
    style = {"outline": ("#1a1a1a", 0.9, "-", "Metropolitan City"), "limits": ("#1a1a1a", 0.75, (0, (3.2, 1.6)), "Ring boundary"),
             "municipality": ("#8f8f8f", 0.4, "-", "Municipality"), "motorway": ("#4d4d4d", 0.55, "-", "Motorway"),
             "main": ("#5e5e5e", 0.3, "-", "Trunk or primary road"), "river": ("#3d85c6", 0.6, "-", "River")}[what]
    return Line2D([], [], color=style[0], lw=style[1], ls=style[2], label=label or style[3])


def station_handles(fc="#bdbdbd", ms=4.5):
    return [Line2D([], [], ls="", marker=TYPE_MARKER[t], mfc=fc, mec="black", mew=0.6, ms=ms, label=f"{t.capitalize()} station")
            for t in ["traffic", "background"]]


def _around_legend(start, end, **kwargs):
    """Keep the last bend just outside the detail map, clear of the legend."""
    x = end[0] - 0.18 * (end[0] - start[0])
    return Path([start, (x, start[1]), (x, end[1]), end])


def extent_box(ax, extent, color="#0072B2", lw=0.8, detail=None, route_below=False):
    x0, y0, x1, y1 = extent
    ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc="none", ec=color, lw=lw, zorder=28))
    if detail is not None:
        for y, corner in [(y0, 0), (y1, 1)]:
            # For a tall detail map, route the lower line around the legend below the overview.
            style = _around_legend if route_below and corner == 0 else "arc3"
            link = ConnectionPatch((x1, y), (0, corner), ax.transData, detail.transAxes,
                                   color=color, lw=0.45, connectionstyle=style, clip_on=False, zorder=2)
            link.set_in_layout(False)
            ax.figure.add_artist(link)
