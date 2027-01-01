"""
src/indexer_smart.py
--------------------
Builds the SmartEngine colour index from the tile library.

Each image is reduced to a 5×5 pixel grid and converted to CIELAB colour
space, producing a 75-dimensional feature vector (25 pixels × 3 channels).
The vector is extended to 79 dimensions by appending the mean-L values for
the four border strips of the 5×5 grid (top row, right column, bottom row,
left column), each scaled by EDGE_WEIGHT to give them meaningful influence
during edge-aware matching.

The grid is laid over a CENTRE CROP of the image, not the whole frame: that is
all the engine pastes (SmartEngine._smart_crop), so the edges of a wide photo
never reach a square tile and must not take part in matching. Which part is
kept depends on the tile's proportions, so the index stores one grid for each
of ASPECTS; the engine turns the ones a shape needs into features. The ready
features in the index are those of the square crop.

The resulting feature matrix and file paths are persisted to a pickle file
so SmartEngine can load them instantly at runtime.
"""
import os
import pickle
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import skimage.color
from PIL import Image
from tqdm import tqdm

from src.library_dirs import LIBRARY_DIRS  # single source of truth (re-exported)
from src.photo_io import open_photo

# Must match EDGE_WEIGHT in engine_smart.py.
EDGE_WEIGHT = 2.0

SCHEMA_VERSION = "5x5_edge_aspects"
# Tile proportions (width / height) with a colour grid of their own. Tiles of all
# shapes gather around these; anything longer uses the nearest one.
ASPECTS = (1 / 3, 1 / 2, 2 ** -0.5, 1.0, 2 ** 0.5, 2.0, 3.0)
SQUARE = ASPECTS.index(1.0)
EXCLUDED_FILE = "excluded.txt"     # names to skip, written by the Tile Library tab
VALID_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}
BATCH = 2048                      # images per LAB conversion and progress step
WORKERS = min(8, os.cpu_count() or 1)


def centre_box(width: int, height: int, aspect: float = 1.0) -> tuple:
    """Part of an image that SmartEngine._smart_crop keeps for a tile of this aspect."""
    if width / height > aspect:
        w, h = max(1, int(height * aspect)), height
    else:
        w, h = width, max(1, int(width / aspect))
    left, top = (width - w) // 2, (height - h) // 2
    return left, top, left + w, top + h


def colour_grids(path, aspects=ASPECTS) -> np.ndarray:
    """Mean RGB of the 5×5 fields of each centre crop, as uint8 (aspects, 5, 5, 3)."""
    img = open_photo(path)
    return np.stack([np.asarray(img.resize((5, 5), Image.Resampling.BOX,
                                           box=centre_box(*img.size, aspect)))
                     for aspect in aspects])


def colour_grid(path) -> np.ndarray:
    """The grid of the centre square alone, as uint8 (5, 5, 3)."""
    return colour_grids(path, (1.0,))[0]


def grid_features(grids: np.ndarray) -> np.ndarray:
    """(N, 5, 5, 3) uint8 RGB grids -> (N, 79) float32 features.

    Scaling must match SmartEngine._compute_sector_feature exactly.
    """
    lab = skimage.color.rgb2lab(np.asarray(grids) / 255.0)
    light = lab[..., 0] / 100.0                     # L: 0..100  → 0..1
    # Mean L of the 4 border strips, scaled so they contribute ~15% of the
    # Euclidean distance.
    edges = np.stack([light[:, 0, :].mean(axis=1),       # top row
                      light[:, :, 4].mean(axis=1),       # right column
                      light[:, 4, :].mean(axis=1),       # bottom row
                      light[:, :, 0].mean(axis=1)],      # left column
                     axis=1).astype(np.float32) * EDGE_WEIGHT
    lab[..., 0] = light
    lab[..., 1:] = (lab[..., 1:] + 128) / 255.0     # a, b: -128..127 → 0..1
    return np.concatenate([lab.reshape(len(lab), 75).astype(np.float32), edges], axis=1)


def excluded_names(folder) -> set:
    """File names the user marked as bad tiles in this folder."""
    try:
        text = (Path(folder) / EXCLUDED_FILE).read_text(encoding="utf-8")
    except FileNotFoundError:
        return set()
    return {line.strip() for line in text.splitlines() if line.strip()}


class SmartIndexer:
    """Scans a tile library and builds a CIELAB feature index for SmartEngine.

    Args:
        library_path: Directory containing the tile images (searched recursively).
                      If None, all LIBRARY_DIRS are scanned.
        index_path:   Destination path for the serialised index pickle file.
    """

    def __init__(self, library_path=None, index_path="data/smart_index.pkl"):
        self.library_path = library_path
        self.index_path = index_path

        Path(self.index_path).parent.mkdir(parents=True, exist_ok=True)
        for lib_dir in LIBRARY_DIRS:
            lib_dir.mkdir(parents=True, exist_ok=True)

    def run(self):
        """Scan the library, extract features, and write the index to disk."""
        print("--- SMART INDEXER ---")

        image_paths = []

        if self.library_path:
            scan_dirs = [Path(self.library_path)]
        else:
            scan_dirs = LIBRARY_DIRS

        for lib_dir in scan_dirs:
            # Count from the same recursive walk that collects paths, so the
            # printed count matches what is actually indexed (the old top-level
            # glob omitted subfolders and .bmp, and scanned each dir twice).
            before, skipped = len(image_paths), 0
            for root, _dirs, files in os.walk(lib_dir):
                bad = excluded_names(root)
                for file in files:
                    if file in bad:
                        skipped += 1
                    elif os.path.splitext(file)[1].lower() in VALID_EXTENSIONS:
                        image_paths.append(os.path.join(root, file))
            print(f"  {lib_dir}: {len(image_paths) - before} images"
                  + (f" ({skipped} excluded)" if skipped else ""))

        if not image_paths:
            print("No images found! Place tile images in one of the LIBRARY_DIRS.")
            return

        print(f"Found {len(image_paths)} images. Extracting features...")

        def load(path):
            try:
                return colour_grids(path)
            except Exception as e:
                print(f"Error processing {path}: {e}")
                return None

        grids = []
        features = []
        valid_paths = []

        # Decoding releases the GIL, so threads help; map() keeps the order.
        with ThreadPoolExecutor(WORKERS) as pool, tqdm(total=len(image_paths)) as bar:
            for start in range(0, len(image_paths), BATCH):
                batch = image_paths[start:start + BATCH]
                loaded = [(p, g) for p, g in zip(batch, pool.map(load, batch))
                          if g is not None]
                if loaded:
                    valid_paths.extend(p for p, _ in loaded)
                    grids.append(np.stack([g for _, g in loaded]))
                    features.append(grid_features(grids[-1][:, SQUARE]))
                bar.update(len(batch))

        if features:
            data = {
                "paths": valid_paths,
                "features": np.concatenate(features),
                "grids": np.concatenate(grids),
                "aspects": ASPECTS,
                "schema_version": SCHEMA_VERSION,
                "feature_dim": 79,
                "upright": True,        # measured after turning by EXIF
            }
            # Swap in only a complete file: an interrupted write must not cost
            # the user the index that worked.
            target = Path(self.index_path)
            partial = target.with_name(target.name + ".part")
            with open(partial, "wb") as f:
                pickle.dump(data, f)
            partial.replace(target)

            print(f"Successfully indexed {len(valid_paths)} images.")
            print(f"Index saved to: {self.index_path}")
        else:
            print("Indexing failed — no valid features extracted.")


if __name__ == "__main__":
    idx = SmartIndexer()
    idx.run()
