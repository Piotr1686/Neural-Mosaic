"""
src/photo_packs.py
------------------
Ready-made photo packs: downloads the COCO photos on a list and cuts the crops.

The lists (``assets/packs/``) are chosen by ``src/tools/build_photo_packs.py``.
They hold photo numbers, licences and links, not photos: each picture comes
from COCO's public server. Packs are nested, and files already on disk are
skipped, so an interrupted or bigger download only fetches what is missing.
A photo that is gone from the server is replaced by one of its two spares from
the list; the next run asks for the original again, so nothing has to be noted.
When the whole server fails, a copy of the small free-licence pack is taken from
the program's GitHub page (made by ``src/tools/build_photo_backup.py``).
"""
import csv
import gzip
import hashlib
import io
import logging
import re
import shutil
import threading
import time
import zipfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Callable, Optional

import requests
from PIL import Image

from src.library_dirs import LIBRARY_DIRS, PACK_DIR
from src.net import new_session

logger = logging.getLogger(__name__)

LIST_DIR = Path(__file__).resolve().parent.parent / "assets" / "packs"
PACK_SIZES = (5000, 20000)
# The same bucket as http://images.cocodataset.org, whose HTTPS name has no
# valid certificate.
SERVER = "https://s3.amazonaws.com/images.cocodataset.org"
PREFIXES = {"unlabeled2017": "coco_", "train2017": "coco_train_"}
NON_COMMERCIAL = "-NC"
PHOTO_KB = 150                  # average photo, for size estimates
WORKERS = 6
ATTEMPTS = 3
GONE = ("HTTP 403", "HTTP 404")  # the photo is not on the server any more
GIVE_UP_AFTER = 30              # failures in a row, with nothing in between
LICENCE_FILE = "LICENCES.csv"

# The copy for the day COCO's server fails: PACK_SIZES[0] photos, free licences.
BACKUP_NAME = "neural-mosaic-photos-5000-free.zip"
BACKUP_URL = ("https://github.com/Piotr1686/Neural-Mosaic/releases/download/"
              f"photos-1/{BACKUP_NAME}")
BACKUP_SHA256 = "0027777509fc03c564bc01d2b61963b31b8d902e833838dd9fc55e5b44247b95"


def crop_box(crop: str, width: int, height: int) -> tuple:
    """Pixel box of a `crop` cell ("left top side") in a photo of any size.

    Left and top are fractions of the width and height, side of the shorter one.
    """
    left, top, side = map(float, crop.split())
    side = max(1, round(side * min(width, height)))
    left = min(round(left * width), width - side)
    top = min(round(top * height), height - side)
    return left, top, left + side, top + side


def photo_name(row: dict) -> str:
    """File name of a list row; crops of one photo differ by their position."""
    stem = f"{PREFIXES[row['split']]}{int(row['id']):012d}"
    if row["crop"]:
        left, top, _ = row["crop"].split()
        stem += f"_crop_{round(float(left) * 1e4):04d}_{round(float(top) * 1e4):04d}"
    return stem + ".jpg"


def pack_rows(size: int, free_only: bool = False) -> list:
    """The list rows of a pack: whole photos and crops.

    The key ``spares`` of a row holds the rows to use when its photo is gone,
    best first.
    """
    if size not in PACK_SIZES:
        raise ValueError(f"Unknown pack size {size}. Choose from: {PACK_SIZES}")
    path = LIST_DIR / f"photos_{'free' if free_only else 'all'}.csv.gz"
    with gzip.open(path, "rt", encoding="utf-8", newline="") as fh:
        rows = []
        for row in csv.DictReader(fh):
            if int(row["pack"]) > size:
                continue
            if row["spare"]:            # spares follow the row they stand in for
                rows[-1]["spares"].append(row)
            else:
                rows.append({**row, "spares": []})
        return rows


class PackDownloader:
    """Downloads one pack into the tile library.

    Args:
        size:      A value of PACK_SIZES.
        free_only: Use the list without non-commercial licences.
        dest:      Target directory.
        library:   Directories searched for photos the user already has.
    """

    def __init__(self, size: int, free_only: bool = False, dest: Path = PACK_DIR,
                 library=LIBRARY_DIRS):
        self.size, self.free_only = size, free_only
        self.dest, self.library = Path(dest), [Path(d) for d in library]
        self.session = new_session()
        self.on_progress: Optional[Callable[[int, int], None]] = None
        self.on_message: Callable[[str], None] = print
        self._stop = threading.Event()
        self._here: set = set()         # files in dest, set by jobs()
        self._have: set = set()         # the same and the rest of the library

    def stop(self):
        self._stop.set()

    @property
    def stopped(self) -> bool:
        return self._stop.is_set()

    # --- plan -----------------------------------------------------------------

    def jobs(self) -> list:
        """``[(split, id, [missing rows])]``: one entry per photo to download.

        A crop is always cut from COCO's original: a copy the user already has
        may have been shrunk.
        """
        self._here = {p.name for p in self.dest.glob("*.jpg")}
        self._have = set(self._here)
        for folder in self.library:
            if folder.is_dir():
                self._have.update(p.name for p in folder.glob("coco_*.jpg"))
        wanted: dict = {}
        for row in pack_rows(self.size, self.free_only):
            if not self._on_disk(row):
                wanted.setdefault((row["split"], row["id"]), []).append(row)
        return [(split, number, rows) for (split, number), rows in wanted.items()]

    def _on_disk(self, row: dict) -> bool:
        return photo_name(row) in (self._here if row["crop"] else self._have)

    # --- download -------------------------------------------------------------

    def run(self) -> int:
        """Fetch what is missing. Returns the number of new files."""
        jobs = self.jobs()
        if not jobs:
            self.on_message("Photo pack: everything is already on disk.")
            return 0
        self.dest.mkdir(parents=True, exist_ok=True)
        for left in self.dest.glob("*.part"):       # from an interrupted run
            left.unlink(missing_ok=True)
        need = len(jobs) * PHOTO_KB * 1024
        free = shutil.disk_usage(self.dest).free
        if free < need * 1.2:
            raise OSError(f"not enough disk space: about {need / 1e9:.1f} GB needed, "
                          f"{free / 1e9:.1f} GB free")
        self.on_message(f"Photo pack: downloading {len(jobs)} photos "
                        f"(about {need / 1e9:.1f} GB)...")
        saved, replaced, failed, in_a_row, done = 0, 0, Counter(), 0, 0
        gave_up = False
        with ThreadPoolExecutor(WORKERS) as pool:
            futures = [pool.submit(self._fetch, *job) for job in jobs]
            for future in as_completed(futures):
                if future.cancelled():
                    continue
                count, spares, problem = future.result()
                done += 1
                saved += count
                replaced += spares
                if problem:
                    failed[problem] += 1
                    in_a_row += 1
                elif count:
                    in_a_row = 0
                if in_a_row >= GIVE_UP_AFTER and not self.stopped:
                    self.on_message("Photo pack: too many failures in a row, giving up.")
                    gave_up = True
                    self.stop()
                if self.stopped:
                    for waiting in futures:
                        waiting.cancel()
                if self.on_progress:
                    self.on_progress(done, len(jobs))
        if gave_up:
            saved += self._from_backup()
        self._write_licences()
        if replaced:
            self.on_message(f"Photo pack: {replaced} files come from similar photos, "
                            "because the originals are gone from the server.")
        if failed:
            self.on_message("Not downloaded: " + ", ".join(
                f"{n} ({reason})" for reason, n in failed.most_common())
                + ". Start the same pack again to retry.")
        return saved

    def _fetch(self, split: str, number: str, rows: list) -> tuple:
        """``(files saved, spares among them, problem)`` for one photo's rows."""
        saved, gone = self._download(split, number, rows)
        if gone not in GONE:
            return saved, 0, gone
        unsolved = ""
        for row in rows:
            problem = gone
            for spare in row["spares"]:
                if self._on_disk(spare):            # from an earlier run
                    problem = ""
                    break
                count, problem = self._download(spare["split"], spare["id"], [spare])
                saved += count
                if problem not in GONE:
                    break
            unsolved = unsolved or problem
        return saved, saved, unsolved

    def _download(self, split: str, number: str, rows: list) -> tuple:
        """``(files saved, problem)`` for one photo and the crops cut from it."""
        url = f"{SERVER}/{split}/{int(number):012d}.jpg"
        problem = ""
        for attempt in range(ATTEMPTS):
            if self.stopped:
                return 0, ""
            try:
                reply = self.session.get(url, timeout=30)
                if reply.ok:
                    return self._save(reply.content, rows), ""
                problem = f"HTTP {reply.status_code}"
                if problem in GONE:
                    break
            except requests.exceptions.SSLError:
                return 0, "certificate not trusted"
            except requests.RequestException as exc:
                problem = type(exc).__name__
            except OSError as exc:          # damaged picture or a full disk
                problem = type(exc).__name__
            self._stop.wait(2 * (attempt + 1))
        return 0, problem

    def _save(self, content: bytes, rows: list) -> int:
        with Image.open(io.BytesIO(content)) as img:
            img.load()                      # a truncated file fails here
            for row in rows:
                target = self.dest / photo_name(row)
                partial = target.with_name(target.name + ".part")
                if row["crop"]:
                    img.convert("RGB").crop(crop_box(row["crop"], *img.size)).save(
                        partial, "JPEG", quality=92)
                else:
                    partial.write_bytes(content)
                partial.replace(target)
        return len(rows)

    # --- copy on GitHub -------------------------------------------------------

    def _from_backup(self) -> int:
        """Take the missing photos from the copy. Returns the number of files.

        ``stopped`` stays set when the copy could not be used either.
        """
        self.on_message(f"The photo server does not answer. Trying the copy on GitHub: "
                        f"{PACK_SIZES[0]} photos, free licences only.")
        archive = self.dest.parent / (BACKUP_NAME + ".part")
        self._stop.clear()
        try:
            if self._fetch_backup(archive):
                saved = self._unpack(archive)
                archive.unlink()
                self.on_message(f"Photo pack: {saved} files from the copy. Start the pack "
                                "again another day to get the rest.")
                return saved
        except (requests.RequestException, OSError, zipfile.BadZipFile) as exc:
            logger.warning("Photo copy: %s", exc)
            self.on_message(f"The copy cannot be downloaded ({type(exc).__name__}).")
        self.stop()
        return 0

    def _fetch_backup(self, archive: Path) -> bool:
        """Download the copy, going on from a part left by an earlier try."""
        here = archive.stat().st_size if archive.is_file() else 0
        with self.session.get(BACKUP_URL, stream=True, timeout=30,
                              headers={"Range": f"bytes={here}-"} if here else {}) as reply:
            if reply.status_code != 416:            # 416: the part is the whole file
                reply.raise_for_status()
                if reply.status_code != 206:        # the server starts from the beginning
                    here = 0
                total = here + int(reply.headers.get("Content-Length", 0))
                with open(archive, "ab" if here else "wb") as out:
                    for chunk in reply.iter_content(1 << 20):
                        if self.stopped:
                            return False
                        out.write(chunk)
                        here += len(chunk)
                        if self.on_progress and total:
                            self.on_progress(min(here, total), total)
        digest = hashlib.sha256()
        with open(archive, "rb") as fh:
            for chunk in iter(lambda: fh.read(1 << 20), b""):
                digest.update(chunk)
        if digest.hexdigest() != BACKUP_SHA256:
            archive.unlink()
            raise OSError("wrong checksum")
        return True

    def _unpack(self, archive: Path) -> int:
        """Copy the photos not on disk yet out of the archive."""
        have = {p.name for p in self.dest.glob("*.jpg")} | self._have
        saved = 0
        with zipfile.ZipFile(archive) as pack:
            for member in pack.namelist():
                name = Path(member).name
                if name.endswith(".jpg") and name not in have:
                    partial = self.dest / (name + ".part")
                    partial.write_bytes(pack.read(member))
                    partial.replace(self.dest / name)
                    saved += 1
        return saved

    # --- licences -------------------------------------------------------------

    def _write_licences(self):
        """Licence and author's page of every downloaded file, next to them."""
        # By photo, so crops from an older version of the list are covered too.
        photos = {photo_name({**r, "crop": ""}): r for free in (False, True)
                  for row in pack_rows(max(PACK_SIZES), free)
                  for r in (row, *row["spares"])}
        rows = {p.name: photos.get(re.sub(r"_crop_\d+_\d+", "", p.name))
                for p in self.dest.glob("*.jpg")}
        names = sorted(n for n, r in rows.items() if r)
        with open(self.dest.parent / LICENCE_FILE, "w", newline="",
                  encoding="utf-8") as fh:
            out = csv.writer(fh)
            out.writerow(["file", "licence", "page"])
            out.writerows([n, rows[n]["licence"], rows[n]["page"]] for n in names)
        limited = sum(NON_COMMERCIAL in rows[n]["licence"] for n in names)
        if self.free_only and limited:
            self.on_message(f"Note: {limited} files from an earlier pack still have "
                            f"non-commercial licences (see {self.dest.parent / LICENCE_FILE}).")


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Download a ready-made photo pack")
    parser.add_argument("size", type=int, choices=PACK_SIZES)
    parser.add_argument("--free-only", action="store_true",
                        help="only licences that also allow commercial use")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    pack, last = PackDownloader(args.size, args.free_only), [0.0]

    def progress(done, total):
        if time.time() - last[0] > 5 or done == total:
            last[0] = time.time()
            print(f"  {done}/{total}")

    pack.on_progress = progress
    print(f"Saved {pack.run()} files in {pack.dest}. Next: python -m src.indexer_smart")


if __name__ == "__main__":
    main()
