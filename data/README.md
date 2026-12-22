# Data

| folder | content | in the repository |
|---|---|---|
| `raw/` | original files, see [raw/README.md](raw/README.md) for links and licenses | only NDVI (11 MB) |
| `derived/` | layers made by notebooks A1 and A2, input of notebooks 01–09; `figures/`: three files used only by `figures/code` | yes |
| `reference/` | `reference_values.csv`: values reported in the thesis, used by the check cells; `tables/`: the result tables of the thesis as CSV | yes |
| `work/` | files passed between the notebooks | no, written when they run |

In `reference/tables/`, `am` is the area mean, `pwe` the population-weighted exposure and `diff` their difference PWE − AM, in µg m⁻³;
`_ci_lo` and `_ci_hi` are the limits of the 95 % interval; `b1`, `b2` and `w` are the parts between rings, between municipalities of a
ring and within municipalities.

## Derived files

All rasters are in EPSG:32632 and share the origin (472000, 5060000), except those in `external/`, which keep the grid of the product.

| file | content | made from | license |
|---|---|---|---|
| `observations/arpa_no2_hourly.parquet` | hourly NO₂, 16 stations, as published | ARPA Lombardia | CC0 1.0 |
| `observations/arpa_stations.csv` | station registry | ARPA Lombardia | CC0 1.0 |
| `observations/eea_italian_no2_stations.csv` | Italian NO₂ sampling points with station type | EEA | CC BY 4.0 |
| `study_area/municipalities.gpkg`, `municipality_10m.tif` | 133 municipalities, ring | ISTAT | CC BY 4.0 |
| `study_area/municipi.gpkg` | districts of Milan | Comune di Milano | CC BY |
| `roads/road_length_10m.tif`, `road_count_100m.tif` | road length in each 10 m pixel by class; number of roads | OpenStreetMap | ODbL 1.0 |
| `roads/major_roads.parquet`, `roads_near_stations.parquet` | road lines | OpenStreetMap | ODbL 1.0 |
| `landuse/landuse_class_10m.tif`, `industrial_sites.parquet` | land-use classes; outlines of industrial and commercial areas | DUSAF 7.0, Regione Lombardia | CC BY 4.0 |
| `landuse/ndvi_mean_100m.tif` | mean NDVI 2022–2025 | Copernicus Sentinel-2 | Copernicus terms |
| `population/section_idx_10m.tif`, `sections.parquet` | census section of each pixel; residents end of 2023 | ISTAT | CC BY 4.0 |
| `external/ghap_2022.tif`, `rimm_2022.tif`, `rimm_2023.tif` | published NO₂ maps, cut to the study area | Wei et al.; Heisig (Zenodo) | CC BY 4.0 |
| `basemap.gpkg` | regions and provinces; rivers and motorways outside the study area | ISTAT; OpenStreetMap | CC BY 4.0; ODbL 1.0 |
| `no2_surfaces_100m.tif` | modeled NO₂: four-year, yearly and seasonal means | this study | CC BY 4.0, see below |
| `ensembles/*.parquet` | results of the repeated model runs | this study | CC BY 4.0 |
| `figures/base_month_no2_100m.tif` | modeled NO₂ of each calendar month before the annual factor; times the factor of a year it is the surface of that month and year (Figures 4.1 and 5.3) | this study | CC BY 4.0, see below |
| `figures/locator_maps.gpkg` | regions of Italy, provinces of Lombardy, less simplified than in `basemap.gpkg` (Figure 3.1) | ISTAT | CC BY 4.0 |
| `figures/sections_example.gpkg` | 205 census sections with 2023 resident counts, including zeros (Figure 4.1) | ISTAT | CC BY 4.0 |

The files in `figures/` were made with `scripts/figure_layers.py`.

## Attribution

**OpenStreetMap.** © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), extracts by Geofabrik, 1 January 2026.
These files are derivative databases of OpenStreetMap and are available under the
[Open Database License (ODbL) 1.0](https://opendatacommons.org/licenses/odbl/1-0/):

- `roads/road_length_10m.tif`, `roads/road_count_100m.tif`, `roads/major_roads.parquet`, `roads/roads_near_stations.parquet`;
- the layers `rivers` and `motorways_outside` of `basemap.gpkg` (its other layers are from ISTAT).

The same note is stored in the files: copyright tag of the GeoTIFFs, key `license` of the Parquet metadata, description of the
GeoPackage layers. Notebook A1 contains the method by which they were made.

**Under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)**, with the changes made here:

- ISTAT, boundaries 2026, census sections 2021 and residents 2023: selected, numbered, rasterized;
- Regione Lombardia, DUSAF 7.0: reclassified, rasterized, industrial sites merged;
- European Environment Agency, station metadata: filtered to Italian NO₂ sampling points;
- Jing Wei, Zhanqing Li, Tong Zhu, GlobalHighNO₂ 2022, [doi:10.5281/zenodo.21777031](https://doi.org/10.5281/zenodo.21777031): clipped
  (`external/ghap_2022.tif`);
- Johannes Heisig, European NO₂ maps 2022 and 2023, [doi:10.5281/zenodo.19566932](https://doi.org/10.5281/zenodo.19566932): clipped
  (`external/rimm_*.tif`).

**Other terms.** Comune di Milano, districts (ds379), CC BY without a stated version: reprojected. ARPA Lombardia, CC0 1.0. NDVI:
contains modified Copernicus Sentinel data 2022–2025.

**Results of this study** (`no2_surfaces_100m.tif`, `figures/base_month_no2_100m.tif`, `ensembles/`, `reference/`): CC BY 4.0, for the parts the author can license; layers
derived from OpenStreetMap stay under the ODbL. The model uses road predictors computed from OpenStreetMap; name the
OpenStreetMap contributors when you redistribute the surfaces.
