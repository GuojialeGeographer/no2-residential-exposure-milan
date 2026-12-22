"""Download the original data into data/raw (about 2 GB). Files that already exist are kept.

    python scripts/download_data.py              all sources with a direct link
    python scripts/download_data.py osm arpa     only the named sources

Two sources need a manual step (DUSAF, EEA station metadata), see data/raw/README.md. The NDVI composites are in the
repository. Notebook A1 compares all files with data/raw/SHA256SUMS.
"""
import csv
import io
import json
import sys
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

RAW = Path(__file__).resolve().parents[1] / "data" / "raw"
AGENT = {"User-Agent": "Mozilla/5.0 (data download script)"}
SENSORS = "5504 5507 5517 5520 5531 5532 5534 5542 5547 5548 5549 5551 5554 5609 9999 10279".split()
PORTAL = "https://www.dati.lombardia.it/resource/"
ISTAT = "https://www.istat.it/storage/cartografia/"


def fetch(url, target):
    """Stream a URL to a file. The final name appears only when the download is complete."""
    if target.exists():
        print("exists    ", target.relative_to(RAW))
        return target
    target.parent.mkdir(parents=True, exist_ok=True)
    part = target.with_name(target.name + ".part")
    with urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=120) as r, open(part, "wb") as f:
        while block := r.read(1 << 20):
            f.write(block)
    part.rename(target)
    print("downloaded", target.relative_to(RAW), f"{target.stat().st_size / 1e6:.1f} MB")
    return target


def unpack(archive, folder, wanted):
    """Take the members whose name starts with `wanted` out of a zip, without their folders."""
    with zipfile.ZipFile(archive) as z:
        for member in z.namelist():
            name = Path(member).name
            if name.startswith(wanted):
                folder.mkdir(parents=True, exist_ok=True)
                (folder / name).write_bytes(z.read(member))
                print("unpacked  ", (folder / name).relative_to(RAW))


def query(dataset, fmt, **parameters):
    url = f"{PORTAL}{dataset}.{fmt}?" + urllib.parse.urlencode({f"${k}": v for k, v in parameters.items()})
    with urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=300) as r:
        return url, r.read().decode("utf-8")


def arpa():
    folder = RAW / "arpa"
    folder.mkdir(parents=True, exist_ok=True)
    stations = folder / "arpa_stations.csv"
    if not stations.exists():
        _, text = query("ib47-atvt", "csv", where="provincia='MI' AND nometiposensore='Biossido di Azoto' AND storico='N'", limit=1000)
        stations.write_text(text, encoding="utf-8")
    for year in range(2022, 2026):
        target = folder / f"arpa_no2_hourly_{year}.csv"
        if target.exists():
            continue
        rows, header = [], None
        for sensor in SENSORS:
            where = f"idsensore='{sensor}' AND data >= '{year}-01-01T00:00:00' AND data < '{year + 1}-01-01T00:00:00'"
            _, text = query("g2hp-ar79", "csv", where=where, order="data ASC", limit=50000)
            header, *part = list(csv.reader(io.StringIO(text)))
            rows += part
        with open(target, "w", newline="", encoding="utf-8") as f:
            csv.writer(f, lineterminator="\n").writerows([header, *rows])
        print("downloaded", target.relative_to(RAW), f"{len(rows):,} records")
    last = RAW / "arpa_supplement" / "arpa_no2_hourly_2026-01-01T00.json"         # the hour that ends at midnight of 31 December 2025
    if not last.exists():
        last.parent.mkdir(parents=True, exist_ok=True)
        ids = ", ".join(f"'{s}'" for s in SENSORS)
        url, text = query("g2hp-ar79", "json", where=f"idsensore in ({ids}) AND data = '2026-01-01T00:00:00'", limit=1000)
        last.write_text(json.dumps({"url": url, "response": json.loads(text)}, indent=1), encoding="utf-8")


def istat():
    archives = RAW / "archives"
    unpack(fetch(ISTAT + "confini_amministrativi/non_generalizzati/2026/Limiti01012026.zip", archives / "Limiti01012026.zip"),
           RAW / "istat_boundaries", "Com01012026_WGS84")
    unpack(fetch(ISTAT + "basi_territoriali/2021/R03_21.zip", archives / "R03_21.zip"), RAW / "istat_sections_2021", "R03_21_WGS84")
    fetch("https://esploradati.istat.it/databrowser/DWL/PERMPOP/SUBCOM/Dati_regionali_2023.zip", RAW / "istat_sections_2023" / "Dati_regionali_2023.zip")


def osm():
    for area in ["nord-ovest", "nord-est"]:
        fetch(f"https://download.geofabrik.de/europe/italy/{area}-260101.osm.pbf", RAW / "osm" / f"{area}-260101.osm.pbf")


def municipi():
    fetch("https://dati.comune.milano.it/dataset/36ba21c2-8b48-43ce-bbe1-e236a8a49ff6/resource/99ecd085-0b04-4fb2-a66e-9795694d4fc4/"
          "download/ds379_municipi_label.geojson", RAW / "comune_milano_municipi" / "ds379_municipi_label.geojson")


def external():
    fetch("https://zenodo.org/records/21777031/files/GHAP_NO2_Y1K_2022_V1.nc?download=1", RAW / "external_no2" / "ghap" / "GHAP_NO2_Y1K_2022_V1.nc")
    archive = fetch("https://zenodo.org/records/19566932/files/COGs_no2_1km_annual_eu_v20250306.zip?download=1", RAW / "archives" / "COGs_no2_1km_annual_eu_v20250306.zip")
    for year in [2022, 2023]:
        unpack(archive, RAW / "external_no2" / "rimm", f"air_quality.no2_1km_s_{year}0101")


SOURCES = {"arpa": arpa, "istat": istat, "osm": osm, "municipi": municipi, "external": external}

if __name__ == "__main__":
    for name in sys.argv[1:] or SOURCES:
        print(f"[{name}]")
        SOURCES[name]()
    for manual in ["dusaf/DUSAF7.shp", "eea/PanEuropean_metadata.csv"]:
        if not (RAW / manual).exists():
            print("to be downloaded by hand (see data/raw/README.md):", manual)
