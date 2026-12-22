"""Settings, fonts, colors and output, used by every figure."""
import os
from pathlib import Path

import matplotlib as mpl

mpl.use("Agg")
import matplotlib.pyplot as plt
import yaml
from matplotlib import font_manager
from matplotlib.colors import BoundaryNorm, ListedColormap

ROOT = Path(__file__).resolve().parents[3]
OUTPUT = ROOT / "figures" / "output"                  # not under version control
CFG = yaml.safe_load((ROOT / "figures" / "code" / "figures.yml").read_text(encoding="utf-8"))
STUDY = yaml.safe_load((ROOT / "config.yml").read_text(encoding="utf-8"))

UNIT = "µg m$^{-3}$"
INK, PAPER = "#000000", "#ffffff"
WIDTH = float(CFG["width_mm"])
FS, TITLE_FS = float(CFG["font_pt"]), float(CFG["title_pt"])
FONT = os.environ.get("NO2_FONT", CFG["font"])
YEARS = STUDY["years"]
RINGS = ["urban_core", "first_ring", "outer_ring"]
REGIONS = ["study_area", *RINGS]
REGION_LABELS = {"study_area": "Study area", "urban_core": "Urban core", "first_ring": "First ring", "outer_ring": "Outer ring"}
REGION_COLORS = {"study_area": INK, **CFG["ring_colors"]}
TYPE_COLORS, TYPE_MARKERS = CFG["station_colors"], CFG["station_markers"]


def use_style():
    """Set the matplotlib defaults. matplotlib would replace a missing font silently, so this is an error here."""
    if FONT not in {f.name for f in font_manager.fontManager.ttflist}:
        raise SystemExit(f"The font '{FONT}' is not installed (or not known to matplotlib). Install it, or choose another serif font "
                         "with the environment variable NO2_FONT, for example NO2_FONT='Liberation Serif'. With another font the "
                         "figures differ from the printed ones. See figures/README.md.")
    lw = CFG["axis_lw"]
    mpl.rcParams.update({
        "font.family": "serif", "font.serif": [FONT], "font.size": FS,
        "mathtext.fontset": "custom", "mathtext.rm": FONT, "mathtext.it": f"{FONT}:italic", "mathtext.bf": f"{FONT}:bold",
        "axes.titlesize": FS + 0.5, "axes.labelsize": FS, "xtick.labelsize": FS, "ytick.labelsize": FS,
        "legend.fontsize": FS, "legend.title_fontsize": FS, "legend.frameon": False,
        "axes.linewidth": lw, "xtick.major.width": lw, "ytick.major.width": lw, "xtick.minor.width": lw, "ytick.minor.width": lw,
        "xtick.major.size": 2.5, "ytick.major.size": 2.5, "lines.linewidth": 1.0, "patch.linewidth": 0.5, "hatch.linewidth": 0.4,
        "axes.spines.top": False, "axes.spines.right": False, "axes.unicode_minus": True,
        "pdf.fonttype": 42, "savefig.dpi": CFG["dpi"], "figure.dpi": CFG["canvas_dpi"]})


def figure(height, width=WIDTH):
    """Empty figure; sizes in millimeters."""
    use_style()
    return plt.figure(figsize=(width / 25.4, height / 25.4))


def axes(fig, x, y, w, h):
    """Axes at a position in millimeters; x and y are measured from the left and the upper edge of the figure."""
    W, H = fig.get_size_inches() / (1 / 25.4)
    return fig.add_axes([x / W, 1 - (y + h) / H, w / W, h / H])


def save(fig, name):
    """Write figures/output/<name>.pdf and .png."""
    OUTPUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUTPUT / f"{name}.pdf", metadata={"CreationDate": None})
    fig.savefig(OUTPUT / f"{name}.png", dpi=CFG["dpi"])
    plt.close(fig)
    print(f"figures/output/{name}.png")


def pt(mm):
    """Millimeters to points."""
    return mm / 25.4 * 72


def dash(lengths):
    """[on, off, ...] in points to a matplotlib line style; an empty list is a solid line."""
    return (0, tuple(float(v) for v in lengths)) if lengths else "-"


def classes(colors, breaks):
    """Color map and norm of classes that are open at both ends."""
    return ListedColormap(colors), BoundaryNorm([-1e9, *breaks, 1e9], len(colors))


def no2_classes():
    c = CFG["concentration"]
    return classes(c["colors"], c["breaks"])
