# Figures

- `thesis/`: the 20 figures as printed in the thesis.
- `code/`: the scripts that draw them.
- `notebooks/`: the same figures drawn by the notebooks from the same data, in a simpler layout.
- `output/`: written by the scripts, not under version control.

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
differ from the printed ones, and labels may touch lines. After installing a font, delete the font cache of matplotlib (the folder
printed by `python -c "import matplotlib; print(matplotlib.get_cachedir())"`).

**Figure 3.1** needs [QGIS](https://qgis.org) 3.44 (made with 3.44.8), installed separately. The path of its program `qgis_process`
is given with `--qgis` or in the environment variable `QGIS_PROCESS`:

```bash
python figures/code/draw.py 3.1 --qgis /Applications/QGIS.app/Contents/MacOS/qgis_process
```

Without it the figure is skipped with a message. The QGIS project and the layout template are written to `output/qgis/`.

**Comparison.** With the package versions of `environment.yml`, QGIS 3.44.8 and macOS on Apple silicon, 19 of the 20 PNG files are identical to
those in `thesis/`. In Figure 7.4, 1,030 of 9.7 million pixels are different (0.01 %), all on the thin green outlines of industrial
and commercial land. The outlines are the same, but the polygons in `industrial_sites.parquet` begin at another corner than those used for
the printed figure, and a line is drawn slightly differently where it begins and ends. Other versions of the fonts, of matplotlib
or of QGIS can change more pixels.

## License

[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), Guo Jiale, for the parts the author can license. The maps
contain data of others, which must be named when a figure is reused:

| content | source | in figures |
|---|---|---|
| roads, rivers | © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) | 3.1, 4.1, 5.2, 5.4, 6.4, 6.5, 7.3, 7.4, A.1 |
| boundaries, census | ISTAT, CC BY 4.0 | all maps |
| land use | Regione Lombardia, DUSAF 7.0, CC BY 4.0 | 3.1, 4.1, 7.4, A.1 |
| districts of Milan | Comune di Milano, CC BY | 6.5 |
| NDVI | modified Copernicus Sentinel data 2022–2025 | 4.1, A.1 |

The OpenStreetMap data behind the maps are in `data/derived/roads/` and `data/derived/basemap.gpkg` (layers `rivers` and
`motorways_outside`).
