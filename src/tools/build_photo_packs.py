"""
src/tools/build_photo_packs.py
------------------------------
Choose COCO photos for the ready-made tile packs (5k / 20k / 40k).

The packs are LISTS of COCO photo numbers, not photos: the program downloads
the pictures from COCO's public server. A pack is picked "to demand": k-means
over patches of real photos gives the colour patterns mosaics ask for, then
each pattern takes the nearest unused photo. The packs are nested, so moving
to a bigger one only adds photos.

Each pack also gets CROPS of its own photos (one per ten photos). In a whole
photo a strong colour rarely fills the frame, so saturated places of the target
have nothing to match; a crop of the same photo does, with nothing extra to
download. A crop row repeats the photo's number and fills the `crop` column.

Left out: photos whose licence forbids derivatives, and near-duplicates.

Needs the author's own library index (COCO photos already in library_public)
and COCO's annotation archives in DATA_DIR. Uses CUDA when available.

Usage:  python -m src.tools.build_photo_packs DATA_DIR [INDEX.pkl]
Output: DATA_DIR/pack_all.csv   every licence that allows derivatives
        DATA_DIR/pack_free.csv  only licences that also allow commercial use
        assets/packs/*.csv.gz   the same, up to the biggest pack the program offers
"""
import csv
import gzip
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
from src.photo_packs import LIST_DIR, PACK_SIZES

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
CROP_SHARE = 10              # one crop per this many photos of the pack
CROPS_PER_PHOTO = 2
CROP_CHROMA = 25             # mean LAB chroma below which a crop is no help
CROP_DEMAND = 60_000         # patches the crops are chosen for: the worst served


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


def crop_candidates(path):
    """Colourful half-size squares of a photo: ``(crop cells, features)``."""
    with Image.open(path) as im:
        im = im.convert("RGB")
        k = 40 / min(im.size)
        w, h = max(40, round(im.width * k)), max(40, round(im.height * k))
        rgb = np.asarray(im.resize((w, h), Image.BOX), np.float32) / 255
    at = [(x, y) for y in range(0, h - 19, 10) for x in range(0, w - 19, 10)]
    lab = rgb2lab(np.stack([rgb[y:y + 20, x:x + 20].reshape(5, 4, 5, 4, 3).mean((1, 3))
                            for x, y in at])).astype(np.float32)
    mean = lab.mean((1, 2))
    good = np.hypot(mean[:, 1], mean[:, 2]) >= CROP_CHROMA
    lab[..., 0] /= 100
    lab[..., 1:] = (lab[..., 1:] + 128) / 255
    cells = [f"{x / w:.4f} {y / h:.4f} 0.5" for (x, y), g in zip(at, good) if g]
    return cells, lab[good].reshape(-1, 75)


def pick_crops(D, X, sizes, C, owner):
    """Nested choice of crops: ``[(row of C, pack size)]``.

    X, sizes: features and pack size of the chosen photos; C: features of the
    candidate crops; owner: for each crop, its photo's row in X.
    """
    sizes, owner = np.asarray(sizes), np.asarray(owner)
    chosen, per_photo = [], {}
    for size in sorted(set(sizes.tolist())):
        want = int((sizes <= size).sum()) // CROP_SHARE - len(chosen)
        taken = [i for i, _ in chosen]
        free = np.setdiff1d(np.flatnonzero(sizes[owner] <= size), taken)
        if want <= 0 or not len(free):
            continue
        have = torch.cat([X[torch.from_numpy(np.flatnonzero(sizes <= size)).to(X.device)],
                          C[torch.tensor(taken, dtype=torch.long, device=X.device)]])
        pool = C[torch.from_numpy(free).to(C.device)]
        gain = nearest(D, have)[0][:, 0] - nearest(D, pool)[0][:, 0]
        worst = D[gain.argsort(descending=True)[:CROP_DEMAND]]
        # Twice the patterns needed, because the limit per photo drops some.
        for row, _ in pick([kmeans(worst, min(2 * want, len(pool), len(worst)))], pool):
            photo = int(owner[free[row]])
            if want and per_photo.get(photo, 0) < CROPS_PER_PHOTO:
                per_photo[photo] = per_photo.get(photo, 0) + 1
                chosen.append((int(free[row]), size))
                want -= 1
    return chosen


def ship(source: Path, target: Path, largest: int = max(PACK_SIZES)) -> int:
    """Copy the rows of the packs the program offers. Returns their number."""
    with open(source, encoding="utf-8", newline="") as fh:
        head, *rows = csv.reader(fh)
    rows = [r for r in rows if int(r[0]) <= largest]
    target.parent.mkdir(parents=True, exist_ok=True)
    # No time stamp inside: the same list gives the same file.
    with open(target, "wb") as raw, gzip.GzipFile("", "wb", mtime=0, fileobj=raw) as gz:
        gz.write("".join(",".join(r) + "\n" for r in [head, *rows]).encode("utf-8"))
    return len(rows)


def main():
    data_dir, t0 = Path(sys.argv[1]), time.time()
    records = coco_records(data_dir)
    engine = SmartEngine(*sys.argv[2:3])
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
        photos = [engine.paths[pool[i]] for i, _ in chosen]
        with ThreadPoolExecutor(8) as threads:
            found = list(threads.map(crop_candidates, photos))
        cells = [c for cs, _ in found for c in cs]
        owner = np.repeat(np.arange(len(found)), [len(cs) for cs, _ in found])
        rows_x = torch.tensor([i for i, _ in chosen], device=device)
        crops = pick_crops(D, X[torch.from_numpy(ok).to(device)][rows_x],
                           [size for _, size in chosen],
                           torch.from_numpy(np.concatenate([f for _, f in found])).to(device),
                           owner)
        with open(data_dir / f"pack_{name}.csv", "w", newline="", encoding="utf-8") as fh:
            out = csv.writer(fh)
            out.writerow(["pack", "split", "id", "licence", "page", "crop"])
            for i, size in chosen:
                r = rows[pool[i]]
                out.writerow([size, r["split"], r["id"], LICENCES[r["licence"]], r["page"], ""])
            for c, size in crops:
                r = rows[pool[chosen[owner[c]][0]]]
                out.writerow([size, r["split"], r["id"], LICENCES[r["licence"]], r["page"],
                              cells[c]])
        ship(data_dir / f"pack_{name}.csv", LIST_DIR / f"photos_{name}.csv.gz")
        print(f"pack_{name}: {len(chosen)} photos of a pool of {len(pool)}, "
              f"{len(crops)} crops of {len(cells)} candidates "
              f"at {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
