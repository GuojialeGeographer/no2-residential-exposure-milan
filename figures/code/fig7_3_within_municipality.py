"""Figure 7.3: NO2 and residents in the four municipalities with the largest contribution to the difference within
municipalities.

Data: four-year surface, residents on 10 m pixels summed to 100 m cells (prepare.py), data/reference/tables/table_7_3_top_within.csv.
Roads and rivers: OpenStreetMap.
"""
import numpy as np
from matplotlib.patches import Rectangle
from pyproj import Transformer
from shapely.geometry import Point, box

from shared import data
from shared import maps as mp
from shared.style import CFG, FS, INK, UNIT, WIDTH, YEARS, classes, figure, no2_classes, save

C, L = CFG["fig7_3"], CFG["fig7_3"]["layout"]
CELL = data.GRID["cell_m"]
ENGLISH = {"Milano": "Milan"}


# ---------------------------------------------------------------- layout
def extent_of(geometry):
    """Bounding box plus a margin, on the lines of the 100 m grid."""
    x0, y0, x1, y1 = geometry.bounds
    px, py = (x1 - x0) * C["pad_frac"], (y1 - y0) * C["pad_frac"]
    return tuple(np.r_[np.floor((x0 - px) / CELL), np.floor((y0 - py) / CELL), np.ceil((x1 + px) / CELL), np.ceil((y1 + py) / CELL)] * CELL)


def layout(extents):
    """Rows: the first pair and a legend; the next two pairs; the fourth pair and a legend, as high as the second row.

    Returns the box (x, y, width, height) of the left map of each pair and of the two legends, and the height of the figure.
    """
    aspect = [(e[2] - e[0]) / (e[3] - e[1]) for e in extents]
    free = WIDTH - L["left"] - L["right"]
    h1 = (free - L["gap"] - L["first_legend_w"] - L["legend_gap"]) / (2 * aspect[0])
    h2 = (free - 2 * L["gap"] - L["pair_gap"]) / (2 * aspect[1] + 2 * aspect[2])
    y1 = L["top"]
    y2 = y1 + h1 + L["vgap"]
    y3 = y2 + h2 + L["vgap"]
    second = L["left"] + 2 * aspect[1] * h2 + L["gap"] + L["pair_gap"]
    maps = [(L["left"], y1, aspect[0] * h1, h1), (L["left"], y2, aspect[1] * h2, h2), (second, y2, aspect[2] * h2, h2),
            (L["left"], y3, aspect[3] * h2, h2)]
    legends = []
    for x, y, w, h in (maps[0], maps[3]):
        x_legend = x + 2 * w + L["legend_gap"]
        legends.append((x_legend, y, WIDTH - L["right"] - x_legend, h))
    return maps, legends, y3 + h2 + L["bottom"]


# ---------------------------------------------------------------- content of the maps
def residents_by_cell(residents10, belongs10, muni10, number, extent):
    """Residents of the municipality on the 100 m cells of the map; NaN in cells without a pixel of the municipality."""
    rows = slice(int(data.GRID["ymax"] - extent[3]) // 10, int(data.GRID["ymax"] - extent[1]) // 10)
    cols = slice(int(extent[0] - data.GRID["xmin"]) // 10, int(extent[2] - data.GRID["xmin"]) // 10)

    def cells(a):
        a = a[rows, cols]
        return a.reshape(a.shape[0] // 10, 10, a.shape[1] // 10, 10).sum(axis=(1, 3))

    own = belongs10[rows, cols] == number                    # municipality of the census section, not of the pixel
    full = np.zeros(belongs10.shape, bool)
    full[rows, cols] = own
    people = cells(np.where(full, residents10, 0.0))
    return np.where((cells(muni10 == number) > 0) | (people > 0), people, np.nan)


def name_candidates(shown, extent):
    """Names of the municipalities in the map with possible positions, best first: the municipality of the map, then its
    neighbors by their area in the map."""
    N = C["names"]
    x0, y0, x1, y1 = extent
    dx, dy = N["inset"] * (x1 - x0), N["inset"] * (y1 - y0)
    m = data.municipalities()
    step = (x1 - x0) / N["grid_n"]
    grid = [(x, y) for y in np.arange(y0 + step / 2, y1, step) for x in np.arange(x0 + step / 2, x1, step)]
    out = []
    for r in m[m.intersects(box(*extent))].itertuples():
        part = r.geometry.intersection(box(x0 + dx, y0 + dy, x1 - dx, y1 - dy))
        if part.is_empty or part.area < N["min_area_m2"]:
            continue
        first = part.representative_point()
        others = sorted((p for p in grid if part.contains(Point(p))), key=lambda p: (p[0] - first.x) ** 2 + (p[1] - first.y) ** 2)
        out.append((r.name != shown, -part.area, ENGLISH.get(r.name, r.name), [(first.x, first.y), *others[:N["max_candidates"]]]))
    return sorted(out, key=lambda c: c[:2])


def two_lines(text):
    """The name in one line, and broken at the space nearest to its middle."""
    words = text.split(" ")
    yield text
    if len(words) > 1:
        k = min(range(1, len(words)), key=lambda i: abs(len(" ".join(words[:i])) - len(" ".join(words[i:]))))
        yield " ".join(words[:k]) + "\n" + " ".join(words[k:])


def place_names(ax, candidates, station_numbers, taken):
    """Write each name at the first position where it touches neither the frame, a station nor another name; leave it out if
    there is none. taken = boxes that are already used, in pixels."""
    N, fig = C["names"], ax.figure
    fig.canvas.draw()
    renderer, px = fig.canvas.get_renderer(), fig.dpi / 25.4
    frame, margin, gap = ax.get_window_extent(renderer), N["margin_mm"] * px, N["gap_mm"] * px
    s = data.stations()
    s = s[s["sensor_id"].isin(station_numbers)]
    radius = {i: (C["station"]["small_mm"] if i in mp.M["close_stations"] else C["station"]["size_mm"]) / 2 + N["marker_halo_mm"] for i in s["sensor_id"]}
    symbols = [(*ax.transData.transform((r.x, r.y)), radius[r.sensor_id] * px) for r in s.itertuples()]

    def free(b):
        return (b.x0 >= frame.x0 + margin and b.y0 >= frame.y0 + margin and b.x1 <= frame.x1 - margin and b.y1 <= frame.y1 - margin
                and all(b.x0 > t[2] + gap or b.x1 < t[0] - gap or b.y0 > t[3] + gap or b.y1 < t[1] - gap for t in taken)
                and all(np.hypot(max(b.x0 - x, 0, x - b.x1), max(b.y0 - y, 0, y - b.y1)) >= r + gap for x, y, r in symbols))

    for neighbor, _, name, positions in candidates:
        for xy, text in ((xy, text) for xy in positions for text in two_lines(name)):
            t = ax.text(*xy, text, ha="center", va="center", fontsize=FS, style="italic", fontweight="normal" if neighbor else "bold",
                        linespacing=1.0, zorder=25, path_effects=mp.halo(N["halo"]))
            b = t.get_window_extent(renderer)
            if free(b):
                taken.append((b.x0, b.y0, b.x1, b.y1))
                break
            t.remove()


def place_scalebar(ax, geometry):
    """Scale bar where its white box does not touch the municipality or a station: in a corner if possible, else at the free place
    nearest to a corner; with a shorter bar if there is none. Returns the box."""
    S, k = C["scalebar"], ax.m_per_mm
    x0, y0, x1, y1 = ax.extent
    margin = S["margin_mm"] * k
    width_km = (x1 - x0) / 1000
    first = S["km"]["xlarge" if width_km > S["xlarge_above_km"] else "large" if width_km > S["large_above_km"] else "small"]
    keep_out = geometry.buffer(CELL * np.sqrt(2) / 2 + C["boundary_lw"]["shown"] / 2 * 25.4 / 72 * k)
    stations = data.stations().geometry
    inside = box(x0 + margin, y0 + margin, x1 - margin, y1 - margin)
    for km in [first] + [s for s in S["shorter"] if s[-1] < first[-1]]:
        w, s, e, n = mp.scalebar_box(ax, 0, 0, km)
        left, right, low, high = x0 + margin, x1 - margin - (e - w), y0 + margin, y1 - margin - (n - s)
        corners = [(right, low), (left, low), (right, high), (left, high)]
        places = [(x, y) for x in np.arange(left, right + 1e-9, 0.5 * k) for y in np.arange(low, high + 1e-9, 0.5 * k)]
        places.sort(key=lambda p: min(np.hypot(p[0] - c[0], p[1] - c[1]) for c in corners))
        for x, y in corners + places:                        # lower left corner of the white box
            white = box(*mp.scalebar_box(ax, x - w, y - s, km))
            if inside.contains(white) and not white.intersects(keep_out) and not stations.intersects(white.buffer(S["station_gap_mm"] * k)).any():
                mp.scalebar(ax, x - w, y - s, km, white_box=True)
                return white.bounds
    raise ValueError("no place for the scale bar")


def graticule_steps(extent, m_per_mm):
    """Smallest steps (minutes) of longitude and latitude whose labels do not come too close."""
    x, y = (extent[0] + extent[2]) / 2, (extent[1] + extent[3]) / 2
    to_xy = Transformer.from_crs(4326, data.CRS, always_xy=True)
    lon, lat = Transformer.from_crs(data.CRS, 4326, always_xy=True).transform(x, y)
    G, steps = C["graticule"], []
    for key, (x1, y1) in (("lon", to_xy.transform(lon + 1 / 60, lat)), ("lat", to_xy.transform(lon, lat + 1 / 60))):
        minute_mm = np.hypot(x1 - x, y1 - y) / m_per_mm
        steps.append(next(s for s in G["steps_min"] if s * minute_mm >= G["min_label_mm"][key]))
    return steps


# ---------------------------------------------------------------- legends
def position_map(fig, extents, legend_box):
    """Outline of the Metropolitan City with the four extents, at the lower right of the second legend."""
    P, area = C["locator"], data.study_area()
    x, y, w, h = legend_box
    height = mp.height_of(area.bounds, P["w"])
    ax = mp.setup(fig, x + w - P["w"] - P["dx"], y + h - height, P["w"], area.bounds)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_xticks([])
    ax.set_yticks([])
    data.municipalities().dissolve().plot(ax=ax, fc=P["fill"], ec=INK, lw=P["outline_lw"], zorder=2)
    mp.lines(ax, [data.ring_limits()["core"].boundary], colors=INK, linewidths=P["core_lw"], zorder=3)
    d = P["label_dist"] * ax.m_per_mm
    for letters, side, (x0, y0, x1, y1) in zip(("a–b", "c–d", "e–f", "g–h"), P["label_side"], extents):
        ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc="none", ec=CFG["blue"], lw=P["box_lw"], zorder=5))
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        xs, ys, ha, va = {"right": ((x1, x1 + d), (cy, cy), "left", "center"), "left": ((x0, x0 - d), (cy, cy), "right", "center"),
                          "top": ((cx, cx), (y1, y1 + d), "center", "bottom")}[side]
        ax.plot(xs, ys, color=CFG["blue"], lw=P["leader_lw"], zorder=5, clip_on=False)
        ax.text(xs[1], ys[1], letters, ha=ha, va=va, fontsize=FS, fontweight="bold", clip_on=False, zorder=6, path_effects=mp.halo(P["label_halo"]))
    mp.set_extent(ax)


def legends(fig, boxes, extents, station_types):
    spacing = dict(labelspacing=C["legend_labelspacing"])
    (x, y, w, h), second = boxes
    mp.legend_column(mp.blank_axes(fig, x, y, w, h),
                     [(f"NO$_2$ (left map of\neach pair), {YEARS[0]}–{YEARS[-1]}\n({UNIT})", mp.no2_handles(), spacing)])
    N = C["north_mm"]
    ax = mp.blank_axes(fig, x + w - N["box"], y, N["box"], N["box"])
    ax.set_xlim(0, N["box"])
    ax.set_ylim(0, N["box"])
    ax.m_per_mm = 1.0
    mp.north(ax, N["box"] / 2, N["box"] - N["h"] - N["label_room"], h_mm=N["h"])

    x, y, w, h = second
    mp.legend_column(mp.blank_axes(fig, x, y, w, h), [(f"Residents per\n{CELL} m cell (right\nmap of each pair)",
                                                       mp.class_handles(C["pop_colors"], C["pop_labels"]), spacing)])
    symbols = mp.station_handles(C["legend_station"]["size"], C["station"]["lw"], C["legend_station"]["fill"])
    symbols = [s for s in symbols if s.get_label().split()[0].lower() in station_types]
    mp.legend_column(mp.blank_axes(fig, x + C["lines_dx"], y, w - C["lines_dx"], h),
                     [(None, symbols + [mp.line_handle("Municipality shown", INK, C["boundary_lw"]["shown"]),
                                        mp.line_handle("Other municipalities", mp.MUNICIPALITY, C["boundary_lw"]["other"]),
                                        *mp.basemap_handles(main_road="Main road")], dict(handlelength=C["legend_handlelength"]))])
    position_map(fig, extents, second)


# ---------------------------------------------------------------- figure
def draw():
    names = data.table("7_3_top_within").sort_values("rank_within_contribution")["name"].head(C["n"])
    shown = data.municipalities().set_index("name").loc[names]
    extents = [extent_of(g) for g in shown.geometry]
    boxes, legend_boxes, H = layout(extents)
    fig = figure(H)
    no2, (no2_cmap, no2_norm) = data.surface("four_year"), no2_classes()
    pop_cmap, pop_norm = classes(C["pop_colors"], C["pop_breaks"])
    colors, stations, S = mp.station_colors(no2_cmap, no2_norm), data.stations(), C["station"]
    residents10, muni10, belongs10 = data.residents_10m(), data.municipality_10m(), data.section_municipality_10m()
    station_types = set()
    for i, ((name, m), extent, (x, y, w, h)) in enumerate(zip(shown.iterrows(), extents, boxes)):
        left = mp.setup(fig, x, y, w, extent, h)
        right = mp.setup(fig, x + w + L["gap"], y, w, extent, h)
        mp.raster(left, no2, no2_cmap, no2_norm, clip=m.geometry)
        people = residents_by_cell(residents10, belongs10, muni10, m["muni_idx"], extent)
        mp.raster(right, people, pop_cmap, pop_norm, clip=m.geometry, extent=(extent[0], extent[2], extent[1], extent[3]))
        w0, s0, e0, n0 = place_scalebar(right, m.geometry)
        fig.canvas.draw()
        bar = tuple(right.transData.transform([(w0, s0), (e0, n0)]).ravel())

        margin = S["edge_margin_mm"] * left.m_per_mm         # no station that would touch the frame
        inside = stations[stations.within(box(extent[0] + margin, extent[1] + margin, extent[2] - margin, extent[3] - margin))]
        station_types |= set(inside["station_type"])
        neighbors = data.municipalities()
        neighbors = neighbors[neighbors.intersects(box(*extent))]
        candidates, steps = name_candidates(name, extent), graticule_steps(extent, left.m_per_mm)
        for ax, fill, taken in ((left, colors, []), (right, None, [bar])):
            mp.basemap_lines(ax, main_roads=True)
            mp.lines(ax, neighbors.boundary, colors=mp.MUNICIPALITY, linewidths=C["boundary_lw"]["other"], zorder=5)
            mp.lines(ax, [m.geometry.boundary], colors=INK, linewidths=C["boundary_lw"]["shown"], zorder=8)
            mp.stations(ax, S["size_mm"], S["lw"], S["small_mm"], S["small_lw"], S["small_halo"], fill, only=set(inside["sensor_id"]))
            mp.set_extent(ax)
            place_names(ax, candidates, set(inside["sensor_id"]), taken)
            mp.graticule(ax, *steps, sides=("bottom", "left") if ax is left else ("bottom",))
        mp.title(left, f"({'aceg'[i]}) {ENGLISH.get(name, name)}")
        mp.title(right, f"({'bdfh'[i]}) Residents")
    legends(fig, legend_boxes, extents, station_types)
    save(fig, "fig7_3_within_municipality")


if __name__ == "__main__":
    draw()
