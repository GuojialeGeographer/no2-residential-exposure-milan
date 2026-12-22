# Data

| folder | content | in the repository |
|---|---|---|
| `raw/` | original files, see [raw/README.md](raw/README.md) for links and licenses | only NDVI (11 MB) |
| `derived/` | layers made by notebooks A1 and A2, input of notebooks 01–09 | yes |
| `reference/` | values reported in the thesis, used by the check cells | yes |
| `work/` | files passed between the notebooks | no, written when they run |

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
| `external/ghap_2022.tif`, `rimm_2022.tif`, `rimm_2023.tif` | published NO₂ maps, cut to the study area | Zenodo 21777031, 19566932 | CC BY 4.0 |
| `basemap.gpkg` | regions and provinces; rivers and motorways outside the study area | ISTAT; OpenStreetMap | CC BY 4.0; ODbL 1.0 |
| `no2_surfaces_100m.tif` | modeled NO₂: four-year, yearly and seasonal means | this study | CC BY 4.0, see note |
| `ensembles/*.parquet` | results of the repeated model runs | this study | CC BY 4.0 |

**Attribution.** © OpenStreetMap contributors, data available under the [Open Database License](https://opendatacommons.org/licenses/odbl/1-0/).
The files in `roads/` and the roads and rivers in `basemap.gpkg` are derivative databases of OpenStreetMap and stay under the ODbL.
Land use: Regione Lombardia, DUSAF 7.0, CC BY 4.0, reclassified and rasterized. Census and boundaries: ISTAT, CC BY 4.0,
selected and rasterized. Districts: Comune di Milano, CC BY, reprojected. Station metadata: European Environment Agency, CC BY 4.0,
filtered. External maps: authors of the Zenodo records, CC BY 4.0, clipped. Contains modified Copernicus Sentinel data 2022–2025.

**Note on the surfaces.** The model uses predictors computed from OpenStreetMap. Users who redistribute the surfaces should
also name OpenStreetMap contributors.
