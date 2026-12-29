"""
src/grout.py
------------
Hierarchical grout (multi-level tile borders) — engine-agnostic geometry.

Productionised home of the group-id + edge-classification logic first
prototyped in ``src/tools/gen_grout_proposals.py``. User verdict 2026-07-05:
grout thickness must be USER-SELECTABLE, so widths are expressed as presets
(thin / medium / thick) that the caller scales to its own tile size. The
engine's border pass and the proposal tool both import from here so the
geometry has a single definition (the proposal docstring's stated plan:
"after the verdict the same group-id logic moves into the engine").

Data model
==========
A *cell* is ``(poly, g2, g3)``:
  * ``poly`` — list of ``(x, y)`` vertices in image space (y down),
  * ``g2``   — level-2 group id (any hashable),
  * ``g3``   — level-3 group id (any hashable).
Level 1 is always the individual tile.

``classify_edges`` keys every cell edge by its rounded endpoints and assigns
it the HIGHEST level whose group ids differ across it; frame-boundary edges
(shared by only one cell) close the top group. ``draw_grout`` paints the
classified segments as ANTI-ALIASED round-capped capsules (locally
supersampled, composited through an L mask) so diagonal seams stay smooth at
any zoom — see the function docstring for why plain ``ImageDraw.line`` is not
enough.

The ``sub7`` flower grouping is the one shared helper: flower centres form the
norm-7 sublattice of the axial hex lattice spanned by A=(2,1), B=(-1,3); a
hex's membership is exact (centre + 6 unit neighbours, no metric rounding).
The sublattice's own coordinates are again an axial hex lattice, so level 3 is
literally ``sub7`` applied to the level-2 coordinates.

Pure Python + PIL. Deterministic (no RNG here).
"""
import math
import zlib
from bisect import bisect_right

from PIL import Image, ImageChops, ImageDraw, ImageFilter

# ---------------------------------------------------------------------------
# Width presets
# ---------------------------------------------------------------------------
# Line width per level. Values are px at the proposal montage's reference scale
# (supersample 2, ~26-tile canvas -> hex edge ~55 px); the engine rescales them
# to its own tile size via ``scale_widths``. Ratios between levels are the
# user-facing "look" and are preserved by the scaling.
# Level-1 widths chosen by A/B on the real 8K render (2026-07-21): at the
# project's default tile_scale 0.75 (base_s=75, factor 75/55=1.36) the L1 values
# below resolve to thin=1px, medium=3px, thick=5px -- the "each tile" uniform
# grout the GUI/CLI draw at level 1. L2/L3 stay ~2.5x/5x for the graded look at
# an explicit level 2/3 request.
PRESETS = {
    "thin":   {1: 1, 2: 3,  3: 5},
    "medium": {1: 2, 2: 5,  3: 10},
    "thick":  {1: 4, 2: 10, 3: 20},
}
DEFAULT_PRESET = "medium"

# The structures a user can ask to have outlined, lowest first. Only the shapes
# in engine_smart._HIERARCHICAL_GROUT actually HAVE levels 2 and 3; the flat
# ones own a single level and ignore the choice.
LEVELS = (1, 2, 3)
DEFAULT_MIN_LEVEL = 1

# Tile edge (px) the preset widths above are tuned for. ``scale_widths`` keeps
# grout width proportional to tile edge length so the same preset reads the
# same at any tile scale.
REFERENCE_TILE_PX = 55.0


def preset_names():
    """Ordered preset names (single source of truth for GUI/CLI choices)."""
    return list(PRESETS.keys())


# ---------------------------------------------------------------------------
# Colour palette + stroke styles (user verdict 2026-07-19: all 10 proposed
# styles accepted, plus a basic colour choice; "solid" is the classic capsule)
# ---------------------------------------------------------------------------
GROUT_COLORS = {
    "black":   (0, 0, 0),
    "white":   (245, 245, 245),
    "gray":    (128, 128, 128),
    "silver":  (196, 199, 204),
    "cream":   (235, 225, 205),
    "gold":    (198, 161, 54),
    "red":     (170, 45, 40),
    "orange":  (210, 120, 45),
    "green":   (60, 130, 70),
    "blue":    (50, 90, 170),
    "cyan":    (0, 190, 235),
    "magenta": (170, 60, 150),
}
DEFAULT_COLOR = "black"


def color_names():
    """Ordered colour names (single source of truth for GUI/CLI choices)."""
    return list(GROUT_COLORS.keys())


def resolve_color(name):
    if name not in GROUT_COLORS:
        raise ValueError(f"unknown grout color {name!r}; "
                         f"choices: {color_names()}")
    return GROUT_COLORS[name]


def scale_widths(preset, tile_px, reference_tile_px=REFERENCE_TILE_PX,
                 min_level=1):
    """Return ``{level: width_px}`` for ``preset`` scaled to a tile of edge
    ``tile_px``. Widths stay proportional to tile edge length; each is at least
    1 px so a selected level never silently vanishes.

    ``min_level`` — the LOWEST structure that gets an outline; levels below it
    are given width 0, which :func:`draw_grout` skips. Note the direction: to
    outline the 7-hex flowers you keep the HIGH levels, not the low ones. An
    edge is classified as the highest level that separates two groups, so a
    single hexagon's border is level 2 where its neighbour is in the same
    flower and level 3 where it is not — asking for "flowers only" therefore
    means "levels >= 2", never "levels <= 2".

    min_level=1 : every tile outlined (a kite, a square, ...) — the default
    min_level=2 : only the groups (kites: the 6-kite hexagon)
    min_level=3 : only the super-groups (kites: the 7-hexagon flower)
    """
    if preset not in PRESETS:
        raise KeyError(f"unknown grout preset {preset!r}; "
                       f"choices: {preset_names()}")
    factor = float(tile_px) / float(reference_tile_px)
    return {lvl: (max(1, round(w * factor)) if lvl >= min_level else 0)
            for lvl, w in PRESETS[preset].items()}


def stable_seed(name):
    """Deterministic 31-bit seed from a string. Replaces ``hash(name)``, which
    is salted per-process (PYTHONHASHSEED) and would make seeded output
    non-reproducible across runs — a determinism invariant for this project.
    """
    return zlib.crc32(name.encode("utf-8")) & 0x7FFFFFFF


# ---------------------------------------------------------------------------
# sub-7 flower grouping on the axial hex lattice
# ---------------------------------------------------------------------------
_A = (2, 1)
_B = (-1, 3)
_UNIT7 = {(0, 0), (1, 0), (0, 1), (-1, 0), (0, -1), (1, -1), (-1, 1)}


def sub7(q, r):
    """Map axial hex ``(q, r)`` to the lattice coords ``(i, j)`` of its
    7-flower. Flower centres are ``i*A + j*B``; every hex is either a centre or
    one of its six unit neighbours, so membership is exact.
    """
    # inverse of M = [[2,-1],[1,3]] (det 7): y = (3q + r, -q + 2r) / 7
    yi = (3 * q + r) / 7.0
    yj = (-q + 2 * r) / 7.0
    for di in (0, -1, 1):
        for dj in (0, -1, 1):
            i = round(yi) + di
            j = round(yj) + dj
            cq = i * _A[0] + j * _B[0]
            cr = i * _A[1] + j * _B[1]
            if (q - cq, r - cr) in _UNIT7:
                return (i, j)
    raise AssertionError(f"sub7 failed for ({q},{r})")


# ---------------------------------------------------------------------------
# edge classification + drawing
# ---------------------------------------------------------------------------
def _vkey(p):
    """Quantise a vertex to 1/4-px so shared edges of adjacent cells collide on
    the same dict key despite float rounding."""
    return (round(p[0] * 4), round(p[1] * 4))


def classify_edges(cells):
    """Classify every cell edge by the highest level whose group ids differ.

    ``cells`` — iterable of ``(poly, g2, g3)``. Returns ``{1: [...], 2: [...],
    3: [...]}`` where each list holds ``(a, b)`` endpoint pairs. An edge shared
    by two cells takes level 2 if their ``g2`` differ, level 3 if their ``g3``
    differ (checked last, so it wins); an edge on the frame boundary (only one
    adjacent cell) is level 3 to close the top group. Cells must be materialised
    as a list because indices key the adjacency map.
    """
    cells = list(cells)
    edges = {}
    for idx, (poly, _, _) in enumerate(cells):
        for a, b in zip(poly, poly[1:] + poly[:1]):
            key = tuple(sorted((_vkey(a), _vkey(b))))
            edges.setdefault(key, []).append((idx, a, b))

    by_level = {1: [], 2: [], 3: []}
    for adj in edges.values():
        idx0, a, b = adj[0]
        if len(adj) == 1:
            level = 3                     # frame boundary: close the top group
        else:
            _, g2a, g3a = cells[idx0]
            _, g2b, g3b = cells[adj[1][0]]
            level = 1
            if g2a != g2b:
                level = 2
            if g3a != g3b:
                level = 3
        by_level[level].append((a, b))
    return by_level


def draw_grout(img, by_level, level_w, color=(0, 0, 0), ss=4, style="solid"):
    """Paint classified grout segments onto a ``PIL.Image``, anti-aliased.

    ``style`` — stroke style name (see :func:`style_names`). ``"solid"``
    (default) is the classic capsule pass below, byte-identical to the
    pre-style implementation; any other name dispatches to the styled
    renderer, which synthesises decorative strokes along the same classified
    segments. ``color`` is the base stroke colour; styles with intrinsic
    accents (bevel shading, neon core, kintsugi highlight, bead rims) derive
    them from it by mixing towards white/black. Black neon glows cyan.

    ``by_level`` — output of :func:`classify_edges`. ``level_w`` — ``{level:
    width_px}`` (e.g. from :func:`scale_widths`); a level with width <= 0 is
    skipped, so passing only ``{1: w}`` draws flat (non-hierarchical) grout.

    Every segment is rendered as a round-capped capsule into a small local
    buffer supersampled ``ss``x, LANCZOS-downscaled and composited into one
    full-resolution L mask; ``color`` is pasted through that mask in a single
    pass (so level draw order cannot matter). This is the `_LazyMask aa=4`
    pattern from the engine and the reason the pass exists: the original
    implementation drew straight onto the canvas with ``ImageDraw.line``,
    which Pillow does NOT anti-alias — every diagonal seam carried a hard
    1-px staircase that read as pixelated grout when zooming a 16K render.
    The defect never showed in the approved proposal montages because
    ``gen_grout_proposals.render_panel`` draws its panels at SS=2 and
    downsizes. Round caps double as the joint filler at segment meetings
    (the old per-endpoint ellipses, now on every level).
    """
    if style != "solid":
        if style not in _STYLES:
            raise ValueError(f"unknown grout style {style!r}; "
                             f"choices: {style_names()}")
        _draw_grout_styled(img, by_level, level_w, color, ss, style)
        return
    mask = Image.new("L", img.size, 0)
    for level in (1, 2, 3):
        wd = level_w.get(level, 0)
        if wd <= 0:
            continue
        r = wd / 2.0
        for a, b in by_level[level]:
            x0 = math.floor(min(a[0], b[0]) - r) - 1
            y0 = math.floor(min(a[1], b[1]) - r) - 1
            x1 = math.ceil(max(a[0], b[0]) + r) + 1
            y1 = math.ceil(max(a[1], b[1]) + r) + 1
            loc = Image.new("L", ((x1 - x0) * ss, (y1 - y0) * ss), 0)
            d = ImageDraw.Draw(loc)
            la = ((a[0] - x0) * ss, (a[1] - y0) * ss)
            lb = ((b[0] - x0) * ss, (b[1] - y0) * ss)
            d.line([la, lb], fill=255, width=round(wd * ss))
            rr = wd * ss / 2.0
            for p in (la, lb):
                d.ellipse([p[0] - rr, p[1] - rr, p[0] + rr, p[1] + rr],
                          fill=255)
            # BOX, not LANCZOS: at an integer factor BOX is the exact
            # supersampling average — interiors stay a full 255 and edges get
            # their true coverage fraction. LANCZOS ringing reaches the centre
            # of thin (~4 px) L1 lines and leaves them ~247 instead of 255.
            loc = loc.resize((x1 - x0, y1 - y0), Image.Resampling.BOX)
            # paste-with-self ~ screen blend: interiors stay 255, AA edges
            # only ever brighten, so overlapping capsules cannot leave seams
            mask.paste(loc, (x0, y0), loc)
    img.paste(color, (0, 0), mask)


# ---------------------------------------------------------------------------
# Styled strokes (2026-07-19). Each style synthesises geometry per classified
# SEGMENT into one or more full-canvas L masks (one per colour layer), using
# the same local-buffer ss-supersample + BOX + paste-with-self machinery as
# the solid pass, then the layers are composited in declaration order.
#
# Pattern phase and jitter come from crc32 of the segment's quantised
# endpoints (never an RNG, never hash()) so a styled render is reproducible
# bit-for-bit across processes and identical for both cells of a seam.
#
# Segments shorter than one pattern period fall back to a thin solid capsule:
# densely polygonised curved seams (truchet arcs) therefore degrade to solid
# lines instead of restarting the pattern every few px. All amplitudes and
# periods scale with the level width, so thin/medium/thick presets restyle
# the pattern coherently.
# ---------------------------------------------------------------------------
def _mix(c1, c2, t):
    return tuple(round(a + (b - a) * t) for a, b in zip(c1, c2))


def _seg_crc(a, b, salt=0):
    return zlib.crc32(repr((_vkey(a), _vkey(b), salt)).encode("ascii"))


def _seg_frame(a, b):
    L = math.hypot(b[0] - a[0], b[1] - a[1])
    if L == 0:
        return 0.0, (1.0, 0.0), (0.0, 1.0)
    u = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
    return L, u, (-u[1], u[0])


def _at(a, u, n, t, off):
    return (a[0] + t * u[0] + off * n[0], a[1] + t * u[1] + off * n[1])


def _blit_polyline(mask, pts, wd, ss):
    """Round-capped, round-jointed polyline into ``mask`` (the solid pass's
    local-buffer pattern, generalised from 2 points to N)."""
    if len(pts) < 2 or wd <= 0:
        return
    r = wd / 2.0
    x0 = math.floor(min(p[0] for p in pts) - r) - 1
    y0 = math.floor(min(p[1] for p in pts) - r) - 1
    x1 = math.ceil(max(p[0] for p in pts) + r) + 1
    y1 = math.ceil(max(p[1] for p in pts) + r) + 1
    loc = Image.new("L", ((x1 - x0) * ss, (y1 - y0) * ss), 0)
    d = ImageDraw.Draw(loc)
    lpts = [((p[0] - x0) * ss, (p[1] - y0) * ss) for p in pts]
    lw = max(1, round(wd * ss))
    d.line(lpts, fill=255, width=lw, joint="curve")
    rr = lw / 2.0
    for p in (lpts[0], lpts[-1]):
        d.ellipse([p[0] - rr, p[1] - rr, p[0] + rr, p[1] + rr], fill=255)
    loc = loc.resize((x1 - x0, y1 - y0), Image.Resampling.BOX)
    mask.paste(loc, (x0, y0), loc)


def _blit_dot(mask, c, r, ss):
    if r <= 0:
        return
    x0, y0 = math.floor(c[0] - r) - 1, math.floor(c[1] - r) - 1
    x1, y1 = math.ceil(c[0] + r) + 1, math.ceil(c[1] + r) + 1
    loc = Image.new("L", ((x1 - x0) * ss, (y1 - y0) * ss), 0)
    d = ImageDraw.Draw(loc)
    lc = ((c[0] - x0) * ss, (c[1] - y0) * ss)
    d.ellipse([lc[0] - r * ss, lc[1] - r * ss, lc[0] + r * ss, lc[1] + r * ss],
              fill=255)
    loc = loc.resize((x1 - x0, y1 - y0), Image.Resampling.BOX)
    mask.paste(loc, (x0, y0), loc)


def _sy_zigzag(m, a, b, wd, ss):
    L, u, n = _seg_frame(a, b)
    P = 5.0 * wd
    if L < 1.4 * P:                           # room for one tooth each way
        _blit_polyline(m["main"], [a, b], 0.5 * wd, ss)
        return
    amp, pts, side, t = 1.6 * wd, [a], 1, P / 2
    while t < L - P / 4:
        pts.append(_at(a, u, n, t, amp * side))
        side, t = -side, t + P / 2
    pts.append(b)
    _blit_polyline(m["main"], pts, 0.55 * wd, ss)


def _sy_stitch(m, a, b, wd, ss):
    L, u, n = _seg_frame(a, b)
    dash, gap = 2.2 * wd, 2.2 * wd
    if L < dash + gap:
        mid = L / 2.0
        _blit_polyline(m["main"], [_at(a, u, n, max(0.0, mid - dash / 2), 0),
                                   _at(a, u, n, min(L, mid + dash / 2), 0)],
                       0.6 * wd, ss)
        return
    k, t = 0, gap / 2
    while t + dash <= L:
        tilt = 0.5 * wd if k % 2 == 0 else -0.5 * wd
        _blit_polyline(m["main"], [_at(a, u, n, t, -tilt),
                                   _at(a, u, n, t + dash, tilt)],
                       0.6 * wd, ss)
        k, t = k + 1, t + dash + gap


def _sy_beads(m, a, b, wd, ss):
    L, u, n = _seg_frame(a, b)
    step, r = 2.6 * wd, 0.95 * wd
    ts = list(_frange(step / 2, L, step)) if L >= step else [L / 2.0]
    for t in ts:
        c = _at(a, u, n, t, 0)
        _blit_dot(m["rim"], c, r + 0.3 * wd, ss)
        _blit_dot(m["fill"], c, r, ss)


def _sy_kintsugi(m, a, b, wd, ss):
    L, u, n = _seg_frame(a, b)
    step = 2.5 * wd
    if L < 2 * step:
        _blit_polyline(m["gold"], [a, b], 0.7 * wd, ss)
        return
    pts = [a]
    for i, t in enumerate(_frange(step, L - step / 2, step)):
        off = ((_seg_crc(a, b, i) & 255) / 255.0 - 0.5) * 2.2 * wd
        pts.append(_at(a, u, n, t, off))
    pts.append(b)
    _blit_polyline(m["gold"], pts, 0.85 * wd, ss)
    _blit_polyline(m["hl"], pts, 0.3 * wd, ss)


def _frange(a, b, step):
    t = a
    while t <= b:
        yield t
        t += step


# ---------------------------------------------------------------------------
# Whole-edge strokes (2026-12-28). A curved seam reaches us as dozens of tiny
# segments, so any per-segment pattern falls apart on it. These styles first
# join the segments of one tile edge (`_join_edges`) and then draw along the
# whole edge, addressing it by arc length (`_Edge.at`). A renderer has the
# signature ``fn(img, edges, level_w, color, ss)`` with edges = [(level, _Edge)].
# ---------------------------------------------------------------------------
_BLACK, _WHITE = (0, 0, 0), (255, 255, 255)
_MAX_EDGE_TURN = 35.0     # degrees; a sharper bend is a tile corner


class _Edge:
    """One tile edge: a polyline addressed by arc length and normal offset."""

    __slots__ = ("pts", "cum", "normals", "length")

    def __init__(self, pts):
        self.pts = pts
        self.cum = [0.0]
        seg_n = []
        for p, q in zip(pts, pts[1:]):
            L, _, n = _seg_frame(p, q)
            self.cum.append(self.cum[-1] + L)
            seg_n.append(n)
        self.length = self.cum[-1]
        self.normals = []
        for i in range(len(pts)):
            n0, n1 = seg_n[max(0, i - 1)], seg_n[min(i, len(seg_n) - 1)]
            nx, ny = n0[0] + n1[0], n0[1] + n1[1]
            d = math.hypot(nx, ny) or 1.0
            self.normals.append((nx / d, ny / d))

    def at(self, t, off=0.0):
        """Point at arc length ``t``, moved ``off`` px along the normal. Beyond
        the ends it continues straight, so round strokes are not squashed."""
        i = min(max(bisect_right(self.cum, t) - 1, 0), len(self.pts) - 2)
        L = self.cum[i + 1] - self.cum[i]
        f = (t - self.cum[i]) / L if L else 0.0
        g = min(1.0, max(0.0, f))
        (px, py), (qx, qy) = self.pts[i], self.pts[i + 1]
        (ax, ay), (bx, by) = self.normals[i], self.normals[i + 1]
        return (px + (qx - px) * f + (ax + (bx - ax) * g) * off,
                py + (qy - py) * f + (ay + (by - ay) * g) * off)


def _tooth_px(wd):
    return max(4.0, 2.0 * wd)


def _thin(pts, gap):
    """Drop vertices closer than ``gap`` px to the last kept one; ends stay."""
    kept = [pts[0]]
    for p in pts[1:-1]:
        if math.dist(p, kept[-1]) >= gap and math.dist(p, pts[-1]) >= gap:
            kept.append(p)
    return kept + [pts[-1]]


def _merge_subpixel(by_level, level_w, active):
    """Snap a seam made of sub-pixel segments to a grid of half a stroke.

    Only koch_snowflake needs it: its two flake sizes approximate the shared
    seam with slightly different sub-pixel teeth, so the seam arrives twice and
    tangled. Anything with segments of a pixel or more is returned untouched.
    """
    segs = [s for level in active for s in by_level[level]]
    if not segs or sum(math.dist(a, b) for a, b in segs) / len(segs) >= 1.0:
        return by_level
    grid = max(1.5, 0.5 * min(level_w[level] for level in active))
    out, seen = {1: [], 2: [], 3: []}, set()
    for level in reversed(active):            # the highest level wins a tie
        for a, b in by_level[level]:
            ka, kb = ((round(p[0] / grid), round(p[1] / grid)) for p in (a, b))
            k = (ka, kb) if ka <= kb else (kb, ka)
            if ka != kb and k not in seen:
                seen.add(k)
                out[level].append(tuple((x * grid, y * grid) for x, y in (ka, kb)))
    return out


_SEAM_TOL = 0.6           # px; vertices this close are the same point


def _split_tees(by_level):
    """Cut long seams where a neighbour's corner touches them, once per piece.

    Where one long tile side faces two shorter ones (brick_wall, pythagorean,
    weave, ...) the seam reaches us twice: as the long side and as the two short
    ones. A solid line hides that, a pattern does not: two waves out of phase ran
    along the same edge. Such sides have no exact twin, so `classify_edges` put
    them all on level 3 and only that level needs cutting.
    """
    segs = [s for level in (1, 2, 3) for s in by_level[level]]
    if not segs or sum(math.dist(a, b) for a, b in segs) / len(segs) < 1.0:
        return by_level                       # fractal seam: _merge_subpixel
    size = 16.0
    grid, reps = {}, {}

    def rep(p):
        k = _vkey(p)
        if k not in reps:
            cx, cy = int(p[0] // size), int(p[1] // size)
            near = [q for i in (cx - 1, cx, cx + 1) for j in (cy - 1, cy, cy + 1)
                    for q in grid.get((i, j), ()) if math.dist(p, q) <= _SEAM_TOL]
            if near:
                reps[k] = min(near, key=lambda q: math.dist(p, q))
            else:
                reps[k] = p
                grid.setdefault((cx, cy), []).append(p)
        return reps[k]

    snapped = {level: [(rep(a), rep(b)) for a, b in by_level[level]]
               for level in (1, 2, 3)}
    out, seen = {1: [], 2: [], 3: []}, set()
    for level in (3, 2, 1):
        for a, b in snapped[level]:
            chain = [a, b]
            L, u, n = _seg_frame(a, b)
            if level == 3 and L > 2 * _SEAM_TOL:
                cuts = []
                for i in range(int((min(a[0], b[0]) - 1) // size),
                               int((max(a[0], b[0]) + 1) // size) + 1):
                    for j in range(int((min(a[1], b[1]) - 1) // size),
                                   int((max(a[1], b[1]) + 1) // size) + 1):
                        for q in grid.get((i, j), ()):
                            dx, dy = q[0] - a[0], q[1] - a[1]
                            t = dx * u[0] + dy * u[1]
                            if (_SEAM_TOL < t < L - _SEAM_TOL
                                    and abs(dx * n[0] + dy * n[1]) <= _SEAM_TOL):
                                cuts.append((t, q))
                chain = [a] + [q for _, q in sorted(cuts)] + [b]
            for p, q in zip(chain, chain[1:]):
                k = (p, q) if p <= q else (q, p)
                if p != q and k not in seen:
                    seen.add(k)
                    out[level].append((p, q))
    return out


def _join_edges(by_level, level_w):
    """Join classified segments into whole tile edges: ``[(level, _Edge)]``.

    An edge runs through a vertex only if exactly two segments of the same level
    meet there and the bend is gentle; junctions and tile corners end it. Levels
    that are not drawn are ignored, so they cannot cut a group outline short.

    Bends between two segments shorter than about the stroke itself are teeth of
    a fractal seam (koch_snowflake), not tile corners: the edge runs through them
    and `_thin` drops the detail no stroke could show. Without this every tooth
    was drawn as an edge of its own, thousands of times slower.
    """
    active = [level for level in (1, 2, 3) if level_w.get(level, 0) > 0]
    by_level = _merge_subpixel(by_level, level_w, active)
    inc = {}
    for level in active:
        for a, b in by_level[level]:
            ka, kb = _vkey(a), _vkey(b)
            if ka != kb:
                inc.setdefault(ka, []).append((level, a, b, kb))
                inc.setdefault(kb, []).append((level, b, a, ka))

    def onward(prev, here, level):
        meet = inc[_vkey(here)]
        if len(meet) != 2:
            return None
        kp = _vkey(prev)
        onw = [m for m in meet if m[3] != kp]
        if len(onw) != 1 or onw[0][0] != level:
            return None
        _, p, q, _ = onw[0]
        tooth = _tooth_px(level_w[level])
        if math.dist(prev, here) < tooth and math.dist(p, q) < tooth:
            return q
        turn = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0])
                            - math.atan2(here[1] - prev[1], here[0] - prev[0]))
        return q if abs((turn + 180.0) % 360.0 - 180.0) <= _MAX_EDGE_TURN else None

    def key(a, b):
        ka, kb = _vkey(a), _vkey(b)
        return (ka, kb) if ka <= kb else (kb, ka)

    edges, used = [], set()
    for level in active:
        for a, b in by_level[level]:
            k = key(a, b)
            if k in used or k[0] == k[1]:
                continue
            used.add(k)
            pts = [a, b]
            for _ in range(2):                # grow forwards, then backwards
                while True:
                    q = onward(pts[-2], pts[-1], level)
                    if q is None or key(pts[-1], q) in used:
                        break
                    used.add(key(pts[-1], q))
                    pts.append(q)
                pts.reverse()
            edges.append((level, _Edge(_thin(pts, 0.5 * level_w[level]))))
    return edges


def _local(pts, pad, ss):
    """Supersampled buffer around ``pts``: (image, draw, origin, to_local)."""
    x0 = math.floor(min(p[0] for p in pts) - pad) - 1
    y0 = math.floor(min(p[1] for p in pts) - pad) - 1
    x1 = math.ceil(max(p[0] for p in pts) + pad) + 1
    y1 = math.ceil(max(p[1] for p in pts) + pad) + 1
    loc = Image.new("L", ((x1 - x0) * ss, (y1 - y0) * ss), 0)
    return (loc, ImageDraw.Draw(loc), (x0, y0),
            lambda p: ((p[0] - x0) * ss, (p[1] - y0) * ss))


def _commit(mask, loc, origin, ss):
    """Downsample a local buffer and merge it into ``mask`` (maximum wins, so
    neighbouring edges never add up at a corner)."""
    loc = loc.resize((loc.width // ss, loc.height // ss), Image.Resampling.BOX)
    box = (*origin, origin[0] + loc.width, origin[1] + loc.height)
    mask.paste(ImageChops.lighter(mask.crop(box), loc), origin)


def _blit_strokes(mask, strokes, wd, ss):
    """Many round-capped polylines of one width through a single buffer."""
    if not strokes:
        return
    loc, d, origin, to = _local([p for st in strokes for p in st], wd / 2, ss)
    lw = max(1, round(wd * ss))
    r = lw / 2.0
    for st in strokes:
        pts = [to(p) for p in st]
        d.line(pts, fill=255, width=lw, joint="curve")
        for x, y in (pts[0], pts[-1]):
            d.ellipse([x - r, y - r, x + r, y + r], fill=255)
    _commit(mask, loc, origin, ss)


def _line_mask(size, edges, level_w, factor, ss):
    mask = Image.new("L", size, 0)
    for level, e in edges:
        _blit_strokes(mask, [e.pts], factor * level_w[level], ss)
    return mask


def _corner_slopes(edges, reach):
    """Per edge, how fast a stroke may swing away from each of its two ends.

    At a corner of angle ``v`` two edges stay apart as long as neither leaves its
    own line by more than ``distance * tan(v / 2)``. Directions are taken
    ``reach`` px along the edge, so an arc counts with its real course.
    """
    at_vertex, dirs = {}, []
    for i, (_, e) in enumerate(edges):
        r = min(reach, e.length)
        ends = []
        for end, (p, q) in enumerate(((e.pts[0], e.at(r)),
                                      (e.pts[-1], e.at(e.length - r)))):
            ends.append(math.atan2(q[1] - p[1], q[0] - p[0]))
            at_vertex.setdefault(_vkey(p), []).append((i, end))
        dirs.append(ends)
    slopes = [[math.inf, math.inf] for _ in edges]
    for meet in at_vertex.values():
        for i, end in meet:
            gaps = [abs((dirs[k][m] - dirs[i][end] + math.pi) % (2 * math.pi)
                        - math.pi) for k, m in meet if (k, m) != (i, end)]
            if gaps:
                slopes[i][end] = math.tan(min(min(gaps), 3.1) / 2)
    return slopes


def _st_sinusoid(img, edges, level_w, color, ss):
    """A meander of half circles. A whole number of them fills each edge, and
    they flatten towards a corner so that neighbouring edges meet in a point
    instead of tangling."""
    mask = Image.new("L", img.size, 0)
    widest = max(2.0, float(max(level_w.values())))
    slopes = _corner_slopes(edges, 5.2 * widest)
    for (level, e), (slope0, slope1) in zip(edges, slopes):
        wd = max(2.0, float(level_w[level]))  # below 2 px the wave is just noise
        if e.length < 2 * 2.6 * wd:
            _blit_strokes(mask, [e.pts], 0.5 * wd, ss)
            continue
        n = round(e.length / (2.6 * wd))
        span = e.length / n
        waves = []
        for k in range(n):
            mid = (k + 0.5) * span
            room = min(mid * slope0, (e.length - mid) * slope1) - 0.5 * wd
            amp = min(span / 2, max(0.0, room)) * (1.0 if k % 2 == 0 else -1.0)
            waves.append([e.at(mid - span / 2 * math.cos(ph), amp * math.sin(ph))
                          for ph in [i * math.pi / 8 for i in range(9)]])
        _blit_strokes(mask, waves, 0.5 * wd, ss)
    img.paste(color, (0, 0), mask)


def _st_double(img, edges, level_w, color, ss):
    # The outline of one wide line. Offsetting each segment separately made the
    # two strokes cross at every corner.
    img.paste(color, (0, 0), ImageChops.subtract(
        _line_mask(img.size, edges, level_w, 2.65, ss),
        _line_mask(img.size, edges, level_w, 1.75, ss)))


def _ribbon_mask(size, edges, level_w, width, ss):
    """Edges as filled ribbons of changing width. ``width(e, i, n)`` gives the
    width in stroke units at step ``i`` of ``n``; the ends are rounded."""
    mask = Image.new("L", size, 0)
    for level, e in edges:
        wd = float(level_w[level])
        n = max(12, min(64, math.ceil(e.length / 2)))
        halves = [wd * width(e, i, n) / 2 for i in range(n + 1)]
        left = [e.at(e.length * i / n, h) for i, h in enumerate(halves)]
        right = [e.at(e.length * i / n, -h) for i, h in enumerate(halves)]
        loc, d, origin, to = _local(left + right, wd, ss)
        d.polygon([to(p) for p in left + right[::-1]], fill=255)
        for p, h in ((e.pts[0], halves[0]), (e.pts[-1], halves[-1])):
            (x, y), r = to(p), h * ss
            d.ellipse([x - r, y - r, x + r, y + r], fill=255)
        _commit(mask, loc, origin, ss)
    return mask


def _st_taper(img, edges, level_w, color, ss):
    """Leaf-shaped edges: 30% of the width at the corners, 130% mid-edge."""
    img.paste(color, (0, 0), _ribbon_mask(
        img.size, edges, level_w,
        lambda e, i, n: 0.3 + math.sin(math.pi * i / n), ss))


def _st_calligraphy(img, edges, level_w, color, ss):
    """A broad nib held at 45 degrees: strokes running along the nib are 30% of
    the width, strokes across it 150%."""
    def width(e, i, n):
        step = e.length / n
        p, q = e.at(max(0, i - 1) * step), e.at(min(n, i + 1) * step)
        _, _, nrm = _seg_frame(p, q)
        return 0.3 + 1.2 * abs(nrm[0] - nrm[1]) / math.sqrt(2)

    img.paste(color, (0, 0), _ribbon_mask(img.size, edges, level_w, width, ss))


def _st_rope(img, edges, level_w, color, ss):
    """A thick band of slanted, highlighted strands (at least 6 px wide, or the
    strands could not be told apart)."""
    body = color if sum(color) > 150 else _mix(color, _WHITE, 0.30)
    rim, strand, shine = (Image.new("L", img.size, 0) for _ in range(3))
    for level, e in edges:
        band = max(6.0, 2.6 * level_w[level])
        _blit_strokes(rim, [e.pts], band, ss)
        n = max(1, round(e.length / (0.62 * band)))
        period = e.length / n
        r = 0.36 * min(period, band)
        reach = band / 2 - r - 0.06 * band
        strands, shines = [], []
        for i in range(n):
            t = (i + 0.5) * period
            strands.append([e.at(t + x * 0.42 * band, x * reach)
                            for x in (-1, -0.6, -0.2, 0.2, 0.6, 1)])
            shines.append([e.at(t + (x * 0.42 - 0.10) * band, x * reach)
                           for x in (-0.6, -0.2, 0.2, 0.5)])
        _blit_strokes(strand, strands, 2 * r, ss)
        _blit_strokes(shine, shines, 0.55 * r, ss)
    img.paste(_mix(color, _BLACK, 0.7), (0, 0), rim)
    img.paste(body, (0, 0), strand)
    img.paste(_mix(body, _WHITE, 0.55), (0, 0), shine)


_BEVEL_STEPS = 8


def _st_bevel(img, edges, level_w, color, ss):
    """Raised tiles lit from the top-left: each edge brightens the tile below or
    right of it and shades the one above or left, fading into the tile."""
    light, dark = Image.new("L", img.size, 0), Image.new("L", img.size, 0)
    for level, e in edges:
        depth = max(4.0, 2.6 * level_w[level])
        for side in (1.0, -1.0):
            lit = [side * (n[0] + n[1]) / math.sqrt(2) for n in e.normals]
            bufs = {}
            # Widest strip first, each brighter one painted over it. The inner
            # rim is shortened towards both ends, which mitres the corners.
            for k in range(_BEVEL_STEPS, 0, -1):
                deep = depth * k / _BEVEL_STEPS
                trim = min(0.45 * e.length, 0.6 * deep)
                shrink = 1.0 - 2.0 * trim / e.length if e.length else 0.0
                inner = [e.at(trim + t * shrink, side * deep) for t in e.cum]
                level_k = 1.0 - (k - 1) / _BEVEL_STEPS
                for i in range(len(e.pts) - 1):
                    v = (lit[i] + lit[i + 1]) / 2
                    mask = light if v > 0 else dark
                    if id(mask) not in bufs:
                        bufs[id(mask)] = (mask, _local(e.pts, depth, ss))
                    _, d, _, to = bufs[id(mask)][1]
                    d.polygon([to(e.pts[i]), to(e.pts[i + 1]),
                               to(inner[i + 1]), to(inner[i])],
                              fill=round(255 * level_k * abs(v)))
            for mask, (loc, _, origin, _) in bufs.values():
                _commit(mask, loc, origin, ss)
    img.paste(_WHITE, (0, 0), light.point(lambda v: round(v * 0.60)))
    img.paste(_BLACK, (0, 0), dark.point(lambda v: round(v * 0.65)))
    img.paste(color, (0, 0), _line_mask(img.size, edges, level_w, 0.35, ss))


def _st_neon(img, edges, level_w, color, ss):
    """A bright core in a soft glow. The glow is screened on, so it only ever
    adds light; the photo is dimmed a little under it, or it would vanish on
    bright skies. Black cannot glow and is replaced with cyan."""
    if color == _BLACK:
        color = GROUT_COLORS["cyan"]
    wd = min(w for w in level_w.values() if w > 0)
    base = _line_mask(img.size, edges, level_w, 1.2, ss)
    near = base.filter(ImageFilter.GaussianBlur(1.3 * wd + 0.5))
    far = base.filter(ImageFilter.GaussianBlur(4.0 * wd + 1.0))
    del base
    dim = far.point(lambda v: 255 - min(110, int(v * 1.5)))
    glow = ImageChops.add(near.point(lambda v: min(255, int(v * 1.3))),
                          far.point(lambda v: min(255, int(v * 1.5))))
    del near, far
    img.paste(Image.merge("RGB", [
        ImageChops.screen(ImageChops.multiply(band, dim),
                          glow.point(lambda v, c=c: v * c // 255))
        for band, c in zip(img.split(), color)]), (0, 0))
    img.paste(_mix(color, _WHITE, 0.85), (0, 0),
              _line_mask(img.size, edges, level_w, 0.6, ss))


# Per-segment style -> (ordered colour layers, per-segment draw fn). A layer is
# (mask_key, colour_fn(base_rgb) -> rgb, alpha). Whole-edge style -> renderer.
_STYLES = {
    "zigzag":   ([("main", lambda c: c, 1.0)], _sy_zigzag),
    "sinusoid": _st_sinusoid,
    "double":   _st_double,
    "stitch":   ([("main", lambda c: c, 1.0)], _sy_stitch),
    "beads":    ([("rim", lambda c: _mix(c, (0, 0, 0), 0.55), 1.0),
                  ("fill", lambda c: c, 1.0)], _sy_beads),
    "rope":     _st_rope,
    "bevel":    _st_bevel,
    "neon":     _st_neon,
    "kintsugi": ([("gold", lambda c: c, 1.0),
                  ("hl", lambda c: _mix(c, (255, 255, 255), 0.55), 0.90)],
                 _sy_kintsugi),
    "taper":    _st_taper,
    "calligraphy": _st_calligraphy,
}
DEFAULT_STYLE = "solid"


def style_names():
    """Ordered style names, "solid" first (single source of truth)."""
    return ["solid"] + list(_STYLES.keys())


def _draw_grout_styled(img, by_level, level_w, color, ss, style):
    # Bevel shades each side of a seam for its own tile, so it wants the long
    # sides whole; everything else must run along a seam only once.
    if style != "bevel":
        by_level = _split_tees(by_level)
    if callable(_STYLES[style]):
        edges = _join_edges(by_level, level_w)
        if edges:
            _STYLES[style](img, edges, level_w, color, ss)
        return
    layers, draw_fn = _STYLES[style]
    masks = {key: Image.new("L", img.size, 0) for key, _, _ in layers}
    for level in (1, 2, 3):
        wd = level_w.get(level, 0)
        if wd <= 0:
            continue
        for a, b in by_level[level]:
            draw_fn(masks, a, b, float(wd), ss)
    for key, col_fn, alpha in layers:
        mask = masks[key]
        if alpha < 1.0:
            mask = mask.point(lambda v, al=alpha: round(v * al))
        img.paste(col_fn(color), (0, 0), mask)
