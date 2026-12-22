# Residential NO₂ exposure in the Metropolitan City of Milan, 2022–2025

Notebooks and data for the MSc thesis *From Observations to Residential Exposure: Spatiotemporal Modeling and
Population-Weighted Assessment of Ambient NO₂ in the Metropolitan City of Milan (2022–2025)*, Geoinformatics Engineering,
Politecnico di Milano.

**Question.** What NO₂ concentration do residents have at home, how much higher is it than the average over the land, and
at which spatial scale does the difference arise?

**Method.** Monthly means from 16 stations train a random forest with 25 land-use, road, vegetation and population
predictors, after removing a network-wide annual factor. The model gives monthly NO₂ on a 100 m grid. The surfaces are combined
with the residents of the census sections at the end of 2023. The area mean (AM) is compared with the population-weighted
exposure (PWE).

![Workflow and main results](figures/thesis/fig4_1_workflow.png)

Figure 4.1 of the thesis.

## Main results

| | value | 95 % interval |
|---|---|---|
| R² for stations left out of the training | 0.795 | |
| Area mean (AM), 2022–2025 | 23.5 µg m⁻³ | 22.7 to 30.3 |
| Population-weighted exposure (PWE), 2022–2025 | 31.1 µg m⁻³ | 29.2 to 32.6 |
| PWE − AM | 7.5 µg m⁻³ | 2.5 to 8.1 |
| part of it within municipalities | 4.0 µg m⁻³ (53 %) | |
| PWE in 2022 and 2025 | 33.7 and 28.7 µg m⁻³ | |
| Residents above 20 µg m⁻³ in 2025 | 95.5 % | |

The intervals come from resampling the 16 stations. Only three stations have low concentrations, which makes the interval of
the area mean wide on the upper side (notebook 08).

## Contents

```
notebooks/     00 to 09, A1, A2; no2lib/ has paths, raster input/output and plot styles
config.yml     all parameters
data/          derived layers and reference values; links and licenses of the original data
figures/       thesis/: the figures as printed in the thesis; notebooks/: the figures written by the notebooks
scripts/       download of the original data; NDVI export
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

`figures/thesis/` holds the 20 figures as they appear in the thesis; they were drawn with separate, more detailed plotting code
that is not part of this repository. `figures/notebooks/` holds the same figures drawn by the notebooks from the same data, in a
simpler layout.

## How to run

```bash
conda env create -f environment.yml
conda activate no2-milan
cd notebooks
```

**Quick path**, from the derived data in the repository:

```bash
for n in 00 01 02 03 04 05 06 07 08 09; do
  jupyter nbconvert --to notebook --execute --inplace ${n}_*.ipynb || break
done
```

This takes about 4 minutes and up to 6 GB of memory (measured on an Apple M2 Ultra).

**Full path**, from the original data:

1. From the main folder, `python scripts/download_data.py`, and the two manual steps in [data/raw/README.md](data/raw/README.md) (about 2 GB).
2. Run `A1_layers_from_raw` (4 minutes, 5.6 GB of memory).
3. Run 01 and 02, then `A2_ensembles` (2 hours with 4 threads, 3.6 GB), then 03 to 09.

Notebooks 01 to 09 end with a check of their results against the values of the thesis, with a relative tolerance of 10⁻⁶.

## Data and licenses

Code: MIT ([LICENSE](LICENSE)). Data: licenses of the sources, see [data/README.md](data/README.md). Sources: ARPA Lombardia
(CC0), ISTAT, Regione Lombardia DUSAF 7.0, Comune di Milano, EEA (CC BY), © OpenStreetMap contributors (ODbL), modified
Copernicus Sentinel data 2022–2025, GHAP and RIMM NO₂ maps (CC BY, Zenodo).

## Citation

See [CITATION.cff](CITATION.cff).
