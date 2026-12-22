"""Print layout of Figure 3.1, run by QGIS (not by the Python of this repository's environment).

fig3_1_study_area.py writes the layers and calls this script as a Processing algorithm:

    qgis_process run fig3_1_qgis_layout.py -- DATA_DIR=... OUT_DIR=... NAME=fig3_1_study_area

DATA_DIR contains layers.gpkg, landuse.tif and layout.json (texts, colors and sizes from figures.yml). Results in OUT_DIR: NAME.pdf, NAME.png,
and qgis/NAME.qgz (project) and qgis/NAME.qpt (layout template). All positions on the page are in millimeters from the upper left corner.
"""
import json
import os

from qgis.core import (
    Qgis, QgsCategorizedSymbolRenderer, QgsCoordinateReferenceSystem, QgsCoordinateTransform, QgsFillSymbol, QgsLayerTree,
    QgsLayoutExporter, QgsLayoutItemLabel, QgsLayoutItemLegend, QgsLayoutItemMap, QgsLayoutItemMapGrid, QgsLayoutItemPolygon,
    QgsLayoutItemPolyline, QgsLayoutItemScaleBar, QgsLayoutMeasurement, QgsLayoutPoint, QgsLayoutRenderContext, QgsLayoutSize,
    QgsLegendRenderer, QgsLegendStyle, QgsLineSymbol, QgsMapLayerLegendUtils, QgsMarkerSymbol, QgsNullSymbolRenderer,
    QgsPalLayerSettings, QgsPalettedRasterRenderer, QgsPrintLayout, QgsProcessingAlgorithm, QgsProcessingException,
    QgsProcessingOutputString, QgsProcessingParameterString, QgsProject, QgsProperty, QgsRasterLayer, QgsReadWriteContext, QgsRectangle,
    QgsRendererCategory, QgsRuleBasedLabeling, QgsSimpleLineSymbolLayer, QgsSimpleMarkerSymbolLayer, QgsSingleSymbolRenderer,
    QgsSymbolLayer, QgsTextBufferSettings, QgsTextFormat, QgsUnitTypes, QgsVectorLayer, QgsVectorLayerSimpleLabeling,
)
from qgis.PyQt.QtCore import QPointF, Qt
from qgis.PyQt.QtGui import QColor, QFont, QFontDatabase, QPolygonF

MM = QgsUnitTypes.LayoutMillimeters
GRID = QgsLayoutItemMapGrid


def line(color, width, cap="round"):
    return QgsLineSymbol.createSimple({"line_color": color, "line_width": str(width), "capstyle": cap, "joinstyle": "round"})


def cased_line(style):
    """Colored line on a wider white line."""
    symbol = line(style["casing"], style["casing_mm"])
    symbol.appendSymbolLayer(QgsSimpleLineSymbolLayer(QColor(style["core"]), style["core_mm"]))
    symbol.symbolLayer(1).setPenCapStyle(Qt.RoundCap)
    symbol.symbolLayer(1).setPenJoinStyle(Qt.RoundJoin)
    return symbol


def fill(color, outline, width):
    return QgsFillSymbol.createSimple({"color": color, "outline_color": outline, "outline_width": str(width)})


def single(symbol):
    return QgsSingleSymbolRenderer(symbol)


def page_position(map_item, x, y):
    """Position on the page of a point given in the coordinates of the map."""
    e = map_item.extent()
    return (map_item.pos().x() + (x - e.xMinimum()) / e.width() * map_item.rect().width(),
            map_item.pos().y() + (e.yMaximum() - y) / e.height() * map_item.rect().height())


class StudyAreaLayout(QgsProcessingAlgorithm):
    def name(self):
        return "fig3_1_study_area_layout"

    def displayName(self):
        return "Layout of Figure 3.1"

    def createInstance(self):
        return StudyAreaLayout()

    def initAlgorithm(self, config=None):
        for p in ("DATA_DIR", "OUT_DIR", "NAME"):
            self.addParameter(QgsProcessingParameterString(p, p))
        self.addOutput(QgsProcessingOutputString("PNG", "png"))

    def processAlgorithm(self, parameters, context, feedback):
        self.data_dir, out_dir, name = (self.parameterAsString(parameters, p, context) for p in ("DATA_DIR", "OUT_DIR", "NAME"))
        with open(os.path.join(self.data_dir, "layout.json"), encoding="utf-8") as f:
            self.S = json.load(f)
        self.FS, self.crs = self.S["font_pt"], QgsCoordinateReferenceSystem(self.S["crs"])
        if self.S["font"] not in QFontDatabase().families():
            raise QgsProcessingException(f"QGIS does not find the font {self.S['font']}")
        self.project = QgsProject.instance()
        self.project.clear()
        self.project.setCrs(self.crs)
        self.layout = QgsPrintLayout(self.project)
        self.layout.initializeDefaults()
        self.layout.setName(name)
        page = self.layout.pageCollection().pages()[0]
        page.setPageSize(QgsLayoutSize(self.S["page_w_mm"], 150.0, MM))

        self.main_layers()
        self.locator_layers()
        main = self.main_map()
        self.locator_maps()
        height = self.legend(main)
        page.setPageSize(QgsLayoutSize(self.S["page_w_mm"], height, MM))
        self.export(out_dir, name)
        feedback.pushInfo(f"QGIS {Qgis.QGIS_VERSION}; scale 1:{main.scale():.0f}; page {self.S['page_w_mm']} x {height} mm; font {self.S['font']}")
        return {"PNG": os.path.join(out_dir, name + ".png")}

    # ------------------------------------------------------------ layers
    def layer(self, name, title, renderer):
        v = QgsVectorLayer(f"{os.path.join(self.data_dir, 'layers.gpkg')}|layername={name}", title, "ogr")
        if not v.isValid():
            raise QgsProcessingException(f"Layer {name} cannot be read")
        self.project.addMapLayer(v, False)
        v.setRenderer(renderer)
        return v

    def text_format(self, size, color, bold=False, italic=False, halo=0.0):
        font = QFont(self.S["font"])
        font.setBold(bold)
        font.setItalic(italic)
        t = QgsTextFormat()
        t.setFont(font)
        t.setSize(size)
        t.setSizeUnit(QgsUnitTypes.RenderPoints)
        t.setColor(QColor(color))
        if bold or italic:
            t.setNamedStyle("Bold" if bold else "Italic")
        if halo:
            b = QgsTextBufferSettings()
            b.setEnabled(True)
            b.setSize(halo)
            b.setSizeUnit(QgsUnitTypes.RenderMillimeters)
            b.setColor(QColor("#ffffff"))
            t.setBuffer(b)
        return t

    def main_layers(self):
        """Layers of the main map; self.main lists them from top to bottom."""
        S, T, color = self.S, self.S["texts"], self.S["colors"]
        self.landuse = QgsRasterLayer(os.path.join(self.data_dir, "landuse.tif"), "Land use")
        if not self.landuse.isValid():
            raise QgsProcessingException("landuse.tif cannot be read")
        values = [QgsPalettedRasterRenderer.Class(v, QColor(c), label) for v, c, label in T["landuse"]]
        values.append(QgsPalettedRasterRenderer.Class(0, QColor(255, 255, 255, 0), ""))
        self.landuse.setRenderer(QgsPalettedRasterRenderer(self.landuse.dataProvider(), 1, values))
        self.project.addMapLayer(self.landuse, False)

        self.province = self.layer("province_line", "Province", single(line(color["province"], 0.22)))
        self.municipality = self.layer("municipality_line", T["municipality"], single(line(color["municipality"], 0.09)))
        dashed = line("#ffffff", 0.55)                        # dashed black line on a half-transparent white one
        dashed.symbolLayer(0).setColor(QColor(255, 255, 255, 150))
        dashed.appendSymbolLayer(QgsSimpleLineSymbolLayer(QColor("#000000"), 0.28))
        d = dashed.symbolLayer(1)
        d.setUseCustomDashPattern(True)
        d.setCustomDashVector([1.4, 0.8])
        d.setCustomDashPatternUnit(QgsUnitTypes.RenderMillimeters)
        d.setPenCapStyle(Qt.FlatCap)
        self.first_ring = self.layer("first_ring_line", T["first_ring"], single(dashed))
        self.core = self.layer("core_line", "City of Milan (core)", single(line("#000000", 0.3)))
        self.outline = self.layer("study_area_line", "Metropolitan City of Milan", single(line("#000000", 0.42)))
        self.rivers = self.layer("rivers", T["rivers"], single(line(color["river"], 0.32)))
        self.roads = self.layer("roads", "Roads", QgsCategorizedSymbolRenderer("kind", [
            QgsRendererCategory("trunk_primary", cased_line(S["roads"]["trunk_primary"]), "Trunk and primary road"),
            QgsRendererCategory("motorway", cased_line(S["roads"]["motorway"]), "Motorway")]))
        self.roads.renderer().setUsingSymbolLevels(True)      # all white lines first, so that they do not cut other roads
        outside = self.layer("motorways_outside", "Motorways outside", single(line(color["motorway_outside"], 0.3)))
        leader = line("#ffffff", 0.48)
        leader.appendSymbolLayer(QgsSimpleLineSymbolLayer(QColor("#161616"), 0.17))
        leaders = self.layer("number_leaders", "Station number leaders", single(leader))
        self.stations = self.station_layer()
        names = self.name_layer()
        self.main = [names, self.stations, leaders, self.outline, self.core, self.first_ring, self.roads, self.rivers, self.municipality,
                     outside, self.province, self.landuse]

    def station_layer(self):
        T, t, b = self.S["texts"], self.S["symbols"]["traffic"], self.S["symbols"]["background"]
        triangle = QgsMarkerSymbol.createSimple({"name": "triangle", "color": t["fill"], "outline_color": t["outline"],
                                                 "outline_width": str(t["outline_mm"]), "size": str(t["size_mm"]), "joinstyle": "miter"})
        triangle.setDataDefinedSize(QgsProperty.fromExpression(f'CASE WHEN "small" = 1 THEN {t["small_size_mm"]} ELSE {t["size_mm"]} END'))
        triangle.symbolLayer(0).setStrokeWidth(t["outline_mm"])
        triangle.symbolLayer(0).setDataDefinedProperty(QgsSymbolLayer.PropertyStrokeWidth, QgsProperty.fromExpression(
            f'CASE WHEN "small" = 1 THEN {t["small_outline_mm"]} ELSE {t["outline_mm"]} END'))
        circle = QgsMarkerSymbol.createSimple({"name": "circle", "color": "#ffffff", "outline_style": "no", "size": str(b["halo_size_mm"])})
        circle.appendSymbolLayer(QgsSimpleMarkerSymbolLayer.create({"name": "circle", "color": b["fill"], "outline_color": b["outline"],
                                                                    "outline_width": str(b["outline_mm"]), "size": str(b["size_mm"])}))
        stations = self.layer("stations", "Stations", QgsCategorizedSymbolRenderer("station_type", [
            QgsRendererCategory("traffic", triangle, T["traffic"]), QgsRendererCategory("background", circle, T["background"])]))
        s = self.fixed_labels("number", QgsProperty.fromField("label_x"), QgsProperty.fromField("label_y"), QgsProperty.fromField("label_align"))
        s.setFormat(self.text_format(self.FS, "#000000", bold=True, halo=0.40))
        stations.setLabeling(QgsVectorLayerSimpleLabeling(s))
        stations.setLabelsEnabled(True)
        return stations

    def name_layer(self):
        """Names of provinces, rivers and the exclave, centered at their points and turned by the column rot."""
        names = self.layer("names", "Names", QgsNullSymbolRenderer())
        color, root = self.S["colors"], QgsRuleBasedLabeling.Rule(QgsPalLayerSettings())
        for kind, style in (("exclave", self.text_format(self.FS, "#000000", italic=True)),
                            ("province", self.text_format(self.FS, color["province_label"])),
                            ("river", self.text_format(self.FS, color["river"], italic=True, halo=0.5))):
            s = self.fixed_labels("name", QgsProperty.fromExpression("$x"), QgsProperty.fromExpression("$y"), QgsProperty.fromValue("Center"))
            s.quadOffset = QgsPalLayerSettings.QuadrantOver
            s.multilineAlign = QgsPalLayerSettings.MultiCenter
            p = s.dataDefinedProperties()
            p.setProperty(QgsPalLayerSettings.LabelRotation, QgsProperty.fromExpression('-"rot"'))
            s.setDataDefinedProperties(p)
            s.setFormat(style)
            rule = QgsRuleBasedLabeling.Rule(s)
            rule.setFilterExpression(f"kind = '{kind}'")
            root.appendChild(rule)
        names.setLabeling(QgsRuleBasedLabeling(root))
        names.setLabelsEnabled(True)
        return names

    @staticmethod
    def fixed_labels(field, x, y, align):
        """Label settings with a given position for every label."""
        s = QgsPalLayerSettings()
        s.fieldName = field
        s.placement = Qgis.LabelPlacement.OverPoint
        s.displayAll = True
        p = s.dataDefinedProperties()
        p.setProperty(QgsPalLayerSettings.PositionX, x)
        p.setProperty(QgsPalLayerSettings.PositionY, y)
        p.setProperty(QgsPalLayerSettings.Hali, align)
        p.setProperty(QgsPalLayerSettings.Vali, QgsProperty.fromValue("Half"))
        s.setDataDefinedProperties(p)
        return s

    def locator_layers(self):
        color = self.S["colors"]
        self.regions = self.layer("regions", "Regions of Italy", QgsCategorizedSymbolRenderer("is_lombardy", [
            QgsRendererCategory(0, fill(color["italy_rest"], "#ffffff", 0.08), "Italy"),
            QgsRendererCategory(1, fill(color["lombardy"], "#3a3a3a", 0.18), "Lombardy")]))
        self.study_area = self.layer("study_area", "Study area", single(fill(color["study_area"], "#3a3a3a", 0.15)))
        self.lombardy = self.layer("lombardy_provinces", "Provinces of Lombardy", single(fill(color["lombardy"], "#ffffff", 0.15)))

    # ------------------------------------------------------------ items of the layout
    def add_text(self, text, x, y, w, h, style, align=Qt.AlignLeft):
        label = QgsLayoutItemLabel(self.layout)
        label.setText(text)
        label.setTextFormat(style)
        label.attemptMove(QgsLayoutPoint(x, y, MM))
        label.attemptResize(QgsLayoutSize(w, h, MM))
        label.setHAlign(align)
        label.setVAlign(Qt.AlignVCenter)
        label.setMarginX(0)
        label.setMarginY(0)
        self.layout.addLayoutItem(label)

    def add_north(self, x, y, height, half_width):
        """N above a narrow arrow; x = its axis, y = top of the letter."""
        self.add_text("N", x - 2.0, y, 4.0, 2.9, self.text_format(self.FS, "#000000", bold=True), align=Qt.AlignHCenter)
        top, foot, notch = y + 3.0, y + 3.0 + height, y + 3.0 + height * 0.74
        for side, color in ((1, "#000000"), (-1, "#ffffff")):
            half = QgsLayoutItemPolygon(QPolygonF([QPointF(x, top), QPointF(x + side * half_width, foot), QPointF(x, notch)]), self.layout)
            half.setSymbol(QgsFillSymbol.createSimple({"color": color, "outline_color": "#000000", "outline_width": "0.15", "joinstyle": "miter"}))
            self.layout.addLayoutItem(half)

    def add_scalebar(self, map_item, x, y, km, segments=1, centered=False):
        """Returns the lower edge. centered: x is the middle of the bar instead of its left end."""
        bar = QgsLayoutItemScaleBar(self.layout)
        bar.setStyle("Line Ticks Up")
        bar.setLinkedMap(map_item)
        bar.setUnits(QgsUnitTypes.DistanceKilometers)
        bar.setUnitLabel("km")
        bar.setNumberOfSegmentsLeft(0)
        bar.setNumberOfSegments(segments)
        bar.setUnitsPerSegment(km)
        bar.setHeight(0.9)
        bar.setTextFormat(self.text_format(self.FS, self.S["colors"]["ink"]))
        bar.setLabelBarSpace(0.7)
        bar.setBoxContentSpace(0.3)
        bar.setLineWidth(0.2)
        bar.setBackgroundEnabled(False)
        bar.setFrameEnabled(False)
        self.layout.addLayoutItem(bar)
        bar.attemptMove(QgsLayoutPoint(x, y, MM))
        bar.update()
        if centered:
            bar.attemptMove(QgsLayoutPoint(x - bar.rect().width() / 2, y, MM))
        return y + bar.minimumSize().height()

    def add_arrow(self, x0, y0, x1, y1):
        arrow = QgsLayoutItemPolyline(QPolygonF([QPointF(x0, y0), QPointF(x1, y1)]), self.layout)
        arrow.setSymbol(line("#000000", 0.3, cap="flat"))
        arrow.setEndMarker(QgsLayoutItemPolyline.ArrowHead)
        arrow.setArrowHeadWidth(1.7)
        arrow.setArrowHeadFillColor(QColor("#000000"))
        arrow.setArrowHeadStrokeColor(QColor("#000000"))
        arrow.setArrowHeadStrokeWidth(0.1)
        self.layout.addLayoutItem(arrow)

    def add_map(self, x, y, w, h, crs, extent, layers, frame=False):
        m = QgsLayoutItemMap(self.layout)
        m.attemptMove(QgsLayoutPoint(x, y, MM))
        m.attemptResize(QgsLayoutSize(w, h, MM))
        m.setCrs(crs)
        m.setExtent(extent)
        m.setLayers(layers)
        m.setKeepLayerSet(True)
        m.setFrameEnabled(frame)
        if frame:
            m.setFrameStrokeWidth(QgsLayoutMeasurement(0.2, MM))
            m.setBackgroundColor(QColor("#ffffff"))
        else:
            m.setBackgroundEnabled(False)
        self.layout.addLayoutItem(m)
        return m

    def main_map(self):
        S, box, (cx, cy) = self.S, self.S["map_mm"], self.S["center"]
        hw, hh = box["w"] / 1000 * S["scale"] / 2, box["h"] / 1000 * S["scale"] / 2
        m = self.add_map(box["x"], box["y"], box["w"], box["h"], self.crs, QgsRectangle(cx - hw, cy - hh, cx + hw, cy + hh), self.main, frame=True)
        g = GRID("graticule", m)                              # ticks and labels every 15' of longitude and 10' of latitude
        m.grids().addGrid(g)
        g.setCrs(QgsCoordinateReferenceSystem("EPSG:4326"))
        g.setIntervalX(0.25)
        g.setIntervalY(1.0 / 6.0)
        g.setStyle(GRID.FrameAnnotationsOnly)
        g.setAnnotationEnabled(True)
        g.setAnnotationFormat(GRID.DegreeMinutePadded)
        g.setAnnotationPrecision(0)
        for side, show in ((GRID.Left, GRID.LatitudeOnly), (GRID.Bottom, GRID.LongitudeOnly), (GRID.Top, GRID.HideAll), (GRID.Right, GRID.HideAll)):
            g.setAnnotationPosition(GRID.OutsideMapFrame, side)
            g.setAnnotationDisplay(show, side)
            g.setFrameDivisions(show, side)
        g.setAnnotationDirection(GRID.Vertical, GRID.Left)
        g.setAnnotationDirection(GRID.Horizontal, GRID.Bottom)
        g.setAnnotationFrameDistance(1.2)
        g.setAnnotationTextFormat(self.text_format(self.FS, S["colors"]["ink"]))
        g.setFrameStyle(GRID.ExteriorTicks)
        g.setFrameWidth(0.9)
        g.setFramePenSize(0.2)
        g.setFramePenColor(QColor("#000000"))
        self.add_north(*page_position(m, *S["north_xy"]), height=4.0, half_width=1.05)
        self.add_scalebar(m, *page_position(m, *S["scalebar_xy"]), 10, segments=2)
        return m

    def locator_maps(self):
        """Lombardy at the top and Italy at the bottom of the right column, each with title and scale bar, and two arrows: from Italy up to
        Lombardy and from the study area in Lombardy to the main map."""
        S, L, box = self.S, self.S["locator_mm"], self.S["map_mm"]
        middle, title_h = (L["col_x0"] + L["col_x1"]) / 2, L["title_h"]
        title = self.text_format(S["title_pt"], S["colors"]["ink"], bold=True)

        def shape(extent, width):
            """Extent with a margin of 3 %, and the height of its map."""
            w = extent.width() * 1.03
            height = round(width * extent.height() * 1.03 / w, 1)
            h, c = w * height / width, extent.center()
            return QgsRectangle(c.x() - w / 2, c.y() - h / 2, c.x() + w / 2, c.y() + h / 2), height

        w = L["lombardy_w"]
        x = middle - w / 2
        extent, h = shape(self.lombardy.extent(), w)
        lombardy = self.add_map(x, box["y"], w, h, self.crs, extent, [self.study_area, self.lombardy])
        y = box["y"] + h + 0.6
        self.add_text("Lombardy", x, y, w, title_h, title, align=Qt.AlignHCenter)
        lombardy_bottom = self.add_scalebar(lombardy, middle, y + title_h + L["gap_title_bar"], 50, centered=True)
        north_lombardy = (x + w - L["north_inset"], box["y"] + 0.2)

        # Italy in the European equal-area projection, placed so that its Lombardy is exactly below the map of Lombardy
        laea = QgsCoordinateReferenceSystem("EPSG:3035")
        to_laea = QgsCoordinateTransform(self.crs, laea, self.project)
        w = L["italy_w"]
        extent, h = shape(to_laea.transformBoundingBox(self.regions.extent()), w)
        region = next(f.geometry() for f in self.regions.getFeatures() if f["is_lombardy"] == 1)
        region.transform(to_laea)
        x = middle - (region.boundingBox().center().x() - extent.xMinimum()) / extent.width() * w
        y = box["y"] + box["h"] - (h + 0.6 + title_h + L["gap_title_bar"] + 5.0)
        italy_top = y
        italy = self.add_map(x, y, w, h, laea, extent, [self.regions])
        y += h + 0.6
        self.add_text("Italy", x + w / 2 - 15, y, 30, title_h, title, align=Qt.AlignHCenter)
        self.add_scalebar(italy, x + w / 2, y + title_h + L["gap_title_bar"], 200, centered=True)

        # QGIS draws the tip of an arrow a little beyond the end of the line (arrow_head_overshoot)
        gap, tip = L["arrow_tail_gap"], L["arrow_head_overshoot"]
        self.add_arrow(middle, italy_top - gap, middle, lombardy_bottom + L["arrow_gap"] + tip)
        area = next(self.study_area.getFeatures()).geometry()       # keep a reference: QGIS crashes if it is freed during the loop
        west = min(area.vertices(), key=lambda v: v.x())
        ax, ay = page_position(lombardy, west.x(), west.y())
        self.add_arrow(ax - gap, ay, box["x"] + box["w"] + 0.9 + tip, ay)
        self.add_north(*north_lombardy, height=3.0, half_width=0.8)
        self.add_north(x + w - L["north_inset"], italy_top + 0.2, height=3.0, half_width=0.8)

    def legend(self, main):
        """Legend in three columns below the map, and the names of the stations below it. Returns the height of the page."""
        S, T, box = self.S, self.S["texts"], self.S["map_mm"]
        self.legend_tree = root = QgsLayerTree()              # kept until the export, the legend does not own it

        def group(title, layers, new_column=False, order=None):
            """order = list of classes, for a layer that is shown by its classes only"""
            g = root.addGroup(title)
            for layer in layers:
                node = g.addLayer(layer)
                if layer in (self.landuse, self.stations, self.roads):
                    if order:
                        QgsMapLayerLegendUtils.setLegendNodeOrder(node, order)
                    QgsLegendRenderer.setNodeLegendStyle(node, QgsLegendStyle.Hidden)
            if new_column:
                g.setCustomProperty("legend/column-break", "1")

        group("Land use (DUSAF 7.0)", [self.landuse], order=list(range(1, len(T["landuse"]) + 1)))
        group("Boundaries", [self.outline, self.core, self.first_ring, self.municipality, self.province], new_column=True)
        group("NO<sub>2</sub> monitoring stations", [self.stations], new_column=True)
        group("Roads and rivers", [self.roads, self.rivers], order=[1, 0])

        legend = QgsLayoutItemLegend(self.layout)
        legend.setAutoUpdateModel(False)
        legend.model().setRootGroup(root)
        legend.setLinkedMap(main)
        legend.setLegendFilterByMapEnabled(False)
        legend.setTitle("")
        legend.setWrapString("|")
        legend.setColumnCount(3)
        legend.setSplitLayer(False)
        legend.setEqualColumnWidth(False)
        legend.setSymbolWidth(5.0)
        legend.setSymbolHeight(2.5)
        legend.setColumnSpace(7.0)
        legend.setBoxSpace(0.0)
        legend.setFrameEnabled(False)
        legend.setBackgroundEnabled(False)
        ink = S["colors"]["ink"]
        for style, text, top in ((QgsLegendStyle.Group, self.text_format(S["title_pt"], ink, bold=True), 1.6),
                                 (QgsLegendStyle.Subgroup, self.text_format(self.FS, ink), 0.6),
                                 (QgsLegendStyle.SymbolLabel, self.text_format(self.FS, ink), 0.75)):
            text.setAllowHtmlFormatting(style == QgsLegendStyle.Group)          # for the subscript of NO2
            legend.rstyle(style).setTextFormat(text)
            legend.rstyle(style).setMargin(QgsLegendStyle.Top, top)
        legend.rstyle(QgsLegendStyle.Group).setMargin(QgsLegendStyle.Bottom, 0.3)
        legend.rstyle(QgsLegendStyle.SymbolLabel).setMargin(QgsLegendStyle.Left, 1.2)
        legend.rstyle(QgsLegendStyle.Symbol).setMargin(QgsLegendStyle.Top, 0.75)
        legend.setRasterStrokeWidth(0.1)
        legend.setRasterStrokeColor(QColor("#555555"))
        legend.setDrawRasterStroke(True)
        self.layout.addLayoutItem(legend)
        y = box["y"] + box["h"] + 6.0
        legend.attemptMove(QgsLayoutPoint(box["x"], y, MM))
        legend.adjustBoxSize()

        y += QgsLegendRenderer(legend.model(), legend.legendSettings()).minimumSize().height() + 2.0
        names, per_column, row_h = T["station_names"], 4, 3.75
        for i, name in enumerate(names):
            column, row = divmod(i, per_column)
            xi, yi = box["x"] + 38 * column, y + row_h * row
            self.add_text(str(i + 1), xi, yi, 4, 3.7, self.text_format(self.FS, "#000000", bold=True), align=Qt.AlignRight)
            self.add_text(name, xi + 5.5, yi, 32.5, 3.7, self.text_format(self.FS, ink))
        return round(y + row_h * -(-len(names) // per_column) + 1.5, 1)

    # ------------------------------------------------------------ files
    def export(self, out_dir, name):
        self.project.layoutManager().addLayout(self.layout)
        for title, layers, visible in (("Study area", self.main, True), ("Locator maps", [self.study_area, self.lombardy, self.regions], False)):
            group = self.project.layerTreeRoot().addGroup(title)
            for layer in layers:
                group.addLayer(layer)
            group.setItemVisibilityChecked(visible)
        self.layout.renderContext().setFlag(QgsLayoutRenderContext.FlagLosslessImageRendering, True)
        exporter = QgsLayoutExporter(self.layout)
        pdf = QgsLayoutExporter.PdfExportSettings()
        pdf.dpi = self.S["dpi"]
        pdf.forceVectorOutput = True
        pdf.rasterizeWholeImage = False
        pdf.exportMetadata = False
        pdf.appendGeoreference = False
        pdf.textRenderFormat = Qgis.TextRenderFormat.AlwaysText
        png = QgsLayoutExporter.ImageExportSettings()
        png.dpi = self.S["dpi"]
        png.exportMetadata = False
        png.generateWorldFile = False
        path = os.path.join(out_dir, name)
        for result in (exporter.exportToPdf(path + ".pdf", pdf), exporter.exportToImage(path + ".png", png)):
            if result != QgsLayoutExporter.Success:
                raise QgsProcessingException(f"The layout could not be exported (code {result})")
        folder = os.path.join(out_dir, "qgis")
        os.makedirs(folder, exist_ok=True)
        self.layout.saveAsTemplate(os.path.join(folder, name + ".qpt"), QgsReadWriteContext())
        self.project.write(os.path.join(folder, name + ".qgz"))
