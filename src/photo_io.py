"""
src/photo_io.py
---------------
Opening photos the right way up, and adding the user's own to the library.

Phones store a portrait photo lying on its side, with a note (EXIF orientation)
on how to turn it. Pillow does not follow that note by itself.
"""
import hashlib
import io
import logging
import os
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Callable, Optional

from PIL import Image, ImageOps

from src.library_dirs import OWN_DIR

logger = logging.getLogger(__name__)

ORIENTATION = 0x0112            # EXIF tag; 1 = already upright
OWN_SHORT_SIDE = 640            # px; the photo packs have about 480
WORKERS = 4
PHOTO_TYPES = (".jpg", ".jpeg", ".png", ".webp", ".bmp")
# Not readable here, but named in the report instead of silently left out.
PHONE_TYPES = (".heic", ".heif")


def upright(img: Image.Image) -> Image.Image:
    """The image turned as its EXIF note says; the same object if it has none."""
    try:
        if img.getexif().get(ORIENTATION, 1) in range(2, 9):
            return ImageOps.exif_transpose(img)
    except Exception as exc:            # a damaged note must not lose the photo
        logger.debug("EXIF ignored: %s", exc)
    return img


def open_photo(path) -> Image.Image:
    """Load a photo as RGB, the right way up."""
    with Image.open(path) as img:
        return upright(img).convert("RGB")


def library_copy(content: bytes, short_side: int = OWN_SHORT_SIDE) -> Image.Image:
    """The picture to keep in the library: upright and no larger than needed."""
    with Image.open(io.BytesIO(content)) as img:
        # JPEG only: decode at a reduced size, still at least twice the target.
        img.draft("RGB", (2 * short_side, 2 * short_side))
        img = upright(img)
        if img.mode in ("RGBA", "LA", "PA") or "transparency" in img.info:
            # Transparent parts turn white, not whatever colour hides there.
            img = img.convert("RGBA")
            white = Image.new("RGBA", img.size, "white")
            img = Image.alpha_composite(white, img)
        img = img.convert("RGB")
        scale = short_side / min(img.size)
        if scale < 1:
            img = img.resize([max(1, round(side * scale)) for side in img.size],
                             Image.Resampling.LANCZOS)
        return img


def photos_in(folder, skip: Path = OWN_DIR) -> list:
    """All photos in a folder and its subfolders, by name.

    ``skip`` is left out: copies already in the library would come in twice.
    """
    skip, found = Path(skip).resolve(), []
    for root, dirs, files in os.walk(folder):
        if Path(root).resolve() == skip:
            dirs.clear()
            continue
        dirs.sort()
        found += [Path(root) / name for name in sorted(files)
                  if name.lower().endswith(PHOTO_TYPES + PHONE_TYPES)
                  and not name.startswith(".")]
    return found


class PhotoImporter:
    """Copies the user's photos into the library; the originals stay untouched.

    The name of a copy holds a fingerprint of the original, so two different
    photos called IMG_0001.jpg both fit and the same photo is not added twice.
    """

    def __init__(self, paths, dest: Path = OWN_DIR):
        self.paths, self.dest = [Path(p) for p in paths], Path(dest)
        self.on_progress: Optional[Callable[[int, int], None]] = None
        self.already = 0                # photos that were in the library before
        self.failed: list = []          # names of files that are not readable photos
        self._stop = threading.Event()
        self._marks: set = set()        # fingerprints of the photos in dest
        self._lock = threading.Lock()

    def stop(self):
        self._stop.set()

    def run(self) -> int:
        """Returns the number of photos added."""
        self.dest.mkdir(parents=True, exist_ok=True)
        self._marks = {p.stem.rsplit("_", 1)[-1] for p in self.dest.glob("*.jpg")}
        added = 0
        # Decoding releases the GIL, so threads help.
        with ThreadPoolExecutor(WORKERS) as pool:
            for done, new in enumerate(pool.map(self._add, self.paths), 1):
                added += new
                if self.on_progress:
                    self.on_progress(done, len(self.paths))
        return added

    def _add(self, src: Path) -> bool:
        """Copy one photo. False: stopped, already there or unreadable."""
        if self._stop.is_set():
            return False
        try:
            content = src.read_bytes()
            mark = hashlib.sha256(content).hexdigest()[:10]
            with self._lock:
                if mark in self._marks:
                    self.already += 1
                    return False
                self._marks.add(mark)
            target = self.dest / f"{src.stem}_{mark}.jpg"
            partial = target.with_name(target.name + ".part")
            library_copy(content).save(partial, "JPEG", quality=90)
            partial.replace(target)
            return True
        except Exception as exc:        # one bad file must not stop the rest
            logger.warning("Not added: %s (%s)", src, exc)
            self.failed.append(src.name)
            return False
