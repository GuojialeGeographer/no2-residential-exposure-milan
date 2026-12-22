"""Figure 4.1: data, method and main results in nine boxes.

The small maps and charts are drawn from the data; the numbers in the text come from data/reference/reference_values.csv,
from the monthly means or from config.yml. Data of the small maps: stations (ARPA Lombardia), boundaries, census sections and
residents (ISTAT), roads (OpenStreetMap), land use (DUSAF 7.0), NDVI (Copernicus Sentinel-2), results of this study.
"""
import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import BoundaryNorm, LinearSegmentedColormap, ListedColormap
from matplotlib.patches import Circle, FancyBboxPatch, Polygon, Rectangle
from shapely.geometry import box

from shared import data
from shared.style import (CFG, FS, STUDY, TITLE_FS, TYPE_COLORS, TYPE_MARKERS, UNIT, WIDTH, YEARS, axes, figure, no2_classes, save)

C = CFG["fig4_1"]
COLOR, SMALL, W, H = C["colors"], C["body_pt"], WIDTH, C["height"]
RING_COLORS = CFG["ring_colors"]
NO2, NO2_NORM = no2_classes()
ROAD_COLORS = LinearSegmentedColormap.from_list("roads", C["road_ramp"])
RESIDENTIAL_COLORS = LinearSegmentedColormap.from_list("residential", C["residential_ramp"])
POPULATION_COLORS = ListedColormap(C["population_colors"])
POPULATION_NORM = BoundaryNorm([-1e-9, *C["population_breaks_km2"], 1e12], POPULATION_COLORS.N)       # residents per km2
SHEAR, SQUASH = 0.55, 0.42                                   # shape of the stacked layers

N_MONTHS = 12 * len(YEARS)

# rows (y, height) and columns (x, width) of the boxes, in mm
gap12, gap23, gap34 = C["rows"]["gaps"]
ROW1 = (0.0, C["rows"]["r1"])
ROW2 = (ROW1[1] + gap12, C["rows"]["r2"])
ROW3 = (sum(ROW2) + gap23, C["rows"]["r3"])
ROW4 = (sum(ROW3) + gap34, H - sum(ROW3) - gap34)
GAP = C["cols"]["gap"]
BOX2, BOX3, BOX4 = [(sum(C["cols"]["row2"][:i]) + i * GAP, w) for i, w in enumerate(C["cols"]["row2"])]
BOX6, BOX7, BOX5 = [(sum(C["cols"]["row3"][:i]) + i * GAP, w) for i, w in enumerate(C["cols"]["row3"])]
BOX8 = (0.0, C["cols"]["row4_left"])
BOX9 = (BOX8[1] + GAP, W - BOX8[1] - GAP)
INNER_Y, INNER_LOSS = 8.2, 9.7                               # white field of a box: below its title; height of the box minus this


class Page:
    """The figure with one background axes in millimeters (origin at the upper left) for boxes, text and arrows."""

    def __init__(self):
        self.fig = figure(H)
        self.bg = self.fig.add_axes([0, 0, 1, 1])
        self.bg.set_xlim(0, W)
        self.bg.set_ylim(H, 0)
        self.bg.set_axis_off()

    def text(self, x, y, s, size=SMALL, ha="left", va="top", **kw):
        self.bg.text(x, y, s, fontsize=size, ha=ha, va=va, color=COLOR["ink"], linespacing=1.08, **kw)

    def heading(self, x, y, s, **kw):
        self.text(x, y, s, size=FS, fontweight="bold", **kw)

    def rectangle(self, x, y, w, h, **kw):
        self.bg.add_patch(Rectangle((x, y), w, h, **kw))

    def panel(self, x, row, w, number, title):
        """Gray box with a black number."""
        y, h = row
        self.bg.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=1.2", fc=COLOR["panel"], ec="none", zorder=1))
        self.rectangle(x, y, 8.2, 6.6, fc=COLOR["tag"], ec="none", zorder=2)
        style = dict(fontweight="bold", va="center", zorder=3)
        self.bg.text(x + 4.1, y + 3.45, number, fontsize=C["tag_pt"], color="white", ha="center", **style)
        self.bg.text(x + 10.0, y + 3.45, title, fontsize=TITLE_FS, color=COLOR["ink"], ha="left", **style)

    def field(self, x, y, w, h):
        """White field with a dotted frame."""
        self.rectangle(x, y, w, h, fc="white", ec=COLOR["subbox"], lw=0.4, ls=(0, (1.2, 1.6)), zorder=2)

    def line(self, xs, ys, **kw):
        self.bg.plot(xs, ys, color=COLOR["tag"], zorder=5, **kw)

    def arrow(self, *points, lw=1.0, size=1.6):
        """Line through the points with an arrowhead at the last one."""
        (xa, ya), (xb, yb) = points[-2:]
        length = float(np.hypot(xb - xa, yb - ya))
        ux, uy = (xb - xa) / length, (yb - ya) / length
        head, half = size * 1.15, size * 0.72
        base = (xb - ux * head, yb - uy * head)
        corners = [*points[:-1], (base[0] + ux * 0.2, base[1] + uy * 0.2)]
        self.line(*zip(*corners), lw=lw, solid_capstyle="butt", solid_joinstyle="miter")
        self.bg.add_patch(Polygon([(xb, yb), (base[0] - uy * half, base[1] + ux * half), (base[0] + uy * half, base[1] - ux * half)],
                                  closed=True, fc=COLOR["tag"], ec="none", zorder=6))

    def axes(self, x, y, w, h):
        ax = axes(self.fig, x, y, w, h)
        ax.set_axis_off()
        return ax

    def chart(self, x, y, w, h):
        """Small chart with thin axes."""
        ax = axes(self.fig, x, y, w, h)
        for s in ax.spines.values():
            s.set_linewidth(0.5)
        return ax

    def window(self, x, y, w, extent):
        """Framed map of a small window."""
        h = w * (extent[3] - extent[1]) / (extent[2] - extent[0])
        ax = self.axes(x, y, w, h)
        ax.set_aspect("equal")
        self.rectangle(x, y, w, h, fc="none", ec=COLOR["outline"], lw=0.5, zorder=7)
        return ax


class Maps:
    """Data of the small maps: 100 m grids, cut to the study area plus 1 km."""

    def __init__(self):
        self.area = gpd.GeoSeries([data.study_area()], crs=data.CRS)
        self.municipalities, self.stations = data.municipalities(), data.stations()
        self.cells = data.predictors(["row", "col", "study_px", "road_density_1000m", "pct_residential", "ndvi", "pop_density"])
        g, (x0, y0, x1, y1) = data.GRID, data.study_area().bounds
        c0, c1 = int((x0 - g["xmin"]) // 100) - 10, int(-((g["xmin"] - x1) // 100)) + 10
        r0, r1 = int((g["ymax"] - y1) // 100) - 10, int(-((y0 - g["ymax"]) // 100)) + 10
        self.window = np.s_[r0:r1, c0:c1]
        self.extent = (g["xmin"] + c0 * 100, g["xmin"] + c1 * 100, g["ymax"] - r1 * 100, g["ymax"] - r0 * 100)
        self.shape = (r1 - r0, c1 - c0)
        self.limits = (x0 - 1500, x1 + 1500, y0 - 1500, y1 + 1500)

    def crop(self, grid):
        return grid[self.window]

    def predictor(self, name):
        return self.crop(data.to_grid(self.cells[name], self.cells["row"], self.cells["col"]))

    def surface(self, period):
        return self.crop(data.surface(period))

    def mean_1km(self):
        """Four-year surface averaged to 1 km; each cell counts with its part inside the study area."""
        row, col, weight = (self.cells[k].to_numpy() for k in ("row", "col", "study_px"))
        coarse = row // 10 * 76 + col // 10
        no2 = data.surface("four_year")[row, col]
        mean = np.bincount(coarse, weight * no2) / np.maximum(np.bincount(coarse, weight), 1)
        return self.crop(data.to_grid(mean[coarse], row, col))

    def draw(self, ax, grid=None, cmap=None, norm=None, lw=0.5, extent=None, **kw):
        """A grid with the outline of the study area."""
        if grid is not None:
            ax.imshow(grid, extent=extent or self.extent, cmap=cmap, norm=norm, interpolation="nearest", zorder=1, rasterized=True, **kw)
        self.area.boundary.plot(ax=ax, color=COLOR["outline"], lw=lw, zorder=4)
        ax.set_xlim(self.limits[:2])
        ax.set_ylim(self.limits[2:])
        ax.set_aspect("equal")
        ax.set_axis_off()

    def draw_area(self, ax):
        self.area.plot(ax=ax, color=COLOR["study_fill"], zorder=0)

    def draw_rings(self, ax, **kw):
        self.municipalities.plot(ax=ax, color=self.municipalities["ring"].map(RING_COLORS), zorder=1, **kw)

    def draw_stations(self, ax, size=C["station_pt2"]["normal"], fill=TYPE_COLORS, by="station_type", edge="white", lw=0.2, held_out=None):
        """fill = color by the values of the column by. held_out = a station shown as left out, white in a circle."""
        for s in self.stations.itertuples():
            style = dict(s=size, facecolors=fill[getattr(s, by)], edgecolors=edge, linewidths=lw, zorder=8)
            if s.sensor_id == held_out:
                style = dict(s=C["station_pt2"]["held_out"], facecolors="white", edgecolors="black", linewidths=0.4, zorder=9)
                ax.add_patch(Circle((s.x, s.y), C["held_out_circle_m"], fc="none", ec="black", lw=0.45, zorder=9))
            ax.scatter([s.x], [s.y], marker=TYPE_MARKERS[s.station_type], **style)

    # stacked layers: the grids are sheared and drawn above each other, the first on top
    def stack_shape(self, n, step):
        """Height divided by width, and the relative height of the middle of each layer from the top."""
        h = self.shape[0] / self.shape[1]
        total = (n - 1) * step + SQUASH * h
        return total / (1 + SHEAR * h), [1 - ((n - 1 - k) * step + SQUASH * h / 2) / total for k in range(n)]

    def draw_stack(self, ax, layers, step):
        """layers = (grid, color map, norm, lower limit, upper limit)"""
        (ny, nx), n = self.shape, len(layers)
        h = ny / nx
        X, Y = np.meshgrid(np.arange(nx + 1) / nx, np.arange(ny + 1)[::-1] / ny * h)
        for k, (grid, cmap, norm, lo, hi) in enumerate(layers):
            base = (n - 1 - k) * step
            corners = [(0, base), (1, base), (1 + SHEAR * h, SQUASH * h + base), (SHEAR * h, SQUASH * h + base)]
            ax.add_patch(Polygon(corners, closed=True, fc="white", ec=COLOR["subbox"], lw=0.4, zorder=2 * k + 1))
            ax.pcolormesh(X + SHEAR * Y, SQUASH * Y + base, np.ma.masked_invalid(grid), cmap=cmap, norm=norm, vmin=lo, vmax=hi, shading="flat",
                          rasterized=True, zorder=2 * k + 2, linewidth=0)
            for polygon in data.study_area().geoms:
                xy = np.asarray(polygon.exterior.coords)
                u, v = (xy[:, 0] - self.extent[0]) / (100 * nx), (xy[:, 1] - self.extent[2]) / (100 * nx)
                ax.plot(u + SHEAR * v, SQUASH * v + base, color=COLOR["outline"], lw=0.35, zorder=2 * k + 2.5)
        ax.set_xlim(0, 1 + SHEAR * h)
        ax.set_ylim(0, (n - 1) * step + SQUASH * h)
        ax.set_aspect("auto")


def draw_residents(ax, residents, pixel_m, extent):
    """Residents per pixel as density."""
    x0, y0, x1, y1 = extent
    ax.imshow(np.where(residents > 0, residents * 1e6 / pixel_m ** 2, np.nan), extent=(x0, x1, y0, y1), cmap=POPULATION_COLORS,
              norm=POPULATION_NORM, interpolation="nearest", zorder=1, rasterized=True)


# ---------------------------------------------------------------- boxes
def box01_data(p, m):
    y = ROW1[0]
    p.panel(0, ROW1, W, "01", "Data sources")
    for x, t, size in ((W - 60.5, "traffic", 13), (W - 38.0, "background", 11)):
        p.bg.scatter([x], [y + 3.45], marker=TYPE_MARKERS[t], s=size, c=TYPE_COLORS[t], edgecolors="white", linewidths=0.3, zorder=6)
        p.text(x + 1.6, y + 3.45, f"{t} station", va="center")
    cards = [("NO$_2$ monitoring", f"ARPA Lombardia,\n{len(m.stations)} stations, hourly"), ("Boundaries, census", "ISTAT census sections;\nmunicipalities shown"),
             ("Road network", "OpenStreetMap,\nmajor roads shown"), ("Land use", "DUSAF 7.0,\nRegione Lombardia"),
             ("Vegetation index", "Sentinel-2 NDVI,\nannual composites")]
    w, h = (W - 4 - (len(cards) - 1) * 2.0) / len(cards), C["card_thumb_h"]
    y += INNER_Y
    maps = []
    for i, (head, body) in enumerate(cards):
        x = 2 + i * (w + 2.0)
        p.field(x, y, w, ROW1[1] - INNER_LOSS)
        maps.append(p.axes(x + 1.2, y + 0.8, w - 2.4, h))
        p.heading(x + w / 2, y + h + 1.5, head, ha="center")
        p.text(x + w / 2, y + h + 4.8, body, ha="center")
    stations, boundaries, roads, landuse, ndvi = maps

    m.draw_stations(stations)
    m.draw_area(stations)
    m.draw(stations)
    m.draw_rings(boundaries, lw=0.15, edgecolor="#555555")
    m.draw(boundaries)
    m.draw_area(roads)
    r, area = data.main_roads_near(box(*data.study_area().bounds)), data.study_area()
    r[r["highway"] != "motorway"].clip(area).plot(ax=roads, color="#7a7a7a", lw=0.3, zorder=2)
    r[r["highway"] == "motorway"].clip(area).plot(ax=roads, color="#111111", lw=0.7, zorder=3)
    m.draw(roads)
    every = np.s_[::4, ::4]                                  # every fourth 10 m pixel is enough at this size
    code = data.read_grid(data.DERIVED / "landuse" / "landuse_class_10m.tif")[every]
    group = np.zeros(code.shape)
    for k, c in enumerate(CFG["landuse"], start=1):
        group[np.isin(code, c["codes"]) & (data.municipality_10m()[every] > 0)] = k
    m.draw(landuse, group, ListedColormap(["#ffffff"] + [c["color"] for c in CFG["landuse"]]), extent=data.GRID_EXTENT, vmin=-0.5,
           vmax=len(CFG["landuse"]) + 0.5)
    m.draw(ndvi, m.predictor("ndvi"), plt.get_cmap("YlGn"), vmin=C["ndvi_range"][0], vmax=C["ndvi_range"][1])


def box02_target(p, m):
    x, w = BOX2
    p.panel(x, ROW2, w, "02", "Target and supports")
    h = (ROW2[1] - INNER_Y - 1.5 - 1.6) / 2                  # two fields
    y1 = ROW2[0] + INNER_Y
    y2 = y1 + h + 1.6
    for y in (y1, y2):
        p.field(x + 1.5, y, w - 3, h)
    size, tx = 16.0, x + 20.4

    # station-months that are used, one row per station
    months = data.monthly_means().merge(m.stations[["sensor_id", "number"]], on="sensor_id").sort_values(["number", "year", "month"])
    used = months["included"].to_numpy().reshape(len(m.stations), N_MONTHS).astype(float)
    ax = p.axes(x + 2.6, y1 + (h - size) / 2, size, size)
    ax.pcolormesh(used[::-1], cmap=ListedColormap([COLOR["dropped"], COLOR["kept"]]), edgecolors="none")
    ax.add_patch(Rectangle((0, 0), N_MONTHS, len(used), fc="none", ec=COLOR["outline"], lw=0.4, zorder=3))
    for january in range(12, N_MONTHS, 12):
        ax.axvline(january, color="#ffffff", lw=0.7)
    ax.set_xlim(0, N_MONTHS)
    ax.set_ylim(0, len(used))
    p.heading(tx, y1 + 1.4, "Quality control")
    p.text(tx, y1 + 4.7, f"{len(used)} stations × {N_MONTHS}\nmonths; kept if\n≥ {STUDY['observations']['min_completeness'] * 100:g}% of hours\n"
                         f"valid: {int(used.sum())} of {used.size}")
    y = y1 + 4.7 + 4 * 2.72 + 0.35
    for j, (label, key) in enumerate((("kept", "kept"), ("not kept", "dropped"))):
        p.rectangle(tx + j * 8.6, y + 0.35, 1.9, 1.9, fc=COLOR[key], ec="#555555", lw=0.25, zorder=3)
        p.text(tx + j * 8.6 + 2.5, y + 1.3, label, va="center")

    # 1 x 1 km window: cells of 100 m with their centers, residents on pixels of 10 m
    extent = C["support_window"]
    ax = p.window(x + 2.6, y2 + (h - size) / 2, size, extent)
    draw_residents(ax, data.residents_10m(extent), 10, extent)
    xs, ys = np.arange(extent[0], extent[2] + 1, 100), np.arange(extent[1], extent[3] + 1, 100)
    for v in xs:
        ax.axvline(v, color="#9a9a9a", lw=0.2, zorder=2)
    for v in ys:
        ax.axhline(v, color="#9a9a9a", lw=0.2, zorder=2)
    cx, cy = np.meshgrid(xs[:-1] + 50, ys[:-1] + 50)
    ax.scatter(cx.ravel(), cy.ravel(), s=0.35, c="black", linewidths=0, zorder=3)
    ax.set_xlim(extent[0], extent[2])
    ax.set_ylim(extent[1], extent[3])
    p.heading(tx, y2 + 1.4, "Spatial supports")
    p.text(tx, y2 + 4.7, f"{len(m.cells):,} points\non a 100 m grid for\nprediction; residents\non 10 m pixels")


def box03_predictors(p, m):
    (x, w), y = BOX3, ROW2[0]
    names = STUDY["predictors"]["static"]
    p.panel(x, ROW2, w, "03", f"Predictors: {len(names)} static + month")
    p.field(x + 1.5, y + INNER_Y, w - 3, ROW2[1] - INNER_LOSS)
    roads, residential, population = (m.predictor(k) for k in ("road_density_1000m", "pct_residential", "pop_density"))
    log_population = np.log10(np.where(population > 0, population, np.nan))
    upper, lower = C["clip_percentiles"]["upper"], C["clip_percentiles"]["lower_log_population"]
    layers = [(roads, ROAD_COLORS, None, 0, np.nanpercentile(roads, upper)),
              (residential, RESIDENTIAL_COLORS, None, 0, np.nanpercentile(residential, upper)),
              (m.predictor("ndvi"), plt.get_cmap("YlGn"), None, *C["ndvi_range"]),
              (log_population, POPULATION_COLORS, None, np.nanpercentile(log_population, lower), np.nanpercentile(log_population, upper))]
    width, step = 24.0, 0.50
    aspect, middle = m.stack_shape(len(layers), step)
    y_stack = y + INNER_Y + (ROW2[1] - INNER_LOSS - width * aspect) / 2
    m.draw_stack(p.axes(x + 2.3, y_stack, width, width * aspect), layers, step)
    n_radii = sum(k.startswith("road_density_") for k in names)
    n_landuse = sum(k.startswith("pct_") for k in names)
    n_road = len(names) - n_landuse - 3                      # the other three: NDVI, population density, distance to the center
    labels = [f"Roads ({n_road}): density in\n{n_radii} radii, lengths,\ncount, distances", f"Land use ({n_landuse}): shares\nof {n_landuse} DUSAF classes",
              "Vegetation (1):\nNDVI, four-year mean", "Population density (1);\ndistance to center (1)"]
    for f, label in zip(middle, labels):
        p.text(x + 27.6, y_stack + width * aspect * f, label, va="center")


def box04_model(p):
    (x, w), y, S = BOX4, ROW2[0], C["scatter"]
    p.panel(x, ROW2, w, "04", "Model and linear baseline")
    p.field(x + 1.5, y + INNER_Y, w - 3, ROW2[1] - INNER_LOSS)
    months, size = data.held_out_predictions().sort_values("sensor_id", key=lambda s: s.astype(str), kind="stable"), S["size"]
    ax = p.chart(x + 9.6, y + 9.6, size, size)
    for t in ("background", "traffic"):
        d = months[months["station_type"] == t]
        ax.scatter(d["obs"], d["pred"], s=S["marker_pt2"], marker=TYPE_MARKERS[t], c=TYPE_COLORS[t], linewidths=0, alpha=S["alpha"], rasterized=True)
    ax.plot(S["lim"], S["lim"], color=COLOR["outline"], lw=0.5)
    ax.set(xlim=S["lim"], ylim=S["lim"], aspect="equal", xticks=S["ticks"], yticks=S["ticks"])
    ax.tick_params(length=1.6, pad=1.0, labelsize=SMALL, width=0.4)
    for side in ("top", "right"):
        ax.spines[side].set_visible(True)
    p.text(x + 9.6 + size / 2, y + 9.6 + size + 3.4, f"Observed ({UNIT})", ha="center")
    p.text(x + 3.6, y + 9.6 + size / 2, "Predicted", ha="center", va="center", rotation=90)
    p.heading(x + 29.6, y + 9.4, "Main model")
    p.text(x + 29.6, y + 12.7, r"$\hat{c} = f_y \cdot \hat{z}$", size=C["formula_pt"])
    p.text(x + 29.6, y + 16.6, "$f_y$: annual scaling\nfactor of the network;\n$\\hat{z}$: random forest\nland-use regression;\n"
                               f"{len(months)} station-months,\n{len(STUDY['seeds'])} seeds averaged")
    p.text(x + 3.0, y + 33.0, "Each held-out station is left out of\nboth $f_y$ and the forest in its fold")
    p.heading(x + 3.0, y + 38.6, "Baseline")
    p.text(x + 3.0, y + 41.7, "stepwise linear land-use regression,\nsame folds; held-out $R^2$ "
                              f"{data.value('linear_r2'):.3f} vs {data.value('loso_r2_mean'):.3f}")


def box05_surfaces(p, m):
    (x, w), y = BOX5, ROW3[0]
    p.panel(x, ROW3, w, "05", "Validation and surfaces")
    p.field(x + 1.5, y + INNER_Y, w - 3, ROW3[1] - INNER_LOSS)
    tw, th = 23.6, 12.6                                      # small maps, two columns and two rows
    x1, y1 = x + 3.7, y + 9.0
    x2, y2 = x1 + tw + 3.3, y1 + th + 7.6
    for xi, yi, label in ((x1, y1, "Station held out; factors\nand forest refitted"), (x2, y1, "Errors by ring\nand station type"),
                          (x1, y2, "Winter and summer\nmeans"), (x2, y2, f"{N_MONTHS} monthly surfaces\n(three shown)")):
        p.text(xi + tw / 2, yi + th + 0.4, label, ha="center")
    ax = p.axes(x1, y1, tw, th)
    m.draw_stations(ax, held_out=C["held_out_station"])
    m.draw_area(ax)
    m.draw(ax)
    ax = p.axes(x2, y1, tw, th)
    m.draw_stations(ax, C["station_pt2"]["rings"], {"traffic": "black", "background": "white"}, edge="black", lw=0.35)
    m.draw_rings(ax, lw=0)
    m.draw(ax)
    half = (tw - 0.8) / 2
    for j, season in enumerate(("winter", "summer")):
        m.draw(p.axes(x1 + j * (half + 0.8), y2, half, th), m.surface(season), NO2, NO2_NORM, lw=0.4)
    step, width = 0.27, tw - 0.8
    aspect, _ = m.stack_shape(3, step)
    m.draw_stack(p.axes(x2 + 0.4, y2 + th - width * aspect, width, width * aspect),
                 [(m.crop(data.month_surface(*month)), NO2, NO2_NORM, None, None) for month in C["stack_months"]], step)


def box06_residents(p, m):
    (x, w), y, extent, width = BOX6, ROW3[0] + INNER_Y, C["population_window"], C["linkage_window_w"]
    p.panel(x, ROW3, w, "06", "Population linkage")
    field_h = ROW3[1] - INNER_LOSS
    p.field(x + 1.5, y, w - 3, field_h)
    window = box(*extent)
    sections = gpd.read_file(data.DERIVED / "figures" / "sections_example.gpkg")
    sections["density"] = sections["residents"] / (sections.area / 1e6)
    near = m.municipalities[m.municipalities.intersects(window)]
    gap, h = 4.2, width * (extent[3] - extent[1]) / (extent[2] - extent[0])
    below, last_line = 6.6, 3.2                              # from the maps to the last line of text, and its height
    x += (w - 2 * width - gap) / 2
    y += max(1.2, (field_h - (h + below + last_line)) / 2)
    left, right = p.window(x, y, width, extent), p.window(x + width + gap, y, width, extent)
    sections.clip(window).plot(ax=left, column="density", cmap=POPULATION_COLORS, norm=POPULATION_NORM, lw=0.25, edgecolor="#4a4a4a", zorder=2)
    draw_residents(right, data.residents_10m(extent), 10, extent)
    for ax in (left, right):
        near.boundary.plot(ax=ax, color="#000000", lw=0.8, zorder=5)
        ax.set_xlim(extent[0], extent[2])
        ax.set_ylim(extent[1], extent[3])
    p.arrow((x + width + 0.6, y + h / 2), (x + width + gap - 0.6, y + h / 2), lw=0.8, size=1.3)
    p.text(x + width / 2, y + h + 0.5, "Census sections", ha="center")
    p.text(x + width + gap + width / 2, y + h + 0.5, "Residents on\n10 m pixels", ha="center")
    p.heading(BOX6[0] + w / 2, y + h + below, f"{int(data.value('pop_included')):,} residents (end-2023)", ha="center")


def box07_metrics(p, m):
    (x, w), y = BOX7, ROW3[0]
    p.panel(x, ROW3, w, "07", "Exposure metrics")
    p.field(x + 1.5, y + INNER_Y, w - 3, ROW3[1] - INNER_LOSS)
    mw, mh = 20.0, 14.6
    m.draw(p.axes(x + 3.2, y + 9.0, mw, mh), m.surface("four_year"), NO2, NO2_NORM)
    ny, nx = data.SHAPE_100M
    residents = data.residents_10m().reshape(ny, 10, nx, 10).sum(axis=(1, 3))
    ax = p.axes(x + w - 3.2 - mw, y + 9.0, mw, mh)
    g = data.GRID
    draw_residents(ax, residents, 100, (g["xmin"], g["ymin"], g["xmax"], g["ymax"]))
    m.draw(ax)
    p.text(x + 3.2 + mw / 2, y + 9.0 + mh + 0.4, "Concentration", ha="center")
    p.text(x + w - 3.2 - mw / 2, y + 9.0 + mh + 0.4, "Resident density", ha="center")
    for k, (short, long) in enumerate((("AM", "area mean over 10 m pixels"), ("PWE", "population-weighted exposure"))):
        p.heading(x + 3.0, y + 27.6 + k * 3.0, short)
        p.text(x + 11.0, y + 27.6 + k * 3.0, long)
    p.heading(x + w / 2, y + 34.2, "PWE − AM = B$_1$ + B$_2$ + W", ha="center")
    for k, (short, long) in enumerate((("B$_1$", "between rings"), ("B$_2$", "between municipalities in a ring"), ("W", "within municipalities"))):
        p.text(x + 3.0, y + 37.9 + k * 2.85, short)
        p.text(x + 11.0, y + 37.9 + k * 2.85, long)


def box08_support(p, m):
    (x, w), y, h = BOX8, ROW4[0], C["support_map_h"]
    p.panel(x, ROW4, w, "08", "Support experiments")
    p.field(x + 1.5, y + INNER_Y, w - 3, ROW4[1] - INNER_LOSS)
    width = (w - 3 - 2.2 - 1.6) / 2
    for k, (grid, label) in enumerate(((m.surface("four_year"), "100 m"), (m.mean_1km(), "1 km"))):
        xk = 2.6 + k * (width + 1.6)
        m.draw(p.axes(xk, y + 9.0, width, h), grid, NO2, NO2_NORM, lw=0.4)
        p.text(xk + width / 2, y + 9.0 + h + 0.3, label, ha="center")
    n_urban = len(m.stations.query("station_type == 'background' and station_area == 'urban'"))
    y += 9.0 + h + 3.6
    for head, body in (("1 km aggregation", "100 m surface averaged to 1 km"), ("Background-station means", f"{n_urban} urban background stations"),
                       ("Station resampling", f"{STUDY['exposure']['station_resamples']} draws, factor and forest refitted")):
        p.heading(2.8, y, head)
        p.text(2.8, y + 3.0, body)
        y += 6.2


def box09_findings(p, m):
    (x, w), y = BOX9, ROW4[0]
    p.panel(x, ROW4, w, "09", "Main findings")
    w1, w2 = C["cols"]["findings"]
    w3 = w - 3 - w1 - w2 - 2 * 1.5
    x1 = x + 1.5
    x2 = x1 + w1 + 1.5
    x3 = x2 + w2 + 1.5
    for xi, wi in ((x1, w1), (x2, w2), (x3, w3)):
        p.field(xi, y + INNER_Y, wi, ROW4[1] - INNER_LOSS)

    # four-year mean with the observed means of the stations
    h, c = C["findings_map_h"], CFG["concentration"]
    ax = p.axes(x1 + 0.8, y + 9.0, w1 - 1.6, h)
    colors = {k: NO2(NO2_NORM(v)) for k, v in data.station_means().items()}
    m.draw_stations(ax, C["station_pt2"]["findings"], colors, by="sensor_id", edge="black", lw=0.4)
    m.draw(ax, m.surface("four_year"), NO2, NO2_NORM, lw=0.6)
    n, y_bar = len(c["colors"]), y + 9.0 + h + 0.4
    cw = (w1 - 9.0) / n
    x_bar = x1 + (w1 - n * cw) / 2
    for k, color in enumerate(c["colors"]):
        p.rectangle(x_bar + k * cw, y_bar, cw, 1.7, fc=color, ec="#555555", lw=0.3, zorder=5)
    for k, b in enumerate(c["breaks"], start=1):
        p.text(x_bar + k * cw, y_bar + 2.0, f"{b:g}", ha="center")
    p.text(x1 + w1 / 2, y_bar + 5.0, f"Four-year mean NO$_2$ ({UNIT});\nleave-one-station-out $R^2$ = {data.value('loso_r2_mean'):.3f}", ha="center")

    # AM and PWE with intervals, and the three parts of the difference
    am, pwe, diff = (data.value(f"{k}_four_year_study_area") for k in ("am", "pwe", "diff"))
    parts = [(label, data.value(f"{k}_four_year"), CFG["fig7_1"]["colors"][k]) for k, label in (("b1", "B$_1$"), ("b2", "B$_2$"), ("w", "W"))]
    ax = p.axes(x2 + 2.0, y + 12.6, w2 - 4.0, 13.0)
    ax.set_xlim(C["findings_xlim"])
    ax.set_ylim(0, 1)
    for key, v, level in (("am", am, 0.83), ("pwe", pwe, 0.52)):
        ends = data.interval(f"{key}_four_year_study_area")
        ax.plot(ends, [level, level], color=COLOR["interval"], lw=0.6, zorder=2)
        for e in ends:
            ax.plot([e, e], [level - 0.07, level + 0.07], color=COLOR["interval"], lw=0.6, zorder=2)
        ax.scatter([v], [level], s=14, c="#000000", zorder=4, linewidths=0)
        ax.text(ends[0] - 0.35, level, f"{key.upper()} {v:.1f}", ha="right", va="center", fontsize=SMALL, color=COLOR["ink"])
        ax.plot([v, v], [0.08, level], color="#9a9a9a", lw=0.4, ls=(0, (2, 1.5)), zorder=1)
    left, x_label = am, x2 + 2.4
    for label, v, color in parts:
        ax.add_patch(Rectangle((left, 0.08), v, 0.16, fc=color, ec="white", lw=0.3, zorder=3))
        left += v
        p.rectangle(x_label, y + 26.85, 1.8, 1.8, fc=color, ec="none", zorder=3)
        p.text(x_label + 2.3, y + 27.75, f"{label} {v:.1f}", va="center")
        x_label += 12.0
    p.text(x2 + w2 / 2, y + 9.2, f"Four-year means ({UNIT})", ha="center")
    p.heading(x2 + w2 / 2, y + 30.0, f"PWE − AM = {diff:.1f} {UNIT}", ha="center")
    lo, hi = data.interval("diff_four_year_study_area")
    p.text(x2 + w2 / 2, y + 33.9, f"95% interval {lo:.1f} to {hi:.1f}\n({STUDY['exposure']['station_resamples']} station resamples)", ha="center")

    # residents above 20 by year
    share, last = [data.value(f"pop_share_above_20_year_{year}_study_area_pct") for year in YEARS], len(YEARS) - 1
    ax = p.chart(x3 + 6.8, y + 17.6, w3 - 9.4, 16.8)
    ax.plot(range(len(YEARS)), share, color=TYPE_COLORS["traffic"], lw=1.0, marker="o", ms=2.6, mec="black", mew=0.4, clip_on=False, zorder=4)
    ax.text(0.15, share[0], f"{share[0]:.1f}", ha="left", va="bottom", fontsize=SMALL, color=COLOR["ink"])
    ax.text(last - 0.1, share[-1] - 0.6, f"{share[-1]:.1f}", ha="right", va="top", fontsize=SMALL, color=COLOR["ink"])
    ax.set(xlim=(-0.4, last + 0.4), ylim=C["share_ylim"], xticks=range(len(YEARS)), yticks=C["share_yticks"],
           xticklabels=[str(YEARS[0]), *[""] * (last - 1), str(YEARS[-1])])
    ax.tick_params(length=1.8, pad=1.2, labelsize=SMALL, width=0.4)
    p.text(x3 + w3 / 2, y + 9.2, f"Residents above\n20 {UNIT} (%)", ha="center")


def arrows(p):
    """Which step uses the results of which."""
    e = 0.45                                                 # distance of an arrow from the boxes
    middle = {k: x + w / 2 for k, (x, w) in {2: BOX2, 3: BOX3, 5: BOX5, 6: BOX6, 8: BOX8}.items()}
    top, bus, end = sum(ROW1) + e, sum(ROW1) + gap12 * C["bus_fraction"], ROW2[0] - e
    stem = (middle[2] + middle[3]) / 2
    p.line([stem, stem], [top, bus], lw=1.0, solid_capstyle="butt")
    p.line([middle[2], middle[3]], [bus, bus], lw=1.0, solid_capstyle="projecting")
    for k in (2, 3):
        p.arrow((middle[k], bus), (middle[k], end), size=1.4)
    y = ROW2[0] + ROW2[1] / 2
    p.arrow((sum(BOX2) + e, y), (BOX3[0] - e, y))
    p.arrow((sum(BOX3) + e, y), (BOX4[0] - e, y))
    y0, y1 = sum(ROW2) + e, ROW3[0] - e
    p.arrow((middle[6], y0), (middle[6], y1))
    p.text(middle[6] + 1.6, (y0 + y1) / 2, "10 m pixels", va="center")
    p.arrow((middle[5], y0), (middle[5], y1))
    y = ROW3[0] + ROW3[1] / 2
    p.arrow((sum(BOX6) + e, y), (BOX7[0] - e, y))
    p.text(sum(BOX6) + GAP / 2, y - 2.2, "residents", ha="center", va="bottom", rotation=90)
    p.arrow((BOX5[0] - e, y), (sum(BOX7) + e, y))
    p.text(sum(BOX7) + GAP / 2, y - 2.2, "100 m surfaces", ha="center", va="bottom", rotation=90)
    y0, y1, x = sum(ROW3) + e, ROW4[0] - e, BOX7[0] + C["chain_offset"]
    p.arrow((x, y0), (x, (y0 + y1) / 2), (middle[8], (y0 + y1) / 2), (middle[8], y1), size=1.4)
    y = ROW4[0] + ROW4[1] / 2
    p.arrow((sum(BOX8) + e, y), (BOX9[0] - e, y))


def draw():
    p, m = Page(), Maps()
    box01_data(p, m)
    box02_target(p, m)
    box03_predictors(p, m)
    box04_model(p)
    box05_surfaces(p, m)
    box06_residents(p, m)
    box07_metrics(p, m)
    box08_support(p, m)
    box09_findings(p, m)
    arrows(p)
    save(p.fig, "fig4_1_workflow")


if __name__ == "__main__":
    draw()
