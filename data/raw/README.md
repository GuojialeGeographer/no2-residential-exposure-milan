# Original data

These files are needed only for the full path (notebook A1). `python scripts/download_data.py` fetches all sources that have
a direct link; two need a manual step. `SHA256SUMS` lists the files used in the study, and notebook A1 compares yours with it.

| folder | content | source | license |
|---|---|---|---|
| `arpa/` | hourly NO₂ 2022–2025, one CSV per year; registry of the stations | Regione Lombardia open data, ARPA Lombardia: datasets [g2hp-ar79](https://www.dati.lombardia.it/resource/g2hp-ar79.json) and [ib47-atvt](https://www.dati.lombardia.it/resource/ib47-atvt.json) | CC0 1.0 (portal metadata, read 2026-12-21) |
| `arpa_supplement/` | the last hour of 2025, labeled 2026-01-01 00:00 | same dataset, retrieved 2026-12-21 | same |
| `eea/` | `PanEuropean_metadata.csv`, station types | [EEA Air Quality e-Reporting](https://discomap.eea.europa.eu/map/fme/metadata/PanEuropean_metadata.csv) | CC BY 4.0 (EEA legal notice) |
| `dusaf/` | `DUSAF7.*`, land use 2021 | Regione Lombardia, [Geoportale](https://www.geoportale.regione.lombardia.it/), "Uso e copertura del suolo 2021 (DUSAF 7.0)"; [map service](https://www.cartografia.servizirl.it/arcgis1/rest/services/territorio/dusaf7/MapServer) | CC BY 4.0 (Geoportale record) |
| `istat_boundaries/` | municipalities on 1 January 2026 | [ISTAT](https://www.istat.it/storage/cartografia/confini_amministrativi/non_generalizzati/2026/Limiti01012026.zip) | CC BY 4.0 |
| `istat_sections_2021/` | census sections 2021, Lombardy | [ISTAT](https://www.istat.it/storage/cartografia/basi_territoriali/2021/R03_21.zip) | CC BY 4.0 |
| `istat_sections_2023/` | residents by section, 31 December 2023 | [ISTAT](https://esploradati.istat.it/databrowser/DWL/PERMPOP/SUBCOM/Dati_regionali_2023.zip) | CC BY 4.0 |
| `osm/` | OpenStreetMap, 1 January 2026 | Geofabrik: [nord-ovest](https://download.geofabrik.de/europe/italy/nord-ovest-260101.osm.pbf), [nord-est](https://download.geofabrik.de/europe/italy/nord-est-260101.osm.pbf) | ODbL 1.0 |
| `sentinel2/` | annual NDVI 2022–2025, 100 m (**in the repository**) | Copernicus Sentinel-2 L2A, annual composites made in Google Earth Engine | Copernicus Sentinel data terms |
| `comune_milano_municipi/` | the nine districts (municipi) of Milan | [Comune di Milano, ds379](https://dati.comune.milano.it/dataset/ds379-infogeo-municipi-superficie) | CC BY |
| `external_no2/ghap/` | GHAP (GlobalHighNO₂) 2022, 0.01° | Jing Wei, Zhanqing Li, Tong Zhu, [Zenodo 21777031](https://zenodo.org/records/21777031) | CC BY 4.0 |
| `external_no2/rimm/` | European annual NO₂ maps 2022 and 2023, 1 km | Johannes Heisig, [Zenodo 19566932](https://zenodo.org/records/19566932), `COGs_no2_1km_annual_eu_v20250306.zip` | CC BY 4.0 |

License text: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/),
[CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/).

## Manual steps

The quick path of the main README does not need them.

- **DUSAF 7.0**: download the shapefile from the Geoportale and place these five files in `dusaf/`: `DUSAF7.shp`, `.shx`, `.dbf`, `.prj`,
  `.cpg`. Coordinates in EPSG:32632, land-use code in the field `COD_TOT`.
- **EEA metadata**: on 2026-12-22 the server answered 403 to scripted requests. Try the link in a browser and save the file as
  `eea/PanEuropean_metadata.csv` (tab-separated in spite of its name). The Italian NO₂ stations of the file used here are in `data/derived/observations/`.

## Not verified

- On 2026-12-22 the script was run for the ARPA, ISTAT, Comune di Milano and Zenodo files. The ISTAT, Comune di Milano and Zenodo
  files were identical to those used here (SHA-256). The Geofabrik links answered, but the files were not downloaded again; the
  files used here have the MD5 sums published by Geofabrik.
- The download dates of the ARPA, DUSAF, ISTAT, EEA and nord-ovest files were not recorded. The ARPA license is the one stated
  when it was read, not necessarily the one at the time of download.
- ISTAT data are under CC BY 4.0; the exact version of the terms was not checked. The file with the residents of 2023 is the one
  online on 2026-12-22.
- The CC BY 4.0 terms of the EEA file come from the general legal notice of the EEA, not from the record of the dataset.
- `scripts/ndvi_export.js` is a script for rebuilding the NDVI composites. Its result was not compared with the archived images pixel by
  pixel, and the image files do not state how they were made. Reproduction therefore starts from the four archived images.
- The ARPA files of the script have the same values as those used here (compared on 2026-12-22), but a different SHA-256, because
  the status of missing records is written differently. The portal can also correct past values later. The values used in the
  study are in `data/derived/observations/arpa_no2_hourly.parquet`.
