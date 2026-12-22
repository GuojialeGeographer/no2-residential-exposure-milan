"""Compare the drawn figures (figures/output/) with the reference PNGs (figures/thesis/), pixel by pixel.

    python figures/code/compare.py            all figures
    python figures/code/compare.py 5.2 A.1    only these

For each figure: number of different pixels, their share, the largest difference of a color channel (0-255) and the part of the
image that contains all differences, in millimeters from the upper left corner. If there are differences, an image with the two versions
and the different pixels in red is written to figures/output/differences/. Exit status: 0 for an exact match, 1 for differences,
2 for an incomplete set, 3 for a comparison error.
"""
import argparse
import sys
from pathlib import Path

import numpy as np
from PIL import Image

from shared.style import OUTPUT, ROOT

Image.MAX_IMAGE_PIXELS = None                                # the figures have up to 30 million pixels
THESIS = ROOT / "figures" / "thesis"


def names(numbers=()):
    """File names without extension, in the order of the figures; numbers such as 5.2 or A.1 select some of them."""
    # Enumerate scripts so a missing reference PNG cannot silently remove a figure.
    scripts = sorted(Path(__file__).parent.glob("fig*_*.py"))
    every = {p.stem.split("_")[0][3:] + "." + p.stem.split("_")[1]: p.stem
             for p in scripts if p.stem != "fig3_1_qgis_layout"}
    unknown = [n for n in numbers if n not in every]
    if unknown:
        print(f"No figure {', '.join(unknown)}. Figures: {', '.join(every)}", file=sys.stderr)
        raise SystemExit(2)
    return [every[n] for n in (numbers or every)]


def compare(name):
    """Print one line; True if the images are identical."""
    diff_path = OUTPUT / "differences" / f"{name}.png"
    diff_path.unlink(missing_ok=True)
    new, old = (Image.open(folder / f"{name}.png").convert("RGB") for folder in (OUTPUT, THESIS))
    if new.size != old.size:
        print(f"{name:34s} different size: {new.size} instead of {old.size}")
        return False
    a, b = np.asarray(new), np.asarray(old)
    d = np.zeros(a.shape[:2], np.uint8)
    for channel in range(3):
        x, y = a[..., channel], b[..., channel]
        np.maximum(d, np.where(x > y, x - y, y - x), out=d)
    n = np.count_nonzero(d)
    if n == 0:
        print(f"{name:34s} identical")
        return True
    rows, cols = np.flatnonzero(d.any(axis=1)), np.flatnonzero(d.any(axis=0))
    mm = 25.4 / old.info["dpi"][0]
    box = f"x {cols[0] * mm:.1f}-{cols[-1] * mm:.1f}, y {rows[0] * mm:.1f}-{rows[-1] * mm:.1f} mm"
    print(f"{name:34s} {n} pixels different ({n / d.size:.4%}), largest difference {d.max()}, within {box}")
    marked = b // 2 + 127
    marked[d > 0] = (220, 0, 0)
    diff_path.parent.mkdir(exist_ok=True)
    Image.fromarray(np.hstack([a, b, marked])).save(diff_path)
    return False


def check(selected):
    """Report differences, distinguishing a partial run from a pixel mismatch."""
    same = []
    for name in selected:
        try:
            if not (OUTPUT / f"{name}.png").is_file():
                print(f"{name:34s} not drawn")
            elif not (THESIS / f"{name}.png").is_file():
                print(f"{name:34s} missing reference PNG")
            else:
                same.append(compare(name))
        except (OSError, ValueError, KeyError) as error:
            print(f"Could not compare {name}: {error}", file=sys.stderr)
            return 3
    print(f"{sum(same)} of {len(same)} compared PNGs identical ({len(selected)} requested)")
    if len(same) != len(selected) or not same:
        return 2
    return 0 if all(same) else 1


def main():
    parser = argparse.ArgumentParser(description="Compare drawn PNGs with the reference PNGs.")
    parser.add_argument("figures", nargs="*", help="figure numbers, for example 5.2 A.1 (default: all)")
    return check(names(parser.parse_args().figures))


if __name__ == "__main__":
    sys.exit(main())
