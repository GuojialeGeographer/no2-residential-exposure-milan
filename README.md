# Residential NO₂ exposure in the Metropolitan City of Milan, 2022–2025

Notebooks and data for the MSc thesis *From Observations to Residential Exposure: Spatiotemporal Modeling and
Population-Weighted Assessment of Ambient NO₂ in the Metropolitan City of Milan (2022–2025)*, Geoinformatics Engineering,
Politecnico di Milano.

**Question.** What outdoor NO₂ concentration do residents have at their place of residence, does it differ from the average over
the land, and at which spatial scale does a difference arise? Indoor air, commuting and time spent elsewhere are not included.

**Method.** Monthly means from 16 stations train a random forest with 25 land-use, road, vegetation and population
predictors, after removing a network-wide annual factor. The model gives monthly NO₂ on a 100 m grid. The surfaces are combined
with the residents of the census sections at the end of 2023. The area mean (AM) is compared with the population-weighted
exposure (PWE).

![Study area and monitoring stations](figures/thesis/fig3_1_study_area.png)

Study area with land use and the 16 monitoring stations (Figure 3.1 of the thesis). Station locations from ARPA Lombardia (CC0).
Boundaries from ISTAT and land use from Regione Lombardia (DUSAF 7.0), both CC BY 4.0. Roads and rivers: © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright),
[ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/).

![Workflow and main results](figures/thesis/fig4_1_workflow.png)

Workflow and main results (Figure 4.1). The scatterplot shows held-out predictions averaged over 20 random seeds.
For the concentration surfaces and exposure estimates, the forest was fitted to all 16 stations with seed 42.
Roads © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright),
[ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/).

## Main results

| | value | 95 % interval |
|---|---|---|
| R², station-months of stations left out of the training | 0.795 | |
| R², four-year means of these stations | 0.727 | |
| Area mean (AM), 2022–2025 | 23.5 µg m⁻³ | 22.7 to 30.3 |
| Population-weighted exposure (PWE), 2022–2025 | 31.1 µg m⁻³ | 29.2 to 32.6 |
| PWE − AM | 7.5 µg m⁻³ | 2.5 to 8.1 |
| part of it within municipalities | 4.0 µg m⁻³ (53 %) | |
| PWE in 2022 and 2025 | 33.7 and 28.7 µg m⁻³ | |
| Residents above 20 µg m⁻³ in 2025 | 95.5 % | |

The intervals come from resampling the 16 stations, with model, predictors and residents fixed. Only three stations have low
concentrations; the upper limit of AM and the lower limit of PWE − AM depend on the few samples without them (notebook 08).

## Contents

```
notebooks/     00 to 09, A1, A2; no2lib/ has paths, raster input/output and plot styles
config.yml     all parameters
data/          derived layers, reference values and result tables; links and licenses of the original data
figures/       thesis/: reference figures; code/: the scripts that draw them; notebooks/: the figures written by
               the notebooks; sources, licenses
scripts/       download of the original data; NDVI export; data files made only for the figures
```

| notebook | content | figures |
|---|---|---|
| [00](notebooks/00_overview.ipynb) | overview, terms | |
| [01](notebooks/01_observations.ipynb) | stations, quality control, monthly means | 3.2 |
| [02](notebooks/02_study_area_and_predictors.ipynb) | study area, predictors | 3.1, A.1 |
| [03](notebooks/03_model_and_validation.ipynb) | annual factors, random forest, leave-one-station-out, linear regression | 5.1, 5.5 |
| [04](notebooks/04_surfaces.ipynb) | monthly surfaces, annual and seasonal means | 5.2–5.4 |
| [05](notebooks/05_exposure.ipynb) | residents on the grid, AM and PWE | 6.1–6.5 |
| [06](notebooks/06_decomposition.ipynb) | PWE − AM split by spatial scale | 7.1–7.4 |
| [07](notebooks/07_comparisons.ipynb) | background stations, 1 km surface, other NO₂ maps, 20 µg m⁻³ in 2025 | 6.6, 8.1 |
| [08](notebooks/08_uncertainty.ipynb) | resampling of the stations | |
| [09](notebooks/09_workflow_figure.ipynb) | summary and workflow figure | 4.1 |
| [A1](notebooks/A1_layers_from_raw.ipynb) | original data to derived layers | |
| [A2](notebooks/A2_ensembles.ipynb) | 20 seeds and 500 station samples | |

The notebooks are stored with their output and can be read without running anything.

`figures/thesis/` contains the 20 figures as printed in the thesis. The scripts in `figures/code/` draw them from the study data.
See [notes on Figures 4.1 and A.1](figures/README.md#reading-the-figures) for the model seeds and land-use classes.
`figures/notebooks/` holds the same figures drawn by the notebooks from the same data, in a simpler layout. `data/reference/tables/` has the result tables of the thesis as CSV files.

## How to run

```bash
conda env create -f environment.yml
conda activate no2-milan
```

**Quick path**, from the derived data in the repository:

```bash
(
  cd notebooks || exit 1
  for n in 00 01 02 03 04 05 06 07 08 09; do
    jupyter nbconvert --to notebook --execute --inplace ${n}_*.ipynb || exit 1
  done
) && echo "all notebooks finished"
```

This takes about 4 minutes and up to 6 GB of memory (measured on an Apple M2 Ultra). The loop stops with an error code at the first
notebook that fails.

**Full path**, from the original data:

1. Download (about 2 GB); two sources need a manual step, see [data/raw/README.md](data/raw/README.md):

   ```bash
   python scripts/download_data.py
   ```
2. Run the notebooks in this order, from the main folder:

   ```bash
   (
     cd notebooks || exit 1
     for n in A1 01 02 A2 03 04 05 06 07 08 09 00; do
       jupyter nbconvert --to notebook --execute --inplace ${n}_*.ipynb || exit 1
     done
   ) && echo "all notebooks finished"
   ```

A1 takes 4 minutes and 5.6 GB of memory. A2 takes 88 minutes with 12 threads (about 2 hours with 4) and 3.7 GB. The number of threads is
`threads` in `config.yml` (4) or the environment variable `NO2_THREADS`; it changes the results only by rounding.

**Checks.** Notebooks 01 to 09 end with a comparison of their results with the values of the thesis. Notebooks 03, 04 and 08 also compare
a part of their results with the stored ones. A difference is measured as

$$d = \frac{|\text{new} - \text{reference}|}{\max(1, |\text{reference}|)},$$

that is, relative for values above 1 and absolute for smaller ones.

| message | meaning |
|---|---|
| `PASSED` | $d \le 10^{-6}$ for all values |
| `SMALL DIFFERENCES` | the notebook is complete, but some values have a larger $d$, up to the limit; possible on another platform |
| error, notebook stops | $d$ above the limit, or a missing value |

The limit is 0.01. Only the single predictions in 03 and the values of single cells in 04 have a limit of 0.05.

With `NO2_STRICT=1` small differences also stop the notebook.

**Figures of the thesis**, from the data in the repository, from the main folder; no notebook has to be run before:

```bash
python figures/code/draw.py --compare
```

This writes PDFs and PNGs to `figures/output/`. Only the PNGs are compared with `figures/thesis/`.
With `--compare`, pixel differences are reported but do not cause the command to fail. Use `--strict` to require all requested PNGs
to match. Figure 7.4 has a known rendering difference on industrial site outlines (see [comparison details](figures/README.md#comparison)).
Drawing takes about 1 minute and up to 6 GB of memory (Apple M2 Ultra, four figures at a time). The font Times New Roman must be installed. Figure 3.1 is laid out by
QGIS 3.44 and is skipped, with a message, unless the path of `qgis_process` is given, for example on macOS:

```bash
python figures/code/draw.py --compare --qgis /Applications/QGIS.app/Contents/MacOS/qgis_process
```

[figures/README.md](figures/README.md) has the details.

The notebooks are written for this study area and period; `config.yml` documents the parameters and is not meant for transfer to
another area without changes to the code.

## Data and licenses

- **Code**: MIT, see [LICENSE](LICENSE).
- **Source data and layers derived from them**: license of the source, file by file in [data/README.md](data/README.md).
- **OpenStreetMap**: the files in `data/derived/roads/` and the layers `rivers` and `motorways_outside` of `data/derived/basemap.gpkg` are
  derivative databases of OpenStreetMap, © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), and are available
  under the [Open Database License 1.0](https://opendatacommons.org/licenses/odbl/1-0/).
- **Results of this study** (NO₂ surfaces, model runs, reference values, tables, figures):
  [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), for the parts the author can license; layers derived from OpenStreetMap
  stay under the ODbL. For the figures see [figures/README.md](figures/README.md).

Sources: ARPA Lombardia (CC0 1.0); ISTAT, Regione Lombardia (DUSAF 7.0), Comune di Milano, European Environment Agency (CC BY);
OpenStreetMap contributors (ODbL 1.0); modified Copernicus Sentinel data 2022–2025; NO₂ maps by Jing Wei, Zhanqing Li and Tong Zhu
and by Johannes Heisig (CC BY 4.0).

## Citation

See [CITATION.cff](CITATION.cff).
