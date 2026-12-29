"""
src/tools/build_photo_packs.py
------------------------------
Choose COCO photos for the ready-made tile packs (5k / 20k / 40k).

The packs are LISTS of COCO photo numbers, not photos: the program downloads
the pictures from COCO's public server. A pack is picked "to demand": k-means
over patches of real photos gives the colour patterns mosaics ask for, then
each pattern takes the nearest unused photo. The packs are nested, so moving
to a bigger one only adds photos.

Left out: photos whose licence forbids derivatives, and near-duplicates.

Needs the author's own library index (COCO photos already in library_public)
and COCO's annotation archives in DATA_DIR. Uses CUDA when available.

Usage:  python -m src.tools.build_photo_packs DATA_DIR
Output: DATA_DIR/pack_all.csv   every licence that allows derivatives
        DATA_DIR/pack_free.csv  only licences that also allow commercial use
"""
import csv
import json
import os
import re
import sys
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"

import numpy as np
import torch
from PIL import Image
from skimage.color import rgb2lab

from src.engine_smart import SmartEngine

SIZES = (5000, 20000, 40000)
# COCO licence id -> short name. 3 and 6 are NoDerivs: a mosaic crops and tints.
LICENCES = {1: "CC BY-NC-SA 2.0", 2: "CC BY-NC 2.0", 4: "CC BY 2.0",
            5: "CC BY-SA 2.0", 7: "No known copyright restrictions",
            8: "United States Government Work"}
FREE = (4, 5, 7, 8)
ARCHIVES = (                 # (archive, member, split, file prefix in the library)
    ("image_info_unlabeled2017.zip", "annotations/image_info_unlabeled2017.json",
     "unlabeled2017", "coco_"),
    ("annotations_trainval2017.zip", "annotations/captions_train2017.json",
     "train2017", "coco_train_"),
)
DEMAND_PHOTOS = 2500
DEMAND_PATCHES = 500_000
SAME_COLOURS = 0.20          # feature distance under which two photos are compared
SAME_PICTURE = 0.97          # correlation of 32 px greyscale thumbnails


def coco_records(data_dir: Path) -> dict:
    """``{library file stem: record}`` for every photo COCO describes."""
    out = {}
    for archive, member, split, prefix in ARCHIVES:
        with zipfile.ZipFile(data_dir / archive) as zf:
            images = json.loads(zf.read(member))["images"]
        for im in images:
            flickr = re.search(r"/(\d+)_[0-9a-z]+", im["flickr_url"])
            out[f"{prefix}{im['id']}"] = {
                "id": im["id"], "split": split, "licence": im["license"],
                "page": f"https://www.flickr.com/photo.gne?id={flickr.group(1)}"
                if flickr else im["flickr_url"]}
    return out


def record_key(path) -> str:
    """Library file name -> key of `coco_records` (leading zeros dropped)."""
    m = re.fullmatch(r"(coco_(?:train_)?)0*(\d+)", Path(path).stem)
    return m.group(1) + m.group(2) if m else ""


def demand(paths, rng) -> np.ndarray:
    """Colour features of random patches of the given photos."""
    def patches(path):
        try:
            with Image.open(path) as im:
                rgb = np.asarray(im.convert("RGB").resize((120, 90), Image.BOX))
        except OSError:
            return np.zeros((0, 75), np.float32)
        lab = rgb2lab(rgb / 255.0).astype(np.float32)
        lab[..., 0] /= 100
        lab[..., 1:] = (lab[..., 1:] + 128) / 255
        return lab.reshape(18, 5, 24, 5, 3).transpose(0, 2, 1, 3, 4).reshape(-1, 75)

    with ThreadPoolExecutor(8) as pool:
        D = np.concatenate(list(pool.map(patches, paths)))
    return D[rng.permutation(len(D))[:DEMAND_PATCHES]]


def nearest(A, B, k=1, step=2000, exclude=None):
    """Distances and indices of the k nearest rows of B for each row of A."""
    bb = (B * B).sum(1)
    if exclude is not None:
        bb = torch.where(exclude, torch.inf, bb)
    dist, idx = [], []
    for s in range(0, len(A), step):
        a = A[s:s + step]
        d, i = (bb[None] - 2 * a @ B.T).topk(k, largest=False)
        dist.append((d + (a * a).sum(1)[:, None]).clamp(min=0).sqrt())
        idx.append(i)
    return torch.cat(dist), torch.cat(idx)


def kmeans(D, n, rounds=8):
    gen = torch.Generator(D.device).manual_seed(0)
    C = D[torch.randperm(len(D), device=D.device, generator=gen)[:n]].clone()
    for _ in range(rounds):
        lab = nearest(D, C, step=8000)[1][:, 0]
        count = torch.bincount(lab, minlength=n).float()[:, None]
        total = torch.zeros_like(C).index_add_(0, lab, D)
        C = torch.where(count > 0, total / count.clamp(min=1), C)
    return C


def drop_duplicates(paths, X) -> np.ndarray:
    """Mask of photos to keep: one of each group of near-identical pictures."""
    dist, idx = nearest(X, X, k=6)
    a, col = torch.nonzero(dist < SAME_COLOURS, as_tuple=True)
    pairs = torch.stack([a, idx[a, col]], 1).cpu().numpy()
    pairs = pairs[pairs[:, 0] < pairs[:, 1]]

    def thumb(i):
        with Image.open(paths[i]) as im:
            t = np.asarray(im.convert("L").resize((32, 32), Image.BOX), np.float32)
        t = t - t.mean()
        return t.ravel() / max(np.linalg.norm(t), 1e-3)

    used = np.unique(pairs)
    with ThreadPoolExecutor(8) as pool:
        thumbs = dict(zip(used.tolist(), pool.map(thumb, used.tolist())))
    keep = np.ones(len(paths), bool)
    for i, j in pairs.tolist():
        if keep[i] and keep[j] and float(thumbs[i] @ thumbs[j]) > SAME_PICTURE:
            keep[j] = False
    print(f"near-duplicates: {(~keep).sum()} dropped, {len(pairs)} pairs compared")
    return keep


def pick(centres, X):
    """Nested choice: ``[(row of X, pack size)]``."""
    used = torch.zeros(len(X), dtype=torch.bool, device=X.device)
    chosen = []
    for C in centres:
        size, want = len(C), min(len(C), len(X)) - len(chosen)
        if chosen:           # patterns the smaller pack covers worst come first
            have = X[torch.tensor([i for i, _ in chosen], device=X.device)]
            C = C[nearest(C, have)[0][:, 0].argsort(descending=True)]
        todo = C[:want]
        while len(todo):     # a photo goes to the first pattern asking for it
            idx = nearest(todo, X, k=min(64, len(X)), step=1000,
                          exclude=used)[1].cpu().numpy()
            taken, missed = set(), []
            for row, options in enumerate(idx):
                got = next((i for i in options.tolist() if i not in taken), None)
                if got is None:
                    missed.append(row)
                else:
                    taken.add(got)
                    chosen.append((got, size))
            used[torch.tensor(sorted(taken), device=X.device)] = True
            todo = todo[missed]
    return chosen


def main():
    data_dir, t0 = Path(sys.argv[1]), time.time()
    records = coco_records(data_dir)
    engine = SmartEngine()
    device = "cuda" if torch.cuda.is_available() else "cpu"
    rng = np.random.default_rng(5)
    rows = [records.get(record_key(p)) for p in engine.paths]
    sample = rng.choice(len(rows), DEMAND_PHOTOS, replace=False)
    D = torch.from_numpy(demand([engine.paths[i] for i in sample], rng)).to(device)
    print(f"demand: {tuple(D.shape)} at {time.time() - t0:.0f}s")

    allowed = np.array([i for i, r in enumerate(rows) if r and r["licence"] in LICENCES])
    known = sum(r is not None for r in rows)
    print(f"COCO photos in the library: {known}, licence allows use: {len(allowed)}")
    X = torch.from_numpy(np.asarray(engine.features, np.float32)[allowed, :75]).to(device)
    keep = drop_duplicates([engine.paths[i] for i in allowed], X)
    allowed, X = allowed[keep], X[torch.from_numpy(keep).to(device)]
    centres = [kmeans(D, n) for n in SIZES]
    print(f"patterns ready at {time.time() - t0:.0f}s")

    licence = np.array([rows[i]["licence"] for i in allowed])
    for name, ok in (("all", np.ones(len(allowed), bool)), ("free", np.isin(licence, FREE))):
        chosen = pick(centres, X[torch.from_numpy(ok).to(device)])
        pool = allowed[ok]
        with open(data_dir / f"pack_{name}.csv", "w", newline="", encoding="utf-8") as fh:
            out = csv.writer(fh)
            out.writerow(["pack", "split", "id", "licence", "page"])
            for i, size in chosen:
                r = rows[pool[i]]
                out.writerow([size, r["split"], r["id"], LICENCES[r["licence"]], r["page"]])
        print(f"pack_{name}: {len(chosen)} of a pool of {len(pool)} "
              f"at {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
