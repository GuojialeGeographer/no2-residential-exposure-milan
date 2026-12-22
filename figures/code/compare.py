"""Compare the drawn figures (figures/output/) with the printed ones (figures/thesis/), pixel by pixel.

    python figures/code/compare.py            all figures that have been drawn
    python figures/code/compare.py 5.2 A.1    only these

For each figure: number of different pixels, their share, the largest difference of a color channel (0-255) and the part of the
image that contains all differences, in millimeters from the upper left corner. If there are differences, an image with the two versions
and the different pixels in red is written to figures/output/differences/. The exit code is 1 if any figure is different.
"""
import argparse
import sys

import numpy as np
from PIL import Image

from shared.style import OUTPUT, ROOT

Image.MAX_IMAGE_PIXELS = None                                # the figures have up to 30 million pixels
THESIS = ROOT / "figures" / "thesis"


def names(numbers=()):
    """File names without extension, in the order of the figures; numbers such as 5.2 or A.1 select some of them."""
    every = {p.stem.split("_")[0][3:] + "." + p.stem.split("_")[1]: p.stem for p in sorted(THESIS.glob("fig*.png"))}
    unknown = [n for n in numbers if n not in every]
    if unknown:
        raise SystemExit(f"No figure {', '.join(unknown)}. Figures: {', '.join(every)}")
    return [every[n] for n in (numbers or every)]


def compare(name):
    """Print one line; True if the images are identical."""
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
    folder = OUTPUT / "differences"
    folder.mkdir(exist_ok=True)
    Image.fromarray(np.hstack([a, b, marked])).save(folder / f"{name}.png")
    return False


def main():
    parser = argparse.ArgumentParser(description="Compare drawn figures with the printed ones.")
    parser.add_argument("figures", nargs="*", help="figure numbers, for example 5.2 A.1 (default: all)")
    selected = names(parser.parse_args().figures)
    drawn = [n for n in selected if (OUTPUT / f"{n}.png").is_file()]
    same = [compare(n) for n in drawn]
    missing = [n for n in selected if n not in drawn]
    print(f"{sum(same)} of {len(same)} figures identical" + (f"; not drawn: {', '.join(missing)}" if missing else ""))
    return all(same) and bool(same)


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
