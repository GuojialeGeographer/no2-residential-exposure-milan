"""Draw the thesis figures from the data in this repository. Results: figures/output/<name>.pdf and .png.

    python figures/code/draw.py                    all figures
    python figures/code/draw.py 5.2 A.1            only these
    python figures/code/draw.py --compare          all, and compare them with figures/thesis
    python figures/code/draw.py --strict           require an exact PNG match for every requested figure
    python figures/code/draw.py --qgis PATH        path of qgis_process, needed for Figure 3.1 only

Every figure has its own script, which can also be run alone. This script first runs prepare.py if its files are missing, and then
the scripts of the figures, several at the same time.
"""
import argparse
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from compare import check, names
from prepare import FILES
from shared.data import PREPARED
from shared.style import OUTPUT, use_style

CODE = Path(__file__).resolve().parent
QGIS_FIGURE = "fig3_1_study_area"


def run(script, *arguments, env=None):
    """Run a script of this folder; returns its exit code and output."""
    r = subprocess.run([sys.executable, str(CODE / script), *arguments], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    return r.returncode, r.stdout


def main():
    parser = argparse.ArgumentParser(description="Draw the thesis figures into figures/output.")
    parser.add_argument("figures", nargs="*", help="figure numbers, for example 5.2 A.1 (default: all)")
    parser.add_argument("--qgis", metavar="PATH", help="path of qgis_process, for Figure 3.1 (default: environment variable QGIS_PROCESS)")
    parser.add_argument("--jobs", type=int, default=4, help="number of figures drawn at the same time (default: 4)")
    parser.add_argument("--compare", action="store_true", help="compare the results with figures/thesis afterwards")
    parser.add_argument("--strict", action="store_true", help="compare PNGs and return a nonzero status for differences or missing files")
    args = parser.parse_args()
    selected = names(args.figures)
    try:
        use_style()
    except SystemExit as error:
        print(error, file=sys.stderr)
        return 3
    env = {**os.environ, "OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1", "VECLIB_MAXIMUM_THREADS": "1", "MKL_NUM_THREADS": "1"}
    if args.qgis:
        env["QGIS_PROCESS"] = args.qgis

    if not all((PREPARED / f).is_file() for f in FILES):
        print("Preparing the data (about half a minute, only the first time) ...", flush=True)
        code, text = run("prepare.py", env=env)
        print(text, end="")
        if code:
            return 3

    for name in selected:                                     # an old file must not be taken for a new one
        for suffix in (".png", ".pdf"):
            (OUTPUT / (name + suffix)).unlink(missing_ok=True)
    order = sorted(selected, key=lambda n: n not in ("fig4_1_workflow", "fig7_3_within_municipality", QGIS_FIGURE))      # the slow ones first
    failed, skipped = [], ""
    with ThreadPoolExecutor(max(1, args.jobs)) as pool:
        for name, (code, text) in zip(order, pool.map(lambda n: run(f"{n}.py", env=env), order), strict=True):
            drawn = (OUTPUT / f"{name}.png").is_file()
            if code == 0 and drawn:
                print(f"figures/output/{name}.png")
            elif code == 0 and name == QGIS_FIGURE:
                skipped = text
            else:
                failed.append(name)
                print(f"{name} FAILED\n{text}")
    print(f"{len(selected) - len(failed) - bool(skipped)} of {len(selected)} figures drawn")
    print(skipped, end="", flush=True)
    if failed:
        return 3
    if args.compare or args.strict:
        status = check(selected)
        if args.strict or status == 3:
            return status
        if status:
            print("Comparison incomplete or different. Use --strict to require a complete match.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
