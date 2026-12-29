"""
src/shape_groups.py
-------------------
Tile groups and super-groups: up to four layouts for every tile shape.

A layout labels the engine's own cells with two ids: ``g2`` (tile group) and
``g3`` (super-group). Super-groups are always unions of whole groups. The user
picks a layout per shape; ``DEFAULT_LAYOUT`` holds the approved defaults
(user verdict 2026-12-29). Layout 0 is the grouping built into the engine and
exists only for the shapes in ``CLASSIC``.

How groups are formed depends on the structure of the shape:

  lattice   periodic shapes: cells gather around the points of a sub-lattice
  tree      substitution shapes: the supertiles of the construction itself
  polar     radial shapes: ring blocks or spiral arms
  hubs      quasi-periodic shapes: cells gather around the star vertices
  organic   irregular shapes: evenly spread clusters

``group_edges`` turns the labels into grout segments. It does not rely on
neighbours sharing identical edges, because in many shapes they do not.

Nothing here imports the engine, so the engine can import this module.
"""
import math

import cv2
import numpy as np
from scipy.spatial import cKDTree

SUNFLOWERS = ("sunflower_grande", "sunflower_grande_inverse", "sunflower_rings",
              "sunflower_soft", "phyllotaxis")
RADIAL = SUNFLOWERS + ("voderberg", "rosette_fractal", "nautilus")
QUASI = ("ammann_beenker", "girih", "penrose", "penrose_p2")
CLASSIC = ("square", "triangle", "hexagon", "kites", "poincare", "penrose")
_WARPED = ("moire", "puzzle_ribbon", "puzzle_classic")   # cells known by index

DEFAULT_LAYOUT = {
    "ammann_beenker": 3, "braid": 2, "brick_wall": 2, "cairo": 2, "dragon": 3,
    "escher_hex": 2, "floret": 1, "gereh": 1, "girih": 1, "gosper": 1,
    "hexagon": 1, "hexagon_romb": 1, "kites": 3, "koch_island": 2,
    "koch_snowflake": 1, "moire": 2, "nautilus": 1, "pebbles": 3, "penrose": 0,
    "penrose_p2": 2, "phyllotaxis": 2, "pinwheel": 2, "poincare": 0,
    "puzzle_classic": 2, "puzzle_hex": 1, "puzzle_ribbon": 2, "pythagorean": 2,
    "rectangle_3x1": 2, "rhombitrihex": 1, "romb": 3, "rosette": 3,
    "rosette_fractal": 2, "scales": 2, "sierpinski": 2, "spectre": 3,
    "square": 0, "stagger_tri": 2, "sunflower_grande": 2,
    "sunflower_grande_inverse": 3, "sunflower_rings": 1, "sunflower_soft": 3,
    "triangle": 3, "truchet": 1, "truchet_hex": 1, "trunc_hex": 3,
    "trunc_square": 2, "voderberg": 2, "voronoi": 3, "weave": 1,
}

# One-sided tie-break in tile edges: a cell exactly between two centres always
# falls to the same side, so the pattern stays periodic.
_EPS = np.array([1.13e-3, 0.71e-3])


# --- geometry ---------------------------------------------------------------
def centroid_area(poly):
    p = np.asarray(poly, float)
    o = p[0].copy()
    x, y = (p - o).T
    x1, y1 = np.roll(x, -1), np.roll(y, -1)
    c = x * y1 - x1 * y
    a = c.sum() / 2
    if abs(a) < 1e-9:
        return p.mean(0), 0.0
    return o + np.array([((x + x1) * c).sum(), ((y + y1) * c).sum()]) / (6 * a), abs(a)


def measure(polys):
    ca = [centroid_area(p) for p in polys]
    return np.array([c for c, _ in ca]), np.array([a for _, a in ca])


def find_periods(polys, w, h, s):
    """Two shortest translations that map the tiling onto itself, or None."""
    C, A = measure(polys)
    tree = cKDTree(C)
    mid = np.array([w / 2, h / 2])
    i0 = np.argmin(np.linalg.norm(C - mid, axis=1))
    inner = np.flatnonzero((abs(C - mid) < [w * .22, h * .22]).all(1))
    d = C - C[i0]
    r = np.linalg.norm(d, axis=1)
    good = []
    for j in np.argsort(r)[1:]:
        if r[j] > h * .27:
            break
        dist, k = tree.query(C[inner] + d[j])
        ok = (dist < .03 * s) & (abs(A[k] - A[inner]) < .04 * A[inner] + .006 * s * s)
        if ok.mean() <= .985:
            continue
        if not good:
            good.append(d[j])
        elif abs(_cross(good[0], d[j])) > .1 * r[j] * np.linalg.norm(good[0]):
            return np.array([good[0], d[j]])
    return None


def _cross(a, b):
    return a[..., 0] * b[..., 1] - a[..., 1] * b[..., 0]


def reduce_basis(B):
    a, b = np.array(B[0], float), np.array(B[1], float)
    while True:
        if a @ a > b @ b:
            a, b = b, a
        k = round((a @ b) / (a @ a))
        c = b - k * a
        if k == 0 or c @ c > (b @ b) * (1 - 1e-6):   # ties would cycle forever
            break
        b = c
    return np.array([a, b if a @ b >= 0 else -b])


def sublattice(B, k):
    """The roundest sub-lattice of index k."""
    best = None
    for a in range(1, k + 1):
        if k % a:
            continue
        for s in range(a):
            R = reduce_basis(np.array([[a, 0], [s, k // a]]) @ B)
            score = np.linalg.norm(R[1])
            if best is None or score < best[0] - 1e-6:
                best = (score, R)
    return best[1]


def points(B, anchor, w, h, pad):
    box = np.array([[-pad, -pad], [w + pad, -pad], [-pad, h + pad], [w + pad, h + pad]])
    mn = (box - anchor) @ np.linalg.inv(B)
    lo, hi = np.floor(mn.min(0)).astype(int), np.ceil(mn.max(0)).astype(int)
    m, n = np.meshgrid(np.arange(lo[0], hi[0] + 1), np.arange(lo[1], hi[1] + 1))
    return np.c_[m.ravel(), n.ravel()] @ B + anchor


def nearest(X, P, s):
    return cKDTree(P).query(X + _EPS * s)[1]


def vertex_valence(polys):
    """Vertices with the number of cells meeting there (sharp corners only)."""
    seen = {}
    for i, p in enumerate(polys):
        q = np.asarray(p, float)
        a, b = q - np.roll(q, 1, 0), np.roll(q, -1, 0) - q
        turn = abs(np.arctan2(_cross(a, b), (a * b).sum(1)))
        for v in q[turn > .15]:
            seen.setdefault((round(v[0] / 2), round(v[1] / 2)), [v, set()])[1].add(i)
    return np.array([v for v, _ in seen.values()]), np.array([len(s) for _, s in seen.values()])


def adjacency(polys):
    """Pairs of cells that share an identical edge segment."""
    at, out = {}, set()
    for i, p in enumerate(polys):
        for a, b in zip(p, list(p[1:]) + [p[0]]):
            k = tuple(sorted(((round(a[0] * 4), round(a[1] * 4)), (round(b[0] * 4), round(b[1] * 4)))))
            at.setdefault(k, []).append(i)
    for v in at.values():
        if len(v) == 2 and v[0] != v[1]:
            out.add((min(v), max(v)))
    return out


# --- groupings --------------------------------------------------------------
def anchor_point(kind, polys, C, A, w, h, s):
    """The most prominent cell centre or vertex near the middle of the frame."""
    mid = np.array([w / 2, h / 2])
    if kind == "cell":
        big = np.flatnonzero((A > .97 * A.max()))
        return C[big[np.argmin(np.linalg.norm(C[big] - mid, axis=1))]]
    reach = 9 * s                            # enough to hold one full period
    close = np.flatnonzero((abs(C - mid) < reach + 3 * s).all(1))
    V, n = vertex_valence([polys[i] for i in close])
    inner = (abs(V - mid) < np.minimum(reach, [w * .4, h * .4])).all(1)
    if not inner.any():
        inner[:] = True
    V, n = V[inner], n[inner]
    top = V[n == n.max()]
    return top[np.argmin(np.linalg.norm(top - mid, axis=1))]


def lattice_groups(C, B, anchor, k, m, w, h, s):
    L2 = sublattice(B, k)
    L3 = sublattice(L2, m)
    pad = 4 * np.linalg.norm(L3[1])
    P2, P3 = points(L2, anchor, w, h, pad), points(L3, anchor, w, h, 2 * pad)
    g2 = nearest(C, P2, s)
    return g2, nearest(P2, P3, s)[g2]


def herringbone(C, B, anchor, L, w, h, s):
    B = reduce_basis(B)
    P = points(B, anchor, w, h, 6 * np.linalg.norm(B[1]))
    mn = np.rint((P - anchor) @ np.linalg.inv(B)).astype(int)[nearest(C, P, s)]
    x, y = mn.T
    d = (x - y) % (2 * L)
    flat = d < L
    x0 = np.where(flat, x - d, x)
    y0 = np.where(flat, y, y + d - L)
    q = np.floor_divide(x0 - y0, 2 * L)
    return ids(flat, x0, y0), ids(q, np.floor_divide(y0, 4))


def ids(*cols):
    return np.unique(np.c_[cols], axis=0, return_inverse=True)[1].ravel()


def kmeans(X, n):
    n = max(1, min(n, len(X)))
    P = X[np.random.default_rng(7).permutation(len(X))[:n]].copy()
    last = None
    for _ in range(80):
        g = cKDTree(P).query(X)[1]
        if last is not None and (g != last).mean() < 1e-3:
            break
        last = g
        cnt = np.bincount(g, minlength=n)
        s = np.stack([np.bincount(g, X[:, i], n) for i in (0, 1)], 1)
        P = np.where(cnt[:, None] > 0, s / np.maximum(cnt, 1)[:, None], P)
    return P, cKDTree(P).query(X)[1]


def organic(C, n2, n3):
    P, g2 = kmeans(C, len(C) // n2)
    return g2, kmeans(P, len(P) // n3)[1][g2]


def polar_coords(shape, C, A, w, h):
    """(u, theta): u counts tiles outward from the pole, whatever their size."""
    if shape == "nautilus":
        pole = np.array([-.275 * w, -.15 * h])
    else:
        pole = np.array([w / 2, h / 2])
    d = C - pole
    if shape in SUNFLOWERS:                    # an affine disc stretched to the frame
        d = d * [math.sqrt(h / w), math.sqrt(w / h)]
    r, th = np.hypot(*d.T), np.arctan2(d[:, 1], d[:, 0]) % (2 * math.pi)
    o = np.argsort(r)
    size = np.sqrt(A)[o]
    k = max(3, len(r) // 40)
    size = np.convolve(np.pad(size, k, mode="edge"), np.ones(2 * k + 1) / (2 * k + 1), "valid")
    rr = np.r_[0, r[o]]
    if shape == "nautilus":
        rr[0] = rr[1]
    u = np.empty(len(r))
    u[o] = np.cumsum(np.diff(rr) / size)
    dens = np.empty(len(r))
    dens[o] = r[o] / size                       # radius in local tiles
    return u, th, dens


def ring_blocks(shape, C, A, w, h, s, width, step=3):
    u, th, dens = polar_coords(shape, C, A, w, h)
    if shape == "voderberg":                    # follow the construction's rings
        r = np.hypot(*(C - [w / 2, h / 2]).T) / (s * math.sqrt(2))
        ring = np.floor(r).astype(int)
    else:
        ring = np.floor(u / width).astype(int)
    big = (ring + step - 1) // step             # innermost ring = its own core
    g2 = np.zeros(len(C), int)
    g3 = np.zeros(len(C), int)
    for b in np.unique(big):
        sel = big == b
        n3 = 1 if b == 0 else max(3, round(2 * math.pi * dens[sel].mean() / (step * width)))
        for q in np.unique(ring[sel]):
            now = sel & (ring == q)
            n2 = 1 if b == 0 else n3 * max(1, round(2 * math.pi * dens[now].mean() / (width * n3)))
            t = (th[now] / (2 * math.pi) + .5 * (b % 2) / n3) % 1
            sec = np.floor(t * n2).astype(int)
            g2[now] = q * 100000 + sec
            g3[now] = b * 100000 + sec // max(1, n2 // n3)
    return g2, g3


def spiral_arms(shape, C, A, w, h, arms, twist, width):
    u, th, dens = polar_coords(shape, C, A, w, h)
    t = (th / (2 * math.pi) * arms + twist * np.log1p(u) * arms / (2 * math.pi)) % arms
    core = u < (0 if shape == "nautilus" else 2.2)
    arm = np.floor(t).astype(int)
    ring = np.floor(u / width).astype(int)
    g2 = np.zeros(len(C), int)
    for q in np.unique(ring):
        s = ring == q
        n = max(1, round(2 * math.pi * dens[s].mean() / arms / width))
        g2[s] = q * 100000 + arm[s] * 100 + np.floor((t[s] % 1) * n).astype(int)
    return np.where(core, -1, g2), np.where(core, -1, arm)


def hub_groups(polys, C, order, r2, r3, s):
    """Cells gather around star vertices; super-groups around the most
    symmetric of those stars. A local rule, so equal surroundings group alike."""
    V, n = vertex_valence(polys)
    tree = cKDTree(V)
    cand = np.flatnonzero(n >= max(4, order // 2 if order > 6 else 4))
    rot = 2 * math.pi / order
    R = np.array([[math.cos(rot), -math.sin(rot)], [math.sin(rot), math.cos(rot)]])

    def asym(i, radius):
        near = V[tree.query_ball_point(V[i], radius)] - V[i]
        return tree.query(near @ R.T + V[i])[0].mean() / s

    def thin(idx, score, radius):
        P = V[idx]
        tr = cKDTree(P)
        alive, keep = np.ones(len(idx), bool), []
        for j in np.lexsort((P[:, 0], P[:, 1], np.round(score, 4))):
            if alive[j]:
                keep.append(idx[j])
                alive[tr.query_ball_point(P[j], radius)] = False
        return np.array(keep)

    h2 = thin(cand, np.array([asym(i, 2.2 * s) - .15 * n[i] for i in cand]), r2 * s)
    h3 = thin(h2, np.array([asym(i, 5 * s) - .05 * n[i] for i in h2]), r3 * s)
    g2 = nearest(C, V[h2], s)
    return g2, nearest(V[h2], V[h3], s)[g2]


def waves(C, s, h2, amp, period):
    x, y = C.T / s
    band = (y + amp * np.sin(2 * math.pi * x / period)) / h2
    row = np.floor(band).astype(int)
    sub = np.floor((band % 1) * 2).astype(int)
    seg = np.floor(x / h2 * 1.6 + .5 * (sub + row)).astype(int)
    return ids(row, sub, seg), ids(row)


def merge_small(g, pairs, limit):
    """Join groups below *limit* cells to their largest neighbour."""
    n = g.max() + 1
    size = np.bincount(g, minlength=n)
    near = {}
    for a, b in pairs:
        if g[a] != g[b]:
            near.setdefault(g[a], set()).add(g[b])
            near.setdefault(g[b], set()).add(g[a])
    up = np.arange(n)
    for i in np.argsort(size):
        if size[i] < limit and near.get(i):
            j = max(near[i], key=lambda x: (size[x], x))
            if (size[j], j) > (size[i], i):
                up[i] = j
    for _ in range(12):
        up = up[up]
    return up[g]


def components(n, pairs):
    up = list(range(n))

    def root(i):
        while up[i] != i:
            up[i] = up[up[i]]
            i = up[i]
        return i
    for a, b in pairs:
        up[root(a)] = root(b)
    return np.unique([root(i) for i in range(n)], return_inverse=True)[1]


def graph_flowers(n, pairs, gap=3):
    """Greedy centres *gap* steps apart; every node joins its nearest centre."""
    near = [[] for _ in range(n)]
    for a, b in pairs:
        near[a].append(b)
        near[b].append(a)
    own, dist = np.full(n, -1), np.full(n, 99)
    for c in range(n):
        if dist[c] < gap:
            continue
        own[c], dist[c] = c, 0
        q = [c]
        for i in q:
            for j in near[i]:
                if dist[i] + 1 < dist[j]:
                    own[j], dist[j] = c, dist[i] + 1
                    q.append(j)
    return own


def curves(P, s):
    """Truchet: cells joined across straight sides, split along the arcs."""
    straight, arcs = [], []
    at = {}
    for i, p in enumerate(P):
        for a, b in zip(p, list(p[1:]) + [p[0]]):
            k = tuple(sorted(((round(a[0] * 4), round(a[1] * 4)), (round(b[0] * 4), round(b[1] * 4)))))
            at.setdefault(k, []).append((i, math.dist(a, b)))
    for v in at.values():
        if len(v) == 2:
            (straight if v[0][1] > .4 * s else arcs).append((v[0][0], v[1][0]))
    g2 = components(len(P), straight)
    return g2, merge_small(g2, arcs, 40)


def dragon_blocks(C, s, d2, d3):
    """Bigger twindragons: divide the lattice address by the base 1 + i."""
    x, y = np.rint((C - C[0]) / s).astype(int).T
    labels = {}
    for i in range(1, d3 + 1):
        x = x - ((x + y) & 1)
        x, y = (x + y) // 2, (y - x) // 2
        labels[i] = ids(x, y)
    return labels[d2], labels[d3]


def star_groups(shape, P, C, A, B, hexa, w, h, s):
    """Rosettes of a big period, plus the connecting pieces between them."""
    V, n = vertex_valence(P)
    V = V[n >= max(6, .5 * n.max())]
    if shape == "gereh":
        V = np.vstack([V, C[A > .97 * A.max()]])
    L = sublattice(B, 3 if hexa else 4)
    top = points(L, anchor_point("vertex", P, C, A, w, h, s), w, h,
                 3 * np.linalg.norm(L[1]))
    g2 = nearest(C, V, s)
    return g2, nearest(V, top, s)[g2]


def tree_labels(paths, up2, up3):
    """Groups = common ancestors ``up2`` / ``up3`` levels above the tile."""
    def lab(up):
        seen = {}
        return np.array([seen.setdefault(p[:max(0, len(p) - up)], len(seen))
                         for p in paths])
    return lab(up2), lab(up3)


def _sierpinski_paths(depth=3):
    """Address of each of the 40 cells of a triangle, in the engine's order."""
    out = []

    def walk(path, d):
        if d:
            for i in range(3):
                walk(path + (i,), d - 1)
        out.append(path)
    walk((), depth)
    return out


def sierpinski_groups(n_cells, d2, d3):
    table = _sierpinski_paths()
    seen = {}

    def lab(d):
        return np.array([seen.setdefault((d, i // 40) + table[i % 40][:d], len(seen))
                         for i in range(n_cells)])
    return lab(d2), lab(d3)


def poincare_groups(P, native, mode):
    """Clusters of hyperbolic heptagons; ``native`` = the engine's (g2, g3)."""
    hept = np.unique([g3 for _, g3 in native], return_inverse=True)[1].ravel()
    kite = ids(hept, np.array([g2[1] for g2, _ in native]))
    pairs = adjacency(P)

    def linked(lab, inside=None):
        return sorted({(min(lab[a], lab[b]), max(lab[a], lab[b])) for a, b in pairs
                       if lab[a] != lab[b] and (inside is None or inside[a] != inside[b])})
    flower = graph_flowers(hept.max() + 1, linked(hept))
    if mode == 1:
        return hept, flower[hept]
    if mode == 3:
        return kite, flower[hept]
    tri = components(kite.max() + 1, linked(kite, hept))[kite]
    return tri, graph_flowers(tri.max() + 1, linked(tri))[tri]


# --- layouts per shape ------------------------------------------------------
_PERIODIC_TITLES = {
    "big": ("Rosettes and links", "Large rosettes", "Blocks around centres"),
    "p5": ("Small rosettes", "Triples of rosettes", "Around the largest tile"),
    "hex1": ("Triples", "Flowers of 7", "Rosettes of 19"),
    "hex": ("Small rosettes", "Large rosettes", "Diamonds"),
    "sq1": ("Fives", "Fours", "Herringbone"),
    "sq": ("Blocks around centres", "Blocks around corners", "Herringbone"),
}
_KIND = {
    "big": ("gereh", "rosette"),
    "p5": ("floret", "kites", "rhombitrihex"),
    "hex1": ("hexagon", "escher_hex", "gosper", "puzzle_hex"),
    "hex": ("triangle", "hexagon_romb", "koch_snowflake", "trunc_hex"),
    "sq1": ("square", "brick_wall", "rectangle_3x1", "romb", "scales",
            "koch_island", "moire", "puzzle_classic", "puzzle_ribbon"),
    "sq": ("braid", "cairo", "pythagorean", "stagger_tri", "trunc_square", "weave"),
}
_KIND_OF = {shape: kind for kind, shapes in _KIND.items() for shape in shapes}
_TITLES = {
    "spectre": ("Supertiles, small", "Supertiles, large", "Clusters"),
    "pinwheel": ("Triangles of 5 and 25", "Triangles of 25 and 125", "Clusters"),
    "sierpinski": ("Small triangles", "Large triangles", "Clusters"),
    "poincare": ("Heptagons", "Triangles", "Kites in flowers"),
    "truchet": ("Between the curves", "Blocks", "Around corners"),
    "truchet_hex": ("Fours", "Flowers of 7", "Triples"),
    "dragon": ("Dragons of 4 and 32", "Dragons of 8 and 64", "Fives"),
    "voronoi": ("Clusters", "Large clusters", "Waves"),
    "pebbles": ("Clusters", "Large clusters", "Waves"),
}


def layout_titles(shape: str) -> dict:
    """``{layout number: title}`` for *shape*, in display order."""
    if shape not in DEFAULT_LAYOUT:
        raise KeyError(f"unknown shape {shape!r}")
    if shape in RADIAL:
        names = ("Ring blocks", "Spiral arms", "Clusters")
    elif shape in QUASI:
        names = ("Small stars", "Large stars", "Clusters")
    elif shape in _TITLES:
        names = _TITLES[shape]
    else:
        names = _PERIODIC_TITLES[_KIND_OF[shape]]
    titles = {0: "Classic"} if shape in CLASSIC else {}
    titles.update(enumerate(names, 1))
    return titles


def resolve_layout(shape: str, layout=None) -> int:
    """The layout number to use; ``None`` means the shape's default."""
    if layout is None:
        return DEFAULT_LAYOUT[shape]
    if layout not in layout_titles(shape):
        raise ValueError(f"shape {shape!r} has no group layout {layout!r}; "
                         f"choices: {list(layout_titles(shape))}")
    return layout


def group_labels(shape, layout, polys, w, h, s, *, patch, native=None, paths=None):
    """``(g2, g3)`` label arrays for layouts 1..3 of *shape*.

    ``patch(w, h)`` returns the shape's polygons for another frame at the same
    tile size (used to measure the periods); ``native`` are the engine's own
    group ids and ``paths`` the substitution addresses, where a shape has them.
    """
    if layout not in (1, 2, 3):
        raise ValueError(f"layout {layout!r} is not computed here")
    P = polys
    if shape == "sierpinski" and layout < 3:
        return sierpinski_groups(len(P), *{1: (2, 1), 2: (1, 0)}[layout])
    if shape in ("spectre", "pinwheel") and layout < 3:
        return tree_labels(paths, layout, layout + 1)
    if shape == "poincare":
        return poincare_groups(P, native, layout)
    if shape == "truchet" and layout == 1:
        return curves(P, s)
    C, A = measure(P)
    if shape in ("spectre", "pinwheel", "sierpinski"):
        return organic(C, {"spectre": 5, "sierpinski": 9}.get(shape, 7), 7)
    if shape in RADIAL:
        if layout == 1:
            return ring_blocks(shape, C, A, w, h, s, 2.7)
        if layout == 2:
            arms, twist = (24, 2.0) if shape == "nautilus" else (8, 1.6)
            return spiral_arms(shape, C, A, w, h, arms, twist, 3.0)
        return organic(C, 7, 7)
    if shape in QUASI:
        if layout == 3:
            return organic(C, 7, 7)
        order = {"ammann_beenker": 8, "girih": 10}.get(shape, 5)
        radii = (1.9, 5.2) if layout == 1 else (3.1, 8.4)
        if shape == "girih":
            radii = (2.85, 7.8) if layout == 1 else (3.9, 9.75)
        return hub_groups(P, C, order, *radii, s)
    if shape in ("voronoi", "pebbles"):
        return (organic(C, 6, 6) if layout == 1 else organic(C, 14, 5) if layout == 2
                else waves(C, s, 5, 1.6, 14))
    if shape == "truchet":
        side = s / math.sqrt(1 - math.pi / 8)
        k, m, off = {2: (4, 9, 3.5), 3: (5, 5, 3.0)}[layout]
        return lattice_groups(C, np.eye(2) * side, np.full(2, side * off),
                              k, m, w, h, s)
    if shape == "truchet_hex":
        a = s / math.sqrt(1.5 * math.sqrt(3) - math.pi / 4)
        B = np.array([[math.sqrt(3), 0], [math.sqrt(3) / 2, 1.5]]) * a
        k, m, at = {1: (4, 7, (0, 0)), 2: (7, 7, (0, 0)), 3: (3, 7, (0, a))}[layout]
        return lattice_groups(C, B, np.array(at, float), k, m, w, h, s)
    if shape == "dragon":
        if layout < 3:
            return dragon_blocks(C, s, *{1: (2, 5), 2: (3, 6)}[layout])
        at = anchor_point("cell", P, C, A, w, h, s)
        return lattice_groups(C, np.eye(2) * float(s), at, 5, 5, w, h, s)
    return _periodic(shape, layout, P, C, A, w, h, s, patch)


_PERIODS: dict = {}


def _periods(shape, s, patch):
    """Lattice basis of a periodic shape at this tile size (measured once)."""
    key = (shape, s)
    if key not in _PERIODS:
        if shape in _WARPED:
            B = np.eye(2) * float(s)
        elif shape == "puzzle_hex":
            rr = s * math.sqrt(2.0 / (3.0 * math.sqrt(3.0)))
            B = np.array([[1.5 * rr, math.sqrt(3) / 2 * rr], [0, math.sqrt(3) * rr]])
        else:
            w, h = 45 * s, 38 * s
            B = find_periods(patch(w, h), w, h, s)
            if B is None:
                raise RuntimeError(f"no lattice found for shape {shape!r}")
        _PERIODS[key] = reduce_basis(B)
    return _PERIODS[key]


def _grid_coords(shape, n_cells, w, h, s):
    """Unwarped centres of the grid-born shapes, from the cell's index."""
    first, extra = (-1, 2) if shape == "puzzle_classic" else (-2, 4)
    rows = int(h / float(s)) + 1 + extra
    i = np.arange(n_cells)
    return (np.c_[i // rows, i % rows] + first + .5) * float(s)


def _periodic(shape, layout, P, C, A, w, h, s, patch):
    B = _periods(shape, s, patch)
    kind = _KIND_OF[shape]
    X, near = C, None
    if shape in _WARPED:
        X = _grid_coords(shape, len(P), w, h, s)
    if shape in _WARPED or shape == "puzzle_hex":
        near = X[np.argmin(np.linalg.norm(X - [w / 2, h / 2], axis=1))]

    def lat(at, k, m):
        if near is None:
            a = anchor_point(at, P, C, A, w, h, s)
        elif at == "cell":
            a = near
        else:
            a = near + (B[0] + B[1]) / (3 if kind == "hex1" else 2)
        return lattice_groups(X, B, a, k, m, w, h, s)

    def herr(n):
        a = near if near is not None else anchor_point("cell", P, C, A, w, h, s)
        return herringbone(X, B, a, n, w, h, s)

    if kind == "big":
        hexa = shape == "rosette"
        if layout == 1:
            return star_groups(shape, P, C, A, B, hexa, w, h, s)
        return (lat("vertex", 1, 3 if hexa else 4) if layout == 2
                else lat("cell", 1, 7 if hexa else 5))
    if kind == "p5":
        few = 4 if shape == "kites" else 7        # kites: 7 is the classic layout
        return lat(*{1: ("vertex", 1, few), 2: ("vertex", 3, 3),
                     3: ("cell", 1, 4)}[layout])
    if kind == "hex1":
        many = 3 if shape == "hexagon" else 7     # hexagon: 7 x 7 is classic
        return lat(*{1: ("vertex", 3, 7), 2: ("cell", 7, many),
                     3: ("cell", 19, 7)}[layout])
    if kind == "hex":
        first = 3 if shape == "triangle" else 1
        return lat(*{1: ("cell", first, 7), 2: ("cell", 7, 3),
                     3: ("vertex", 4, 4)}[layout])
    if layout == 3:
        return herr(3 if kind == "sq1" else 2)
    if kind == "sq1":
        return lat("cell", 5, 5) if layout == 1 else lat("vertex", 4, 9)
    k1, k2 = (2, 1) if shape in ("braid", "cairo") else (3, 2)
    return lat("cell", k1, 5) if layout == 1 else lat("vertex", k2, 9)


# --- outlines ---------------------------------------------------------------
_RASTER_TILE = 100.0          # px per tile edge in the lookup raster
_BLOCK = 2048                 # lookup raster block, px
_PROBES = (.025, .05, .1)    # distance from the seam, in tile edges
_TOL = 0.6                    # px; a corner this close to a side lies on it


class _CellLookup:
    """Which cell covers a point. Rasterised block by block, so a 16K frame
    never needs one huge label map."""

    def __init__(self, polys, s):
        self.k = max(1.0, _RASTER_TILE / s)
        self.polys = polys
        lo = np.array([np.min(p, axis=0) for p in polys]) * self.k
        hi = np.array([np.max(p, axis=0) for p in polys]) * self.k
        self.blocks = {}
        lo, hi = (lo // _BLOCK).astype(int), (hi // _BLOCK).astype(int)
        for i, ((x0, y0), (x1, y1)) in enumerate(zip(lo, hi)):
            for bx in range(x0, x1 + 1):
                for by in range(y0, y1 + 1):
                    self.blocks.setdefault((bx, by), []).append(i)

    def __call__(self, X):
        """Cell index per point, -1 where no cell is."""
        out = np.full(len(X), -1)
        px = np.floor(np.asarray(X) * self.k).astype(int)
        block = np.floor_divide(px, _BLOCK)
        order = np.lexsort(block.T)
        cuts = np.flatnonzero((np.diff(block[order], axis=0) != 0).any(1)) + 1
        for part in np.split(order, cuts):
            if not len(part):
                continue
            key = tuple(block[part[0]])
            lab = np.full((_BLOCK, _BLOCK), -1, np.int32)
            for i in self.blocks.get(key, ()):
                pts = (np.asarray(self.polys[i]) * self.k - np.array(key) * _BLOCK)
                cv2.fillPoly(lab, [np.rint(pts * 16).astype(np.int32)], i, shift=4)
            at = px[part] - np.array(key) * _BLOCK
            out[part] = lab[at[:, 1], at[:, 0]]
        return out


def _cut_at_corners(a, b, tree, corners):
    """Split segment a-b where other tiles' corners touch it."""
    L = math.dist(a, b)
    mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    u = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
    cuts = []
    for j in tree.query_ball_point(mid, L / 2):
        dx, dy = corners[j][0] - a[0], corners[j][1] - a[1]
        t = dx * u[0] + dy * u[1]
        if 2 * _TOL < t < L - 2 * _TOL and abs(dy * u[0] - dx * u[1]) <= _TOL:
            cuts.append((t, tuple(corners[j])))
    chain = [a]
    for _, q in sorted(cuts):
        if math.dist(chain[-1], q) > 2 * _TOL:
            chain.append(q)
    return list(zip(chain, chain[1:] + [b]))


def group_edges(polys, g2, g3, w, h, s):
    """Outline segments of the groups: ``{1: [], 2: [...], 3: [...]}``.

    Same format as ``grout.classify_edges``, without level 1 (single tiles).
    Sides that two tiles share exactly are matched directly. The rest (T-joints,
    arcs sampled differently on both sides) are cut at the corners touching them
    and each piece asks which tiles lie on its two sides.
    """
    g2, g3 = np.asarray(g2), np.asarray(g3)
    size = np.array([len(p) for p in polys])
    own = np.repeat(np.arange(len(polys)), size)
    P = np.concatenate([np.asarray(p, float) for p in polys])
    nxt = np.arange(len(P)) + 1
    nxt[np.cumsum(size) - 1] = np.r_[0, np.cumsum(size)[:-1]]
    Q = P[nxt]
    seen = ((np.maximum(P, Q) > 0) & (np.minimum(P, Q) < [w, h])).all(1)
    P, Q, own = P[seen], Q[seen], own[seen]

    ka, kb = np.rint(P * 4).astype(np.int64), np.rint(Q * 4).astype(np.int64)
    real = (ka != kb).any(1)
    P, Q, own, ka, kb = P[real], Q[real], own[real], ka[real], kb[real]
    swap = (ka[:, 0] > kb[:, 0]) | ((ka[:, 0] == kb[:, 0]) & (ka[:, 1] > kb[:, 1]))
    key = np.where(swap[:, None], np.c_[kb, ka], np.c_[ka, kb])
    order = np.lexsort(key.T)
    same = (key[order][1:] == key[order][:-1]).all(1)
    first = np.flatnonzero(same & ~np.r_[False, same[:-1]])
    i, j = order[first], order[first + 1]
    lone = np.ones(len(P), bool)
    lone[order[np.r_[same, False] | np.r_[False, same]]] = False

    out = {1: [], 2: [], 3: []}

    def level(a, b):
        return np.where(g3[a] != g3[b], 3, np.where(g2[a] != g2[b], 2, 1))

    lev = level(own[i], own[j])
    for n in (2, 3):
        out[n] = [(tuple(a), tuple(b)) for a, b in
                  zip(P[i[lev == n]].tolist(), Q[i[lev == n]].tolist())]
    if not lone.any():
        return out

    P, Q, own = P[lone], Q[lone], own[lone]
    # Fractal seams are millions of tiny segments that nothing can cut.
    short = np.hypot(*(Q - P).T) <= 4 * _TOL
    pieces = [(tuple(a), tuple(b)) for a, b in zip(P[short].tolist(), Q[short].tolist())]
    piece_own = own[short].tolist()
    P, Q, own = P[~short], Q[~short], own[~short]
    corners = np.unique(np.r_[P, Q], axis=0) if len(P) else np.zeros((1, 2))
    tree = cKDTree(corners)
    for a, b, o in zip(P.tolist(), Q.tolist(), own.tolist()):
        for c in _cut_at_corners(tuple(a), tuple(b), tree, corners):
            pieces.append(c)
            piece_own.append(o)
    seg = np.array(pieces)
    piece_own = np.array(piece_own)
    d = seg[:, 1] - seg[:, 0]
    n = np.c_[-d[:, 1], d[:, 0]] / np.maximum(np.hypot(*d.T), 1e-9)[:, None]
    mid = seg.mean(1)
    left, right = np.full(len(seg), -1), np.full(len(seg), -1)
    todo = np.arange(len(seg))
    lookup = _CellLookup(polys, s)
    for r in _PROBES:
        both = lookup(np.r_[mid[todo] + n[todo] * r * s, mid[todo] - n[todo] * r * s])
        a, b = both[:len(todo)], both[len(todo):]
        ok = (a >= 0) & (b >= 0) & (a != b)
        left[todo[ok]], right[todo[ok]] = a[ok], b[ok]
        todo = todo[~ok]
        if not len(todo):
            break
    ok = left >= 0
    # Both tiles of a seam bring it along; keep the copy of the lower index.
    other = np.where(left == piece_own, right, left)
    keep = ok & ((piece_own < other) | ((left != piece_own) & (right != piece_own)))
    lev = np.zeros(len(seg), int)
    lev[keep] = level(left[keep], right[keep])
    for m in (2, 3):
        out[m] += [pieces[t] for t in np.flatnonzero(lev == m)]
    return out
