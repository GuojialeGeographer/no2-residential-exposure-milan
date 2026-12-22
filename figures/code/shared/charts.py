"""Parts of the statistical charts: legend on top, panel letters, 95 % intervals, beeswarm."""
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.transforms import ScaledTranslation

from .style import CFG, FS, INK, PAPER, TITLE_FS, UNIT, dash, pt

T = CFG["chart"]
GRAY = T["interval"]["color"]


def grid(ax, axis):
    ax.grid(axis=axis, color=T["grid"]["color"], lw=T["grid"]["lw"], zorder=0)
    ax.set_axisbelow(True)


def ref_line(spec):
    """Line style of a block with color, lw and dash."""
    return dict(color=spec["color"], lw=spec["lw"], ls=dash(spec["dash"]))


def top_legend(fig, handles, columns=None, **kw):
    """Legend centered at the upper edge of the figure, in one row unless columns is given."""
    L = T["legend"]
    opt = {"columnspacing": L["columnspacing"], "handlelength": L["handlelength"], **kw}
    height_mm = fig.get_size_inches()[1] * 25.4
    fig.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, 1 - L["top_mm"] / height_mm), ncol=columns or len(handles),
               frameon=False, borderaxespad=0, **opt)


def panel_label(ax, letter, dx_mm=T["panel_label_mm"][0], dy_mm=T["panel_label_mm"][1]):
    """(a), (b) ... in bold at the upper left corner of the axes."""
    offset = ScaledTranslation(dx_mm / 25.4, dy_mm / 25.4, ax.figure.dpi_scale_trans)
    ax.text(0.0, 1.0, f"({letter})", transform=ax.transAxes + offset, ha="left", va="bottom", fontsize=TITLE_FS, fontweight="bold")


def no_y_axis(ax):
    """Row labels without axis line and tick marks."""
    ax.tick_params(axis="y", length=0)
    ax.spines["left"].set_visible(False)


def year_axis(ax, years, pad):
    ax.set_xlim(years[0] - pad, years[-1] + pad)
    ax.set_xticks(years)
    ax.tick_params(axis="x", length=0, pad=T["tick_pad_pt"])


def h_interval(ax, limits, y, zorder=4):
    """Horizontal 95 % interval with caps."""
    _interval(ax, limits, [y, y], "|", zorder, horizontal=True)


def v_interval(ax, limits, x, zorder=4):
    _interval(ax, limits, [x, x], "_", zorder, horizontal=False)


def _interval(ax, limits, at, cap, zorder, horizontal):
    xy = (list(limits), at) if horizontal else (at, list(limits))
    lw = T["interval"]["lw"]
    ax.plot(*xy, color=GRAY, lw=lw, zorder=zorder, solid_capstyle="butt")
    ax.plot(*xy, ls="none", marker=cap, ms=pt(T["interval"]["cap_mm"]), mew=lw, color=GRAY, zorder=zorder)


def interval_handle(label, **kw):
    return Line2D([], [], color=GRAY, lw=T["interval"]["lw"], label=label, **kw)


def dot_handle(filled, label, size, edge_lw, line_lw=0, marker="o"):
    """Legend entry of an open (AM) or filled (PWE) symbol in black."""
    line = dict(color=INK, lw=line_lw) if line_lw else dict(ls="none")
    return Line2D([], [], marker=marker, mfc=INK if filled else PAPER, mec=INK, mew=edge_lw, ms=size, label=label, **line)


def limit_name(ax, value, xy, offset_mm, coords, ha, va):
    """Name of an annual limit or guideline next to its reference line."""
    ax.annotate(CFG["threshold_names"][value], xy, xycoords=coords, xytext=(pt(offset_mm[0]), pt(offset_mm[1])),
                textcoords="offset points", ha=ha, va=va, fontsize=FS, color=T["threshold_text"]["color"])


def annual_limits(ax):
    """Reference lines at 20 and 10 in the monthly charts; returns their legend entries. They are annual limits, shown for
    orientation only."""
    handles = []
    for line in T["annual_limits"]:
        ax.axhline(line["value"], **ref_line(line), zorder=2)
        handles.append(Line2D([], [], **ref_line(line), label=CFG["threshold_names"][line["value"]]))
    return handles


def swarm_offsets(values, point_mm, mm_per_unit, max_half_width_mm):
    """Beeswarm: sideways offset (mm) of each point so that points of a diameter do not overlap.

    The points are placed in the order of their values, each as close to the center line as possible.
    """
    v = np.asarray(values, float) * mm_per_unit
    placed, offsets = [], np.zeros(len(v))
    for i in np.argsort(v, kind="mergesort"):
        near = [(px, py) for px, py in placed if abs(py - v[i]) < point_mm]
        candidates = {0.0}
        for px, py in near:
            dx = np.sqrt(max(point_mm ** 2 - (py - v[i]) ** 2, 0.0))
            candidates |= {px + dx, px - dx}
        candidates = sorted(candidates, key=lambda c: (abs(c), c))
        c = next(c for c in candidates if all((c - px) ** 2 + (v[i] - py) ** 2 >= point_mm ** 2 - 1e-6 for px, py in near))
        if abs(c) > max_half_width_mm:
            raise ValueError("the points do not fit in the width of the swarm; reduce point_mm in figures.yml")
        placed.append((c, v[i]))
        offsets[i] = c
    return offsets


NO2_LABEL = f"NO$_2$ ({UNIT})"
