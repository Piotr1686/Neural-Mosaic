"""
src/tools/build_photo_packs.py
------------------------------
Choose COCO photos for the ready-made tile packs (5k / 20k / 40k).

The packs are LISTS of COCO photo numbers, not photos: the program downloads
the pictures from COCO's public server. A pack is picked "to demand": k-means
over patches of real photos gives the colour patterns mosaics ask for, then
each pattern takes the nearest unused photo. The packs are nested, so moving
to a bigger one only adds photos.

Each pack also gets CROPS of its own photos (one per five photos). In a whole
photo a strong colour rarely fills the frame, so saturated places of the target
have nothing to match; a crop of the same photo does, with nothing extra to
download. Crops of one photo never overlap, and among crops of a similar colour
the one that shows something wins over a bare wall or sky. A crop row repeats
the photo's number and fills the `crop` column.

Photos can disappear from COCO's server, so every row the program offers is
followed by its SPARES: the photos (or crops) with the most similar colours
among those the list leaves out, from the same licences. Their `spare` column
says 1 or 2; it is empty in the rows of the pack itself.

Left out: photos whose licence forbids derivatives, and near-duplicates.

Needs the author's own library index (COCO photos already in library_public)
and COCO's annotation archives in DATA_DIR. Uses CUDA when available.

Usage:  python -m src.tools.build_photo_packs DATA_DIR [INDEX.pkl]
                                                  [--keep-photos | --spares-only]
        --keep-photos  keeps the photos listed in DATA_DIR, chooses crops and spares
        --spares-only  keeps the photos and crops, chooses only the spares
        (k-means on the GPU never repeats exactly: a full run changes ~6% of a list)
Output: DATA_DIR/pack_all.csv   every licence that allows derivatives
        DATA_DIR/pack_free.csv  only licences that also allow commercial use
        assets/packs/*.csv.gz   the same, up to the biggest pack the program offers
"""
import argparse
import csv
import gzip
import json
import os
import re
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path

os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"

import numpy as np
import torch
from PIL import Image
from skimage.color import rgb2lab

from src.engine_smart import SmartEngine
from src.photo_packs import LIST_DIR, PACK_SIZES, crop_box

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
CROP_SHARE = 5               # one crop per this many photos of the pack
CROPS_PER_PHOTO = 2
CROP_CHROMA = 25             # mean LAB chroma below which a crop is no help
CROP_DEMAND = 60_000         # patches the crops are chosen for: the worst served
CROP_BAND = 0.15             # feature distance (3 dE) a crop may lose for its motif
CROP_DETAIL = 8.0            # detail (see crop_spots) above which more is no better
SPARES = 2                   # replacements for each row the program offers
COLUMNS = ["pack", "split", "id", "licence", "page", "crop", "spare"]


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


@lru_cache(maxsize=None)         # the two lists share most photos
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


def crop_spots(path, cells) -> np.ndarray:
    """``(left, top, detail)`` of each crop: place in units of the photo's shorter
    side, detail = mean brightness step between neighbouring pixels at 40 px."""
    if not cells:
        return np.zeros((0, 3))
    out = []
    with Image.open(path) as im:
        im = im.convert("L")
        short = min(im.size)
        for cell in cells:
            left, top, _ = map(float, cell.split())
            part = np.asarray(im.crop(crop_box(cell, *im.size)).resize((40, 40), Image.BOX),
                              np.float32)
            detail = np.mean([np.abs(np.diff(part, axis=k)).mean() for k in (0, 1)])
            out.append((left * im.width / short, top * im.height / short, detail))
    return np.array(out)


def pick_crops(D, X, sizes, C, owner, spots):
    """Nested choice of crops: ``[(row of C, pack size)]``.

    X, sizes: features and pack size of the chosen photos; C: features of the
    candidate crops; owner: for each crop, its photo's row in X; spots: see
    crop_spots.
    """
    sizes, owner = np.asarray(sizes), np.asarray(owner)
    chosen, by_photo = [], {}

    def allowed(i):
        """Not taken, and clear of the crops already cut from its photo."""
        same = by_photo.get(owner[i], ())
        return len(same) < CROPS_PER_PHOTO and all(
            np.abs(spots[i, :2] - spots[j, :2]).max() >= 0.499 for j in same)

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
        # Twice the patterns needed, because the rules above leave some empty.
        patterns = kmeans(worst, min(2 * want, len(pool), len(worst)))
        dist, idx = nearest(patterns, pool, k=min(256, len(pool)), step=1000)
        for far, options in zip(dist.cpu().numpy(), free[idx.cpu().numpy()]):
            if not want:
                break
            good = [(d, i) for d, i in zip(far, options.tolist()) if allowed(i)]
            if good:
                near = [i for d, i in good if d <= good[0][0] + CROP_BAND]
                best = max(near, key=lambda i: min(spots[i, 2], CROP_DETAIL))
                by_photo.setdefault(owner[best], []).append(best)
                chosen.append((best, size))
                want -= 1
    return chosen


def write_list(path: Path, D, chosen: list, photos: list, records: list, X):
    """Choose crops of the chosen photos and write both, without spares.

    chosen: ``[(row of X, pack size)]``, see `pick`.
    """
    files = [photos[i] for i, _ in chosen]
    with ThreadPoolExecutor(8) as threads:
        found = list(threads.map(crop_candidates, files))
        spots = list(threads.map(crop_spots, files, [cs for cs, _ in found]))
    cells = [c for cs, _ in found for c in cs]
    owner = np.repeat(np.arange(len(found)), [len(cs) for cs, _ in found])
    crops = pick_crops(D, X[torch.tensor([i for i, _ in chosen], device=X.device)],
                       [size for _, size in chosen],
                       torch.from_numpy(np.concatenate([f for _, f in found])).to(X.device),
                       owner, np.concatenate(spots))
    lines = [(size, records[i], "") for i, size in chosen]
    lines += [(size, records[chosen[owner[c]][0]], cells[c]) for c, size in crops]
    with open(path, "w", newline="", encoding="utf-8") as fh:
        out = csv.writer(fh)
        out.writerow(COLUMNS)
        out.writerows([size, r["split"], r["id"], LICENCES[r["licence"]], r["page"], crop, ""]
                      for size, r, crop in lines)
    print(f"{path.stem}: {len(chosen)} photos, {len(crops)} crops "
          f"of {len(cells)} candidates")


def listed_photos(path: Path, records: list) -> list:
    """The photos of an existing list as ``[(row of records, pack size)]``."""
    where = {(r["split"], r["id"]): i for i, r in enumerate(records)}
    with open(path, encoding="utf-8", newline="") as fh:
        return [(where[r["split"], int(r["id"])], int(r["pack"]))
                for r in csv.DictReader(fh) if not r["crop"] and not r.get("spare")]


def pick_spares(A, B, source, count=SPARES):
    """Rows of B closest to each row of A: array (len(A), count), -1 = none left.

    source: the photo each row of B comes from. A photo is used only once, so
    one more missing photo never takes away two spares.
    """
    source = torch.as_tensor(source, device=B.device)
    used = torch.zeros(len(B), dtype=torch.bool, device=B.device)
    out = np.full((len(A), count), -1)
    for rank in range(count):            # everyone's first spare before any second
        todo = np.arange(len(A))
        while len(todo) and not bool(used.all()):
            dist, idx = nearest(A[torch.from_numpy(todo).to(A.device)], B,
                                k=min(64, len(B)), step=1000, exclude=used)
            photos = source[idx].cpu().numpy()
            dist, idx = dist.cpu().numpy(), idx.cpu().numpy()
            taken, missed = set(), []
            for row, options, owners, far in zip(todo, idx, photos, dist):
                got = next((j for j, o in enumerate(owners.tolist())
                            if o not in taken and np.isfinite(far[j])), None)
                if got is None:
                    missed.append(row)
                else:
                    taken.add(int(owners[got]))
                    out[row, rank] = options[got]
            used |= torch.isin(source, torch.tensor(sorted(taken), device=B.device))
            todo = np.array(missed, dtype=int)
    return out


def add_spares(path: Path, photos: list, records: list, X, largest=max(PACK_SIZES)):
    """Rewrite a list with spares after every row of the packs up to `largest`.

    photos, records, X: files, COCO records and features of the whole pool.
    """
    with open(path, encoding="utf-8", newline="") as fh:
        rows = [r for r in csv.DictReader(fh) if not r.get("spare")]
    where = {(r["split"], r["id"]): i for i, r in enumerate(records)}
    offered = [r for r in rows if int(r["pack"]) <= largest]
    at = [where[r["split"], int(r["id"])] for r in offered]
    outside = np.setdiff1d(np.arange(len(photos)), at)
    whole = [n for n, r in enumerate(offered) if not r["crop"]]
    cut = [n for n, r in enumerate(offered) if r["crop"]]
    spares = {}

    def choose(numbers, A, B, source, cells):
        found = pick_spares(A, B, source)
        for rank in range(SPARES):
            ok = found[:, rank] >= 0
            d = (A[torch.from_numpy(ok).to(A.device)]
                 - B[torch.from_numpy(found[ok, rank]).to(B.device)]).norm(dim=1).cpu()
            q = np.percentile(d, (50, 95, 100)) if len(d) else (0, 0, 0)
            print(f"  {'crops' if cells else 'photos'}, spare {rank + 1}: {ok.sum()} of "
                  f"{len(ok)}, distance median {q[0]:.3f}, 95% {q[1]:.3f}, max {q[2]:.3f}")
        for n, options in zip(numbers, found):
            spares[n] = [(records[source[i]], cells[i] if cells else "")
                         for i in options if i >= 0]

    choose(whole, X[torch.tensor([at[n] for n in whole], device=X.device)],
           X[torch.from_numpy(outside).to(X.device)], outside, None)
    if cut:
        with ThreadPoolExecutor(8) as threads:
            own = list(threads.map(crop_candidates, [photos[at[n]] for n in cut]))
            other = list(threads.map(crop_candidates, [photos[i] for i in outside]))
        A = np.stack([f[cells.index(offered[n]["crop"])]
                      for n, (cells, f) in zip(cut, own)])
        choose(cut, torch.from_numpy(A).to(X.device),
               torch.from_numpy(np.concatenate([f for _, f in other])).to(X.device),
               np.repeat(outside, [len(cells) for cells, _ in other]),
               [c for cells, _ in other for c in cells])

    number = {id(r): n for n, r in enumerate(offered)}
    with open(path, "w", newline="", encoding="utf-8") as fh:
        out = csv.writer(fh)
        out.writerow(COLUMNS)
        for r in rows:
            out.writerow([r[c] for c in COLUMNS[:-1]] + [""])
            for rank, (s, crop) in enumerate(spares.get(number.get(id(r)), ()), 1):
                out.writerow([r["pack"], s["split"], s["id"], LICENCES[s["licence"]],
                              s["page"], crop, rank])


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
    parser = argparse.ArgumentParser(description="Choose photos for the tile packs")
    parser.add_argument("data_dir", type=Path)
    parser.add_argument("index", nargs="?")
    keep_what = parser.add_mutually_exclusive_group()
    keep_what.add_argument("--keep-photos", action="store_true",
                           help="keep the photos listed in DATA_DIR, choose crops and spares")
    keep_what.add_argument("--spares-only", action="store_true",
                           help="keep the lists in DATA_DIR, choose only the spares")
    args = parser.parse_args()
    data_dir, t0 = args.data_dir, time.time()
    records = coco_records(data_dir)
    engine = SmartEngine(*[args.index] if args.index else [])
    device = "cuda" if torch.cuda.is_available() else "cpu"
    rows = [records.get(record_key(p)) for p in engine.paths]
    allowed = np.array([i for i, r in enumerate(rows) if r and r["licence"] in LICENCES])
    known = sum(r is not None for r in rows)
    print(f"COCO photos in the library: {known}, licence allows use: {len(allowed)}")
    X = torch.from_numpy(np.asarray(engine.features, np.float32)[allowed, :75]).to(device)
    keep = drop_duplicates([engine.paths[i] for i in allowed], X)
    allowed, X = allowed[keep], X[torch.from_numpy(keep).to(device)]
    if not args.spares_only:
        rng = np.random.default_rng(5)
        sample = rng.choice(len(rows), DEMAND_PHOTOS, replace=False)
        D = torch.from_numpy(demand([engine.paths[i] for i in sample], rng)).to(device)
        centres = [] if args.keep_photos else [kmeans(D, n) for n in SIZES]
        print(f"patterns ready at {time.time() - t0:.0f}s")

    licence = np.array([rows[i]["licence"] for i in allowed])
    for name, ok in (("all", np.ones(len(allowed), bool)), ("free", np.isin(licence, FREE))):
        path, pool = data_dir / f"pack_{name}.csv", allowed[ok]
        photos, about = [engine.paths[i] for i in pool], [rows[i] for i in pool]
        pool_x = X[torch.from_numpy(ok).to(device)]
        if not args.spares_only:
            chosen = (listed_photos(path, about) if args.keep_photos
                      else pick(centres, pool_x))
            write_list(path, D, chosen, photos, about, pool_x)
        print(f"pack_{name}: pool of {len(pool)} at {time.time() - t0:.0f}s")
        add_spares(path, photos, about, pool_x)
        ship(path, LIST_DIR / f"photos_{name}.csv.gz")
        print(f"pack_{name}: done at {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
