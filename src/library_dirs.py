"""
src/library_dirs.py
-------------------
Single source of truth for the tile-library directories.

The smart indexer scans these; the maintenance tools (duplicate cleaner,
optimiser, sanity check) must operate on the SAME set or they silently drift
out of sync (cleaning/optimising only a subset, false orphan counts). Kept in
its own dependency-free module so every consumer can import it without pulling
in heavy deps (skimage, torch).
"""
from pathlib import Path

PACK_DIR = Path("data/library_packs/tiles")   # ready-made packs (photo_packs.py)
OWN_DIR = Path("data/library_private/tiles")  # the user's own photos (photo_io.py)

LIBRARY_DIRS = [
    Path("data/library_starter/tiles"),
    Path("data/library_public/tiles"),
    Path("data/library_public_2/tiles"),
    Path("data/library_extended/tiles"),
    PACK_DIR,
    OWN_DIR,
    Path("data/tiles"),  # legacy downloader.py / get_* target (config.DATA_DIR)
]

# INVARIANT: data/tiles_hires (engine_smart.HIRES_DIR) must NEVER be listed
# here. It is a paste-time overlay keyed by filename, not a tile source: the
# indexer would index its files as separate library tiles (duplicates in the
# cKDTree) and the optimiser would crush them back to 250 px in-place — undoing
# the whole point of the hi-res overlay. Enforced by tests/test_hires_overlay.py.


PHOTO_CHOICES = ("all", "own", "downloaded")


def is_own(path) -> bool:
    """Whether an indexed photo lies in the user's own folder.

    Works on text: an index holds up to half a million paths, written with the
    separators of the system it was built on.
    """
    return f"/{OWN_DIR.parent.name}/" in "/" + str(path).replace("\\", "/")
