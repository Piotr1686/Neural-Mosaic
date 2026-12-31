"""
src/tools/build_photo_backup.py
-------------------------------
Packs the small free-licence photo pack into one ZIP: the copy the program uses
when COCO's server does not answer (``src/photo_packs.py``).

    python -m src.tools.build_photo_backup FOLDER

Missing photos are downloaded into FOLDER/tiles first, so the command can be
repeated. The ZIP holds the photos and LICENCES.csv with the licence and the
author's page of each. The same photos always give the same file; its SHA-256
belongs in BACKUP_SHA256.
"""
import argparse
import csv
import hashlib
import zipfile
from pathlib import Path

from PIL import Image

from src.photo_packs import (BACKUP_NAME, LICENCE_FILE, NON_COMMERCIAL, PACK_SIZES,
                             PackDownloader, pack_rows)

README = """Backup photo pack for Neural-Mosaic (https://github.com/Piotr1686/Neural-Mosaic)

The photos come from the COCO dataset (https://cocodataset.org) and were taken by
Flickr users. LICENCES.csv lists the licence and the author's page of every file.
Files with "_crop_" in the name were cut from the photo with the same number; the
others are unchanged. To have a photo removed, open an issue on the page above.
"""


def check(tiles: Path, licences: Path) -> list:
    """The photo files, after checking that all are whole, listed and free."""
    files = sorted(tiles.glob("*.jpg"))
    wanted = len(pack_rows(PACK_SIZES[0], free_only=True))
    if len(files) != wanted:
        raise SystemExit(f"{len(files)} files instead of {wanted}")
    with open(licences, encoding="utf-8", newline="") as fh:
        listed = {r["file"]: r for r in csv.DictReader(fh)}
    for path in files:
        row = listed.get(path.name)
        if not row or not row["page"] or NON_COMMERCIAL in row["licence"] or "ND" in row["licence"]:
            raise SystemExit(f"{path.name}: no free licence on the list")
        with Image.open(path) as img:
            img.load()
    return files


def build(files: list, licences: Path, target: Path) -> str:
    """Write the ZIP and return its SHA-256."""
    def add(pack, name, content):
        # A fixed date: the same photos must give the same checksum.
        pack.writestr(zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0)), content)

    with zipfile.ZipFile(target, "w", zipfile.ZIP_STORED) as pack:
        add(pack, "README.txt", README)
        add(pack, LICENCE_FILE, licences.read_bytes())
        for path in files:
            add(pack, f"tiles/{path.name}", path.read_bytes())
    digest = hashlib.sha256()
    with open(target, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main():
    parser = argparse.ArgumentParser(description="Build the backup photo pack")
    parser.add_argument("folder", type=Path)
    folder = parser.parse_args().folder
    PackDownloader(PACK_SIZES[0], free_only=True, dest=folder / "tiles", library=[]).run()
    licences = folder / LICENCE_FILE
    files = check(folder / "tiles", licences)
    digest = build(files, licences, folder / BACKUP_NAME)
    size = (folder / BACKUP_NAME).stat().st_size
    print(f"{len(files)} photos, {size / 1e6:.0f} MB\nSHA-256 {digest}")


if __name__ == "__main__":
    main()
