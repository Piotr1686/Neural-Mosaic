"""
src/tools/gen_group_proposals.py
--------------------------------
Three proposals of tile groups + super-groups for every shape (user picks).

A proposal is a pair of label arrays ``(g2, g3)`` over the engine's own cells:
``g2`` = tile group, ``g3`` = super-group. Groups always nest: a super-group is
a union of whole groups. How they are formed depends on the shape's structure:

  lattice   periodic shapes: cells gather around the points of a sub-lattice
  tree      substitution shapes: the supertiles of the construction itself
  polar     radial shapes: ring blocks or spiral arms
  hubs      quasi-periodic shapes: cells gather around the star vertices
  organic   irregular shapes: evenly spread clusters

Usage:  python -m src.tools.gen_group_proposals OUT_DIR [shape ...]
"""
import contextlib
import io
import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import cv2
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt
from scipy.spatial import cKDTree

import src.engine_smart as es
import src.spectre_tiling as st
from src.engine_smart import SmartEngine, shape_names

S = 40                       # tile edge the geometry is built at
OUT = (600, 480)             # size of one proposal picture
ASPECT = OUT[0] / OUT[1]
HUES = [(232, 170, 72), (72, 128, 190), (206, 92, 84), (88, 160, 120),
        (150, 112, 184), (222, 206, 160), (70, 150, 164), (200, 130, 160)]
_EPS = np.array([1.13e-3, 0.71e-3]) * S     # one-sided tie-break, same everywhere

SUNFLOWERS = ("sunflower_grande", "sunflower_grande_inverse", "sunflower_rings",
              "sunflower_soft", "phyllotaxis")
RADIAL = SUNFLOWERS + ("voderberg", "rosette_fractal", "nautilus")
QUASI = ("ammann_beenker", "girih", "penrose", "penrose_p2")


# --- geometry ---------------------------------------------------------------
def cells_of(shape, w, h):
    engine = SmartEngine.__new__(SmartEngine)
    with contextlib.redirect_stdout(io.StringIO()):
        return engine._grout_cells(shape, w, h, S)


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


def find_periods(shape):
    w, h = 1800, 1500
    C, A = measure([p for p, _, _ in cells_of(shape, w, h)])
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
        ok = (dist < .03 * S) & (abs(A[k] - A[inner]) < .04 * A[inner] + .006 * S * S)
        if ok.mean() <= .985:
            continue
        if not good:
            good.append(d[j])
        elif abs(np.cross(good[0], d[j])) > .1 * r[j] * np.linalg.norm(good[0]):
            return np.array([good[0], d[j]])
    return None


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


def nearest(X, P):
    return cKDTree(P).query(X + _EPS)[1]


def vertex_valence(polys):
    """Vertices with the number of cells meeting there (sharp corners only)."""
    seen = {}
    for i, p in enumerate(polys):
        q = np.asarray(p, float)
        a, b = q - np.roll(q, 1, 0), np.roll(q, -1, 0) - q
        turn = abs(np.arctan2(np.cross(a, b), (a * b).sum(1)))
        for v in q[turn > .15]:
            seen.setdefault((round(v[0] / 2), round(v[1] / 2)), [v, set()])[1].add(i)
    return np.array([v for v, _ in seen.values()]), np.array([len(s) for _, s in seen.values()])


def adjacency(polys):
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
def anchor_point(kind, polys, C, A, w, h):
    mid = np.array([w / 2, h / 2])
    if kind == "cell":
        big = np.flatnonzero((A > .97 * A.max()))
        return C[big[np.argmin(np.linalg.norm(C[big] - mid, axis=1))]]
    V, n = vertex_valence(polys)
    inner = (abs(V - mid) < [w * .3, h * .3]).all(1)
    V, n = V[inner], n[inner]
    top = V[n == n.max()]
    return top[np.argmin(np.linalg.norm(top - mid, axis=1))]


def lattice_groups(C, B, anchor, k, m, w, h):
    L2 = sublattice(B, k)
    L3 = sublattice(L2, m)
    pad = 4 * np.linalg.norm(L3[1])
    P2, P3 = points(L2, anchor, w, h, pad), points(L3, anchor, w, h, 2 * pad)
    g2 = nearest(C, P2)
    return g2, nearest(P2, P3)[g2]


def herringbone(C, B, anchor, L, w, h):
    B = reduce_basis(B)
    P = points(B, anchor, w, h, 6 * np.linalg.norm(B[1]))
    mn = np.rint((P - anchor) @ np.linalg.inv(B)).astype(int)[nearest(C, P)]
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
    for _ in range(80):
        g = cKDTree(P).query(X)[1]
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


def ring_blocks(shape, C, A, w, h, width, step=3):
    u, th, dens = polar_coords(shape, C, A, w, h)
    if shape == "voderberg":                    # follow the construction's rings
        r = np.hypot(*(C - [w / 2, h / 2]).T) / (S * math.sqrt(2))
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
            s = sel & (ring == q)
            n2 = 1 if b == 0 else n3 * max(1, round(2 * math.pi * dens[s].mean() / (width * n3)))
            t = (th[s] / (2 * math.pi) + .5 * (b % 2) / n3) % 1
            sec = np.floor(t * n2).astype(int)
            g2[s] = q * 100000 + sec
            g3[s] = b * 100000 + sec // max(1, n2 // n3)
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


def hub_groups(polys, C, order, r2, r3, w, h):
    """Cells gather around star vertices; super-groups around the most
    symmetric of those stars. A local rule, so equal surroundings group alike."""
    V, n = vertex_valence(polys)
    tree = cKDTree(V)
    top = np.sort(np.unique(n))[-3:]
    cand = np.flatnonzero(n >= max(4, order // 2 if order > 6 else 4))
    rot = 2 * math.pi / order
    R = np.array([[math.cos(rot), -math.sin(rot)], [math.sin(rot), math.cos(rot)]])

    def asym(i, radius):
        near = V[tree.query_ball_point(V[i], radius)] - V[i]
        return tree.query(near @ R.T + V[i])[0].mean() / S

    def thin(idx, score, radius):
        P = V[idx]
        tr = cKDTree(P)
        alive, keep = np.ones(len(idx), bool), []
        for j in np.lexsort((P[:, 0], P[:, 1], np.round(score, 4))):
            if alive[j]:
                keep.append(idx[j])
                alive[tr.query_ball_point(P[j], radius)] = False
        return np.array(keep)

    h2 = thin(cand, np.array([asym(i, 2.2 * S) - .15 * n[i] for i in cand]), r2 * S)
    h3 = thin(h2, np.array([asym(i, 5 * S) - .05 * n[i] for i in h2]), r3 * S)
    g2 = nearest(C, V[h2])
    return g2, nearest(V[h2], V[h3])[g2]


def waves(C, h2, amp, period):
    x, y = C.T / S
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


# --- shapes whose construction already knows its groups ----------------------
def spectre_tree(w, h):
    polys, paths = [], []
    orig = st._collect_spectres

    def walk(geom, m, rect, memo, slack, out, path=()):
        box = st._transform_bbox(m, st._node_bbox(geom, memo))
        if (box[2] < rect[0] - slack or box[0] > rect[2] + slack
                or box[3] < rect[1] - slack or box[1] > rect[3] + slack):
            return
        if isinstance(geom, st._Shape):
            n = len(out)
            orig(geom, m, rect, memo, slack, out)
            if len(out) > n:
                polys.append(list(out[-1].points))
                paths.append(path)
            return
        for i, (ct, child) in enumerate(geom.children):
            walk(child, st._mul(m, ct), rect, memo, slack, out, path + (i,))
    st._collect_spectres = walk
    try:
        st.generate_spectre_tiling(w, h, S)
    finally:
        st._collect_spectres = orig
    depth = min(map(len, paths))                # a mystic adds one level
    return polys, [p[:depth] for p in paths]


def sierpinski_tree(w, h):
    paths = {}

    def split(A, B, C, depth, out, path=()):
        ab, bc, ca = (A + B) / 2, (B + C) / 2, (C + A) / 2
        for t in ([(A, B, C)] if depth == 0 else [(ab, bc, ca)]):
            out.append(t)
            z = sum(t) / 3
            paths[(round(z.real, 1), round(z.imag, 1))] = path
        if depth:
            for i, t in enumerate(((A, ab, ca), (ab, B, bc), (ca, bc, C))):
                split(*t, depth - 1, out, path + (i,))
    orig = es._sierpinski_cells
    es._sierpinski_cells = split
    try:
        polys = list(es._gen_sierpinski(None, w, h, S))
    finally:
        es._sierpinski_cells = orig
    out, big, prev = [], -1, None
    for p in polys:
        z = (sum(x for x, _ in p) / 3, sum(y for _, y in p) / 3)
        path = paths[(round(z[0], 1), round(z[1], 1))]
        if path == ():
            big += 1
        out.append((big,) + path)
    return polys, out


def pinwheel_tree(w, h):
    ident = {}
    orig = es._pin_sub

    def sub(A, B, C):
        base = ident.get((A, B, C), (len(ident),))
        kids = orig(A, B, C)
        for i, t in enumerate(kids):
            ident[t] = base + (i,)
        return kids
    es._pin_sub = sub
    try:
        polys = list(es._gen_pinwheel(None, w, h, S))
    finally:
        es._pin_sub = orig
    key = {tuple((z.real, z.imag) for z in t): p for t, p in ident.items()}
    return polys, [key[tuple(p)] for p in polys]


def tree_labels(paths, d2, d3):
    def lab(cut):
        seen = {}
        return np.array([seen.setdefault(cut(p), len(seen)) for p in paths])
    return lab(d2), lab(d3)


# --- the three proposals per shape -------------------------------------------
def proposals(shape):
    """[(title, tiles per super-group, function(w, h) -> polys, g2, g3)]"""
    def plain(fn):
        def run(w, h):
            polys = [p for p, _, _ in cells_of(shape, w, h)]
            C, A = measure(polys)
            return (polys, *fn(polys, C, A, w, h))
        return run

    def org(a, b):
        return plain(lambda P, C, A, w, h: organic(C, a, b))

    if shape == "spectre":
        def tree(up2, up3):
            def run(w, h):
                polys, paths = spectre_tree(w, h)
                return (polys, *tree_labels(paths, lambda p: p[:len(p) - up2],
                                            lambda p: p[:len(p) - up3]))
            return run
        return [("Superkafle konstrukcji: 1. i 2. stopień", 64, tree(1, 2)),
                ("Superkafle konstrukcji: 2. i 3. stopień", 300, tree(2, 3)),
                ("Skupiska po ok. 5 kafli", 35, org(5, 7))]
    if shape == "pinwheel":
        def tree(up2, up3):
            def run(w, h):
                polys, paths = pinwheel_tree(w, h)
                return (polys, *tree_labels(paths, lambda p: p[:len(p) - up2],
                                            lambda p: p[:len(p) - up3]))
            return run
        return [("Trójkąty 5 i 25 kafli", 25, tree(1, 2)),
                ("Trójkąty 25 i 125 kafli", 125, tree(2, 3)),
                ("Skupiska po ok. 7 kafli", 49, org(7, 7))]
    if shape == "sierpinski":
        def tree(d2, d3):
            def run(w, h):
                polys, paths = sierpinski_tree(w, h)
                return (polys, *tree_labels(paths, lambda p: p[:d2], lambda p: p[:d3]))
            return run
        return [("Małe trójkąty (4) w średnich (13)", 16, tree(3, 2)),
                ("Średnie trójkąty (13) w dużych (40)", 40, tree(2, 1)),
                ("Skupiska po ok. 9 kafli", 63, org(9, 7))]
    if shape == "poincare":
        def hyper(mode):
            def run(w, h):
                cells = SmartEngine.__new__(SmartEngine)._grout_cells_poincare(w, h, S)
                polys = [p for p, _, _ in cells]
                hept = np.unique([c[2] for c in cells], return_inverse=True)[1]
                kite = ids(hept, np.array([c[1][1] for c in cells]))
                pairs = adjacency(polys)
                hp = {(min(hept[a], hept[b]), max(hept[a], hept[b]))
                      for a, b in pairs if hept[a] != hept[b]}
                flower = graph_flowers(hept.max() + 1, sorted(hp))
                if mode == 0:
                    return polys, hept, flower[hept]
                kp = {(min(kite[a], kite[b]), max(kite[a], kite[b]))
                      for a, b in pairs if hept[a] != hept[b]}
                tri = components(kite.max() + 1, kp)[kite]
                tp = {(min(tri[a], tri[b]), max(tri[a], tri[b]))
                      for a, b in pairs if tri[a] != tri[b]}
                if mode == 1:
                    return polys, tri, graph_flowers(tri.max() + 1, sorted(tp))[tri]
                return polys, kite, flower[hept]
            return run
        return [("Siedmiokąty w kwiatach", 420, hyper(0)),
                ("Trójkąty wokół wierzchołków, w kwiatach", 420, hyper(1)),
                ("Latawce w kwiatach siedmiokątów", 420, hyper(2))]
    if shape in RADIAL:
        def arms(n, tw, wd):
            return plain(lambda P, C, A, w, h: spiral_arms(shape, C, A, w, h, n, tw, wd))
        n, tw = (24, 2.0) if shape == "nautilus" else (8, 1.6)
        return [("Pierścienie podzielone na bloki", 90,
                 plain(lambda P, C, A, w, h: ring_blocks(shape, C, A, w, h, 2.7))),
                (f"Ramiona spirali ({n})", 90, arms(n, tw, 3.0)),
                ("Skupiska po ok. 7 kafli", 90, org(7, 7))]
    if shape in QUASI:
        order = {"ammann_beenker": 8, "girih": 10}.get(shape, 5)
        big = 1.5 if shape == "girih" else 1.0

        def hubs(r2, r3):
            return plain(lambda P, C, A, w, h: hub_groups(P, C, order, r2 * big, r3 * big, w, h))
        return [("Małe gwiazdy w rozetach", 45, hubs(1.9, 5.2)),
                ("Duże gwiazdy w rozetach", 110, hubs(2.6 if shape == "girih" else 3.1, 6.5 if shape == "girih" else 8.4)),
                ("Skupiska po ok. 7 kafli", 49, org(7, 7))]
    if shape in ("voronoi", "pebbles"):
        return [("Skupiska: 6 kafli, po 6 skupisk", 36, org(6, 6)),
                ("Duże skupiska: 14 kafli, po 5 skupisk", 70, org(14, 5)),
                ("Fale", 90, plain(lambda P, C, A, w, h: waves(C, 5, 1.6, 14)))]
    if shape == "truchet":
        s = S / math.sqrt(1 - math.pi / 8)
        B, at = np.eye(2) * s, np.array([s, s])

        def lat(off, k, m):
            return plain(lambda P, C, A, w, h: lattice_groups(C, B, at * (3 + off), k, m, w, h))
        return [("Obszary między krzywymi", 90, plain(curves)),
                ("Czwórki, po 9 czwórek", 108, lat(.5, 4, 9)),
                ("Krzyże wokół narożników", 75, lat(0, 5, 5))]
    if shape == "truchet_hex":
        a = S / math.sqrt(1.5 * math.sqrt(3) - math.pi / 4)
        B = np.array([[math.sqrt(3), 0], [math.sqrt(3) / 2, 1.5]]) * a

        def lat(off, k, m):
            return plain(lambda P, C, A, w, h: lattice_groups(C, B, np.array(off) * a, k, m, w, h))
        return [("Czwórki pól", 112, lat((0, 0), 4, 7)),
                ("Kwiaty z 7 pól", 196, lat((0, 0), 7, 7)),
                ("Trójki wokół wierzchołków", 84, lat((0, 1), 3, 7))]
    if shape == "dragon":
        def dragon(d2, d3):
            def fn(P, C, A, w, h):
                x, y = np.rint((C - C[0]) / S).astype(int).T
                labs = {}
                for i in range(1, d3 + 1):      # divide by the base (1 + i)
                    bit = (x + y) & 1
                    x = x - bit
                    x, y = (x + y) // 2, (y - x) // 2
                    labs[i] = ids(x, y)
                return labs[d2], labs[d3]
            return plain(fn)
        B = np.eye(2) * S
        return [("Większe smoki: 4 i 32 kafle", 32, dragon(2, 5)),
                ("Większe smoki: 8 i 64 kafle", 64, dragon(3, 6)),
                ("Piątki, po 5 piątek", 25, plain(lambda P, C, A, w, h: lattice_groups(
                    C, B, anchor_point("cell", P, C, A, w, h), 5, 5, w, h)))]
    return periodic(shape, plain)


def curves(P, C, A, w, h):
    """Truchet: cells joined across straight sides, split along the arcs."""
    straight, arcs = [], []
    at = {}
    for i, p in enumerate(P):
        for a, b in zip(p, list(p[1:]) + [p[0]]):
            k = tuple(sorted(((round(a[0] * 4), round(a[1] * 4)), (round(b[0] * 4), round(b[1] * 4)))))
            at.setdefault(k, []).append((i, math.dist(a, b)))
    for v in at.values():
        if len(v) == 2:
            (straight if v[0][1] > .4 * S else arcs).append((v[0][0], v[1][0]))
    g2 = components(len(P), straight)
    return g2, merge_small(g2, arcs, 40)


def periodic(shape, plain):
    warp = shape in ("moire", "puzzle_ribbon")
    if shape in ("puzzle_classic", "moire", "puzzle_ribbon"):
        B = np.eye(2) * float(S)
    elif shape == "puzzle_hex":
        B = es_hex_basis()
    else:
        B = find_periods(shape)
        if B is None:
            raise ValueError(f"no periods for {shape}")
    B = reduce_basis(B)
    p = max(1, round(abs(np.linalg.det(B)) / _mean_area(shape)))
    hexa = abs(B[0] @ B[1]) > .4 * (B[1] @ B[1]) and np.linalg.norm(B[1]) < 1.05 * np.linalg.norm(B[0])

    def coords(P, C, w, h):
        if not warp:
            return C
        rows = 0                                # warped grids: use the cell's index
        x = np.array([q[0][0] for q in P])
        while rows + 1 < len(P) and abs(x[rows + 1] - x[rows]) < .95 * S \
                and C[rows + 1][1] > C[rows][1]:
            rows += 1
        rows += 1
        i = np.arange(len(P))
        c = np.c_[i // rows, i % rows] * float(S) + S / 2
        return c + np.rint((C.mean(0) - c.mean(0)) / S) * S

    def lat(kind, k, m):
        def fn(P, C, A, w, h):
            X = coords(P, C, w, h)
            if warp or shape.startswith("puzzle"):
                mid = X[np.argmin(np.linalg.norm(X - [w / 2, h / 2], axis=1))]
                a = mid if kind == "cell" else mid + (B[0] + B[1]) / (3 if hexa else 2)
            else:
                a = anchor_point(kind, P, C, A, w, h)
            return lattice_groups(X, B, a, k, m, w, h)
        return plain(fn)

    def herr(L):
        def fn(P, C, A, w, h):
            X = coords(P, C, w, h)
            a = (X[np.argmin(np.linalg.norm(X - [w / 2, h / 2], axis=1))]
                 if warp or shape.startswith("puzzle") else anchor_point("cell", P, C, A, w, h))
            return herringbone(X, B, a, L, w, h)
        return plain(fn)

    if p >= 12:                                 # gereh, rosette: big periods
        def stars(P, C, A, w, h):
            V, n = vertex_valence(P)
            V = V[n >= max(6, .5 * n.max())]
            a = anchor_point("vertex", P, C, A, w, h)
            L = sublattice(B, 3 if hexa else 4)
            pts = points(L, a, w, h, 3 * np.linalg.norm(L[1]))
            extra = [q for q in (C[A > .97 * A.max()] if shape == "gereh" else V)]
            P2 = np.vstack([V, np.array(extra)]) if shape == "gereh" else V
            g2 = nearest(C, P2)
            return g2, nearest(P2, pts)[g2]
        m = 7 if hexa else 5
        return [("Rozety i łączniki", 6 * p, plain(stars)),
                ("Duże rozety", (3 if hexa else 4) * p, lat("vertex", 1, 3 if hexa else 4)),
                ("Bloki wokół środków, w kwiatach", m * p, lat("cell", 1, m))]
    if p >= 5:
        few = 4 if shape == "kites" else 7      # kites: 7 is the current grouping
        return [(f"Małe rozety, po {few}", few * p, lat("vertex", 1, few)),
                ("Trójki rozet, po 3", 9 * p, lat("vertex", 3, 3)),
                ("Grupy wokół dużego kafla, po 4", 4 * p, lat("cell", 1, 4))]
    if hexa:
        if p == 1:
            return [("Trójki, po 7 trójek", 21, lat("vertex", 3, 7)),
                    ("Kwiaty z 7 kafli, po 3 kwiaty" if shape == "hexagon" else
                     "Kwiaty z 7 kafli, po 7 kwiatów",
                     21 if shape == "hexagon" else 49, lat("cell", 7, 3 if shape == "hexagon" else 7)),
                    ("Rozety z 19 kafli, po 7", 133, lat("cell", 19, 7))]
        return [("Małe rozety, po 7", 7 * 3 * p if p == 2 else 7 * p,
                 lat("cell" if p == 2 else "cell", 3 if p == 2 else 1, 7)),
                ("Duże rozety, po 3", 49 * p // 2, lat("cell", 7, 3)),
                ("Rozety wokół wierzchołków", 16 * p, lat("vertex", 4, 4))]
    if p == 1:
        return [("Piątki, po 5 piątek", 25, lat("cell", 5, 5)),
                ("Czwórki, po 9 czwórek", 36, lat("vertex", 4, 9)),
                ("Jodełka", 24, herr(3))]
    return [("Bloki wokół środków, po 5", 5 * max(1, round(6 / p)) * p,
             lat("cell", max(1, round(6 / p)), 5)),
            ("Bloki wokół wierzchołków, po 9", 9 * max(1, round(4 / p)) * p,
             lat("vertex", max(1, round(4 / p)), 9)),
            ("Jodełka", 16 * p, herr(2))]


def es_hex_basis():
    a = S * math.sqrt(2 / math.sqrt(3))
    P = [p for p, _, _ in cells_of("puzzle_hex", 1200, 1000)]
    C, _ = measure(P)
    d = C[None, :200] - C[:200, None]
    d = d[(np.hypot(d[..., 0], d[..., 1]) < 1.3 * a) & (np.hypot(d[..., 0], d[..., 1]) > 1)]
    ang = np.arctan2(d[:, 1], d[:, 0])
    rot = np.angle(np.exp(6j * ang).mean()) / 6
    return a * np.array([[math.cos(rot), math.sin(rot)],
                         [math.cos(rot + math.pi / 3), math.sin(rot + math.pi / 3)]])


def _mean_area(shape):
    w, h = 1200, 1000
    C, _ = measure([p for p, _, _ in cells_of(shape, w, h)])
    return w * h / ((C > 0) & (C < [w, h])).all(1).sum()


# --- drawing -----------------------------------------------------------------
def draw(polys, g2, g3, w, h):
    """Label maps instead of shared edges, so T-junctions need no special care."""
    k = 1.5 * OUT[0] / w
    size = (round(w * k), round(h * k))
    # cv2, not Pillow: Pillow drops whole scanlines of curved outlines.
    lab = np.full(size[::-1], -1, np.int32)
    for i, p in enumerate(polys):
        cv2.fillPoly(lab, [np.rint(np.asarray(p) * k * 16).astype(np.int32)], i, shift=4)
    if (lab < 0).any():
        near = distance_transform_edt(lab < 0, return_distances=False, return_indices=True)
        lab = lab[tuple(near)]
    g2 = np.unique(g2, return_inverse=True)[1].ravel()
    g3 = np.unique(g3, return_inverse=True)[1].ravel()
    hue = colour(g3[lab], g3.max() + 1, len(HUES))
    tone = colour(g2[lab], g2.max() + 1, 5)
    base = np.array(HUES, float)[hue[g3]]
    shade = np.array([.70, .84, .97, 1.10, 1.22])[tone[g2]]
    rgb = np.clip(base * shade[:, None], 0, 255).astype(np.uint8)[lab]
    for g, width, col in ((np.arange(len(polys)), 1, None), (g2, 3, (24, 24, 28)),
                          (g3, 7, (8, 8, 10))):
        m = g[lab]
        e = np.zeros(m.shape, np.uint8)
        e[:, 1:] |= m[:, 1:] != m[:, :-1]
        e[1:] |= m[1:] != m[:-1]
        if width > 1:
            e = cv2.dilate(e, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (width, width)))
        on = e > 0
        rgb[on] = (rgb[on] * .72).astype(np.uint8) if col is None else col
    return Image.fromarray(rgb).resize(OUT, Image.Resampling.LANCZOS)


def colour(lab, n, k):
    """Greedy colouring of a label map so touching regions differ."""
    pairs = set()
    for a, b in ((lab[:, 1:], lab[:, :-1]), (lab[1:], lab[:-1])):
        m = a != b
        pairs |= set(map(tuple, np.unique(np.c_[a[m], b[m]], axis=0)))
    near = [set() for _ in range(n)]
    for a, b in pairs:
        near[a].add(b)
        near[b].add(a)
    out = np.full(n, -1)
    for i in range(n):
        used = [sum(out[j] == c for j in near[i]) for c in range(k)]
        out[i] = min(range(k), key=lambda c: (used[c], (c - i * 3) % k))
    return out


def current(shape, w, h):
    cells = cells_of(shape, w, h)
    seen = {}

    def lab(g):
        return np.array([seen.setdefault((j, c[j]), len(seen)) for c in cells for j in (g,)])
    return [c[0] for c in cells], lab(1), lab(2)


def typical(polys, g, w, h):
    """Median tile count of the groups the frame does not cut."""
    C, _ = measure(polys)
    g = np.unique(g, return_inverse=True)[1].ravel()
    cut = np.unique(g[((C < S) | (C > [w - S, h - S])).any(1)])
    size = np.delete(np.bincount(g), cut)
    return int(np.median(size)) if len(size) else None


def run(job):
    shape, out = job
    res = []
    try:
        todo = proposals(shape)
        if shape in SmartEngine._HIERARCHICAL_GROUT:
            todo = [("OBECNA", {"square": 81, "triangle": 42, "hexagon": 49, "kites": 42,
                                "poincare": 60, "penrose": 60}[shape],
                     lambda w, h: current(shape, w, h))] + todo
        for title, tiles, fn in todo:
            n = min(4200, max(260, 9 * tiles)) * _mean_area(shape) / S ** 2
            h = int(S * math.sqrt(n / ASPECT))
            w = int(h * ASPECT)
            polys, g2, g3 = fn(w, h)
            nest = len(np.unique(np.c_[g2, g3], axis=0)) == len(np.unique(g2))
            tag = "0" if title == "OBECNA" else str(len(res) + 1 - (todo[0][0] == "OBECNA"))
            name = f"{shape}_{tag}.jpg"
            draw(polys, g2, g3, w, h).save(Path(out) / name, quality=88)
            res.append({"file": name, "tag": tag, "title": title, "nested": nest,
                        "per_group": typical(polys, g2, w, h),
                        "per_super": typical(polys, g3, w, h)})
    except Exception as exc:                    # one bad shape must not stop the sheet
        import traceback
        return shape, res, f"{exc!r} {traceback.format_exc().splitlines()[-3:]}"
    return shape, res, None


if __name__ == "__main__":
    out_dir = Path(sys.argv[1])
    out_dir.mkdir(parents=True, exist_ok=True)
    names = sys.argv[2:] or shape_names()
    with ProcessPoolExecutor(6) as pool:
        done = list(pool.map(run, [(n, str(out_dir)) for n in names]))
    index = out_dir / "index.json"
    data = json.loads(index.read_text(encoding="utf-8")) if index.exists() else {}
    for shape, res, err in done:
        data[shape] = res
        bad = [r["tag"] for r in res if not r["nested"]]
        print(shape, [(r["per_group"], r["per_super"]) for r in res],
              f"NOT NESTED {bad}" if bad else "", f"ERROR {err}" if err else "")
    index.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
