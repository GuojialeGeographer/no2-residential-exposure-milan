# Figures

- `thesis/`: the 20 figures as printed in the thesis.
- `code/`: the scripts that draw them.
- `notebooks/`: the same figures drawn by the notebooks from the same data, in a simpler layout.
- `output/`: written by the scripts, not under version control.

## Reading the figures

**Figure 4.1.** “20 seeds averaged” in panel 04 refers to the scatterplot. Each point shows the mean prediction
over 20 seeds for a station-month held out during validation.
The reported random forest R² is the mean of the 20 validation scores. The monthly surfaces and exposure estimates
use the fit to all stations with seed 42.

**Figure A.1.** Three short labels on the printed maps stand for broader DUSAF 7.0 groups.
For example, “Extraction land” in panel 20 includes all four classes of DUSAF 13.
The percentages use the full groups in `config.yml`.

| Panel | Group | Land included |
|---|---|---|
| 19 | DUSAF 12 | Production, services and transport |
| 20 | DUSAF 13 | Extraction sites, waste disposal sites, construction sites and derelict land |
| 23 | DUSAF 3 | Woodland and semi-natural areas |

## Drawing the figures of the thesis

In the environment of the repository (`conda activate no2-milan`), from the main folder:

```bash
python figures/code/draw.py                  # all figures
python figures/code/draw.py 5.2 A.1          # only these
python figures/code/draw.py --compare        # all, then compare with figures/thesis
```

All input comes from `data/derived/` and `data/reference/`. The first run computes some intermediate data (`prepare.py`, half a
minute); all figures then take another half a minute. Peak memory is about 6 GB with four figures at a time; `--jobs 1` draws one
after the other.

The drawing script reuses existing intermediate files. Run `python figures/code/prepare.py` after changing inputs such as roads,
population or predictors, and before running individual figure scripts directly.

| file in `code/` | content |
|---|---|
| `fig3_2_station_series.py` … `figA_1_predictors.py` | one script per figure, named like the figure; can be run alone |
| `fig3_1_study_area.py`, `fig3_1_qgis_layout.py` | layers of Figure 3.1, and its layout in QGIS |
| `figures.yml` | sizes, colors, positions of labels; no parameter of the study |
| `shared/` | loading of the data, fonts and colors, parts of maps and charts |
| `prepare.py` | intermediate data: roads and residents of the study area, the 25 predictors |
| `draw.py`, `compare.py` | draw all or some figures; compare them with `thesis/` pixel by pixel |

**Font.** The figures use Times New Roman, which comes with macOS and Windows but is not free and not in this repository. The scripts stop
if it is missing. Another font can be chosen, for example `NO2_FONT="Liberation Serif" python figures/code/draw.py`; the figures then
differ from the reference PNGs, and labels may touch lines. After installing a font, delete the font cache of matplotlib (the folder
printed by `python -c "import matplotlib; print(matplotlib.get_cachedir())"`).

**Figure 3.1** needs [QGIS](https://qgis.org) 3.44 (made with 3.44.8), installed separately. The path of its program `qgis_process`
is given with `--qgis` or in the environment variable `QGIS_PROCESS`:

```bash
python figures/code/draw.py 3.1 --qgis /Applications/QGIS.app/Contents/MacOS/qgis_process
```

Without it the figure is skipped with a message. The QGIS project and the layout template are written to `output/qgis/`.

## Comparison

Only the PNGs are compared, pixel by pixel in RGB. PDF files are exported separately.
`draw.py --compare` reports differences and skipped figures but returns success if drawing and the comparison ran without errors.
Use `draw.py --strict` to require a complete match, or run `compare.py` on existing output.

```bash
python figures/code/draw.py 4.1 A.1 --strict
python figures/code/compare.py 4.1 A.1
```

| Exit code for a strict check or `compare.py` | Meaning |
|---|---|
| 0 | All requested PNGs match. |
| 1 | At least one PNG differs and the set is complete. |
| 2 | A requested PNG is missing, for example if QGIS was skipped, or the selection is invalid. |
| 3 | Drawing or comparison failed, for example because a PNG could not be decoded. |

If no numbers are given, the check requests all 20 figures. Differences are shown in `output/differences/` for images of the same size.

On Apple silicon with macOS, QGIS 3.44.8 and the package versions in `environment.yml`, 19 of 20 PNGs match exactly.
In Figure 7.4, 1,030 of 9.7 million pixels differ (0.01 %) along the green outlines of industrial and commercial sites.
The 1,046 polygons in `industrial_sites.parquet` have identical geometry to the source polygons. Their drawing order and the
starting vertices of some rings differ. Restoring both reproduced the reference exactly. The strict check reports this
difference like any other. Font, Matplotlib and QGIS versions can also affect rendering.

## License

[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), Guo Jiale, for the parts the author can license. The maps
contain data of others, which must be named when a figure is reused:

| content | source | in figures |
|---|---|---|
| roads, rivers | © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) | 3.1, 4.1, 5.2, 5.4, 6.4, 6.5, 7.3, 7.4, A.1 |
| station locations | ARPA Lombardia, CC0 | 3.1, 4.1, 5.2, 5.4, 7.3 |
| boundaries, census | ISTAT, CC BY 4.0 | all maps |
| land use | Regione Lombardia, DUSAF 7.0, CC BY 4.0 | 3.1, 4.1, 7.4, A.1 |
| districts of Milan | Comune di Milano, CC BY | 6.5 |
| NDVI | modified Copernicus Sentinel data 2022–2025 | 4.1, A.1 |

The OpenStreetMap data behind the maps are in `data/derived/roads/` and `data/derived/basemap.gpkg` (layers `rivers` and
`motorways_outside`).
