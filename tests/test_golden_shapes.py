"""Golden pixel-regression guard for SmartEngine._do_render.

Sprint 2 (PLAN_SHAPES.md) extracts a shared `_polygon_sector` helper out of the
kites/spectre branches and introduces the SHAPE_MODES registry. This test locks
the exact rendered output of four representative shapes (two grid, two polygon)
BEFORE the refactor so the refactor can be proven byte-for-byte identical.

The library, target and render parameters are fully deterministic (fixed RNG
seed, solid-colour PNG tiles, analytic gradient target), so the SHA-256 of each
render is stable. If a golden hash changes, either the render output genuinely
changed (regression — investigate) or an intentional pixel change was made (e.g.
bumping a new shape's `aa`, which is a deliberate break — regenerate the golden
via scratch tooling and note it in the commit).
"""
import hashlib
import threading

import numpy as np
import pytest
from PIL import Image

from src.engine_smart import SmartEngine

# Golden hashes (env `mosaic`). Keyed by (shape_mode, border_mode).
# 2026-07-08 (a): square/True + hexagon_romb regenerated after the grid
# branches gained _mean_fill_outside_mask (deliberate matching improvement).
# 2026-07-08 (b): all shaped cases regenerated again for masked top-K
# re-scoring (_mask_cell_weights — out-of-mask cells no longer influence the
# match). square/False stays bit-identical through BOTH changes: its
# full-canvas mask makes mean-fill a numeric no-op and yields wmask=None,
# which skips the weighted re-scoring — the plain GEMM path is untouched.
# 2026-08-20: ALL 90 regenerated after the anti-repetition penalty gained a
# colour-fidelity band (freq_tolerance_de). The penalty used to be unbounded, so
# used_counts**2 eventually outgrew any distance gap and flat regions filled
# with dark, badly-matching tiles; it is now confined to a dE budget around each
# sector's best match. The band re-ranks candidates in every sector that has
# seen a repeat, so nothing stayed bit-identical this time -- including
# square/False, which had survived both 2026-07-08 changes.
# 2026-12-28 (S2): 74 of 98 regenerated for two deliberate matching changes.
# (1) Frame-crossing polygon tiles are matched only on their visible part
# instead of averaging in black padding (_sample_masked_sector). (2) Masked
# re-scoring uses true distances, not squared ones, so the penalty and its band
# weigh the same as on the unmasked path. square/False has no mask weights and
# stayed bit-identical; square/True has a 94% mask, so (2) does move it.
# 2026-12-29 (S6b): 44 of 98 regenerated. (1) Without borders the canvas starts as
# the photo instead of black, which moves the soft-edged seams of borderless
# renders; Gap renders keep the black canvas and did not move. (2) hexagon_romb no
# longer shifts its samples twice, hence the one Gap hash that changed. The longer
# no-repeat radius is NOT visible here: this library is below SMALL_LIBRARY and
# keeps the old radius (guarded in test_seams_and_repeats.py instead).
GOLDEN = {
    # 2026-07-21: square + hexagon_romb regenerated after the standard-grid /
    # hexagon_romb branches stopped BLACK-padding partial edge crops (they now
    # mean-fill the off-canvas remainder and paste the visible content at its
    # true position). Deliberate matching fix: black padding was dragging edge
    # tiles' LAB features dark and matching dark tiles (brick_wall's left
    # half-bricks). Only these grid goldens moved; kites/spectre/polygon use
    # branches that already pasted at the true offset and are unchanged.
    ("square", False): "868586c964f3a7f1cbd664d2f52bedbe780ba8939fcb8c3e9d798ec3111c724d",
    ("square", True): "82f1c83b3ce25766da9619d3d4014fc7d69ad843cf0b08e4a753d6eb8d8b80ce",
    ("hexagon_romb", False): "a4065b284951b65a49dfa1374b258726afde0078e91d06b3cfcc6ac5d23dada6",
    ("hexagon_romb", True): "44eebcd79092d9fc2bf45f6b01242d815632706ac6b629f39349f2519581040e",
    # 2026-07-26: kites regenerated after the border cull changed from
    # "centroid inside the frame" to "bbox overlaps the frame". The old test
    # dropped every border kite whose centre fell outside, leaving a saw-tooth
    # of bare canvas along the right/bottom/top edges (2.35% of the frame, up
    # to 12.6% inside the bottom band). Deliberate coverage fix — see
    # test_kites_covers_the_whole_frame in tests/test_grout_engine.py.
    ("kites", False): "bd66d5735b2cce84c9156730fb1b15a9cd2d2c59e72246127129f64f376fd797",
    ("kites", True): "55b75f8bf3825356d40df4d1a05c8a77ceb840cc710e3c42c2088e9c747cefbd",
    ("spectre", False): "3c910482e3dfd53da53bcffbe8ea438a1a16a4733f711fa49938b2ada80e5f89",
    ("spectre", True): "6f37e6cf2f6c686f5ee2e607aa5520f3c18d7305fe1d071f98e54a24c7e2b2e7",
    # New polygon shape wired via the generic dispatch + _polygon_sector
    # (2026-07-10). Geometry is deterministic (Vogel seeds + Voronoi, no RNG),
    # so these hashes lock the first render — no "before" to match against.
    ("sunflower_grande", False): "2e6d41633e24b3b2fe0f8f9414757d8974ea69e12c2f52492d05d38619f61778",
    ("sunflower_grande", True): "05372f251353314e785675c085f8da9198de9856888754dc72e854df351601e8",
    ("sunflower_grande_inverse", False): "82d85824e427169a6f6cd462a6a130ba74ff06903c60d8b6fee8c81674bcc7ab",
    ("sunflower_grande_inverse", True): "54d5b0a2e49ba1587142b512d51eb4f8c8f367fac69b7815c82cb53b2425781f",
    ("sunflower_soft", False): "85000501d75817af2c59517414da562bd14cff6eee925fb62187f4f41553674c",
    ("sunflower_soft", True): "3173518a2a4f7ae502ba4a5b0dfeef3bef764beebadfa484ffea8c37ee8c1354",
    ("sunflower_rings", False): "f65a7e5f81c4e75bd2e264a31038038a25effd05ee68b3ca31db2773dd47698d",
    ("sunflower_rings", True): "8bfb06e0170a6c2719f8f0365e6ca9cf85d54ff6e368cc679bdd3ee942b56ba6",
    # rhombs family: log-spiral quad mesh, k solved from base_s (density scales
    # with tile_scale). Deterministic (no RNG), so these lock the first render.
    # S5 variable-cell shapes: uniform Voronoi (seeded RNG from dims -> stable
    # per size) and canonical phyllotaxis (Vogel power=0.5, no RNG).
    # voronoi regenerated 2026-07-17 (hull-cell recovery in _voronoi_cells):
    # unbounded hull cells used to be dropped, which at the golden frame left
    # rim holes (6 recovered cells, 61 -> 67; ~5% of pixels changed, ALL at the
    # frame rim — interior verified untouched via a pixel-diff mask against the
    # old render, which still matched the old hash bit-for-bit). The other 20
    # family goldens (pebbles/sunflowers/phyllotaxis) did NOT change —
    # the two-pass fix keeps bounded cells bit-identical by design.
    ("voronoi", False): "ce76b4dc00f887d6c7b79831bb4770852b111703831ea28cfa1840c0c9cbf6b6",
    ("voronoi", True): "22de9d2e18cab871bd3ca18c5d89087659f57dbfbed6df9783b8910c81bd7c3a",
    ("phyllotaxis", False): "c949500a4065467b24f0b631645826c87a3a5bd2ee565b0a8c7c3a8b76bfb1e2",
    ("phyllotaxis", True): "31a84c2f0da0d96f5784f776386068933549428f917ed6fcdc2d56ddaf9a55e3",
    # Deterministic Fable tessellations (2026-07-11): geometry ported from
    # gen_fable_shape_schemes.py, pure constructions (no RNG). Hashes lock the
    # first render, verified identical across two separate processes.
    ("pinwheel", False): "655d7d35103d88471669356843054c1d9446e56acd2ef7778a90a59d5bfaa702",
    ("pinwheel", True): "1a3c61322ae9ccb25a0f10fdadedf433123326276edccf7cd73be510e822e375",
    ("cairo", False): "53ba2f7d07f53b8d6966d6eebb08dece2648b72d37f1e812b5e4e0e822740314",
    ("cairo", True): "59b516b1c1be012de1857e70d37c8c4cd4abdcff5591b23018f2294a931d0b89",
    ("floret", False): "69c00535b3e1242c6af6c674283419627b9d2da747b217346291c0535d109cfb",
    ("floret", True): "a720f412ee233b0ce64f4335f1ff24c6c7f3a55fb6f5eb76be7e187866e1cba5",
    ("gosper", False): "48e7296b9c1470b1f61d7a5a4a4088dbc741f44357b3253fbe50b75156ab25b5",
    ("gosper", True): "ca37e1f1f9f88356c3ebbf427a213f14685faea32a0c9b85c6e96a5d26706488",
    # Archimedean tessellations + sunburst (2026-07-11): rebuilt from the
    # scheme PNGs (original generator code was lost with the Opus scratchpad).
    # Pure constructions (no RNG); hashes lock the first render, verified
    # identical across two separate processes.
    ("trunc_square", False): "b2beed1e02f322458c95ac5285c558d1f4aaf2eaf8ee161d73f9a1a7c55b2260",
    ("trunc_square", True): "a854ec7208ca203efd72cf0bd45805c01dd3d74e0d0a9b2bb2ff33269b464f2a",
    ("trunc_hex", False): "3e7af9a92ed1ef021c12bdbca5f5f331c8281746ec0e371636287d39ef225be1",
    ("trunc_hex", True): "e7934d9a90bd5a9627e38002b2eb98c11322034138fdb8164421962f1d139bc3",
    ("rhombitrihex", False): "ea8c9f3f0d98333f89f0418f281dbe4a34273108354f2c9a7f93fd7ee26b2baf",
    ("rhombitrihex", True): "a3de5aedcbb1cbf8ec060ec6c633742e8b68b846fa0c140c1666ee2ea312b769",
    ("pythagorean", False): "093efe3c8a14ec6000e9b0078dae268dde258f3b156b954b4cbd132c39fc671c",
    ("pythagorean", True): "d9846fcb5d618a63fc7768b54e8369df0a7db16b7d3a826fb9d2d7cd3d5744bc",
    # De Bruijn multigrid duals (2026-07-11): penrose P3 (pentagrid N=5,
    # gamma sum=1) + ammann_beenker (N=4). Deterministic (fixed generic
    # offsets, no RNG); hashes lock the first render, cross-process verified.
    ("penrose", False): "90874694ea153309f2ef97f0ca02237fc581e25d05fc26a457a1fb74a1419b71",
    ("penrose", True): "047af49b8b5f825f240e0a8a3933a8488eff1247eabcec92ae145e686cdc5af8",
    ("ammann_beenker", False): "b28003def4312f48c2b67598e2ce6d0aa049a9e0b47e00f24408eb12138d1a3f",
    ("ammann_beenker", True): "91d2aa4ff3df50a085e397ae336f1cceffe0c318cc476ffe3e116462283ce3b3",
    # Last three Fable shapes (2026-07-13): voderberg (rings of bent slivers,
    # bow made radius-relative), escher_hex (p1 hexagon deformation) and
    # weave (basketweave rebuilt as a true partition: visible ribbon pieces +
    # knot cells). Pure constructions (no RNG); hashes lock the first render,
    # verified identical across two separate processes.
    ("voderberg", False): "706abdb1074d6236412d31f0e0f851a1144d6041cb626bc0bdfcf33a4fba3646",
    ("voderberg", True): "16cf35db304f2d7bc798d1de5b9007330a6d6ea038a22d972abf4883c772437c",
    ("escher_hex", False): "d68567a8feace2eca1bde6f711cae09d22b52ff6b4e0dde4a7195467d415baa2",
    ("escher_hex", True): "dd2eb37702dfc1d2260feb723df67b3716d1403261ac63f402d4383d2136bb6f",
    ("weave", False): "1572affa0c4747a041aff4c5eab0ec095b795878bffa8d40dad20efe567509fc",
    ("weave", True): "832b555d4b2160cc2082b505d631c9cb88941672ad4becfd7ea822c05dbe746b",
    # Truchet (2026-07-13): arcs polygonised by _sun_arc with a sagitta-driven
    # pitch (_arc_pitch), tile orientation from an integer hash of the lattice
    # index -> no RNG, same pattern at every resolution. Cross-process verified.
    ("truchet", False): "a59c1e305dde5aa4344eedee6ad3291c6d0f08fae161eec514b860d31b955027",
    ("truchet", True): "597c45032e4dbc4723590109fb70d50a672a3e88c5c513c8bd310cfa54d5c596",
    ("truchet_hex", False): "077bd6a9a80f9f5d6135f775740e5b592efd1fcf272c2494f4cd7aeaa06cb489",
    ("truchet_hex", True): "7883260ccf531888126ead86f2c80359b291c06c25f2e9dca34b21edde1cf659",
    # girih (2026-07-14): decagon rosettes seeded on a Penrose-vertex
    # quasi-lattice, greedy fill between them, leftovers traced. Carries NO RNG
    # and no frozen seed (the plan expected one), so these hashes are stable
    # across processes — verified in two separate interpreters.
    ("girih", False): "3c08e3b42e5359895e345bb954e8262a76791ed03220355d28230724c863c6f5",
    ("girih", True): "467983c05ed8df885ba59db19b8171e77c67b10750c58249dd526cdc348af55b",
    # poincare (2026-07-15, krok 4 b++): {7,3} band tiling, heptagons split into
    # 7 khatam kites, each subdivided by a hyperbolic transfinite quad mesh. BFS
    # over disc reflections + pure geometry, NO RNG and no frozen seed — hashes
    # verified byte-identical across two separate interpreters (like girih). The
    # tmp golden library (tile_NNN.png) shares no basename with data/tiles_hires
    # (coco_*.jpg), so the hi-res overlay is a no-op here and the hash is portable.
    ("poincare", False): "68fb275a383b287f6e750847d231e1fadd7ea6800d8a6d179fd6e607269d24ea",
    ("poincare", True): "d609d4264a402e326ae9f9848caccd70b66155fb24975a1739dc900b9553777f",
    # penrose_p2 (2026-07-16, sprint E1): P2 kites & darts via P3 deflation +
    # Robinson B->A conversion + mirror-twin merge. No RNG; the merge iterates
    # dicts/int-sets only, so order is process-independent — hashes verified
    # identical across two interpreters, one with PYTHONHASHSEED=1.
    ("penrose_p2", False): "ccc6bcdfa80cf5d4b6f8993d2045d93c98fad627587e09652314a20e4c32b418",
    ("penrose_p2", True): "09bc629169df17c8babd128cecf844f1dce295b2521868d90c6081840cc5a481",
    # E2 (2026-07-17). pebbles: variable-density Voronoi, seeded from dimensions
    # via _shape_seed; verified across two interpreters, one with
    # PYTHONHASHSEED=1. (E2's other shape, `bloom`, was cut on 2026-08-20 as a
    # near-duplicate of `phyllotaxis`.)
    ("pebbles", False): "3d68d5aea5b0b21bddb94624b2e05c9e7d64e777b252fc7c5654ae64994a2723",
    ("pebbles", True): "c103f226a616d4064f48784ff4c67febbd777e789755ca68531711b6b1cba8be",
    # E3 (2026-07-17). stagger_tri: triangle rows at a constant x-phase, so the
    # rows slip and every row line is a T-junction seam. NOT `triangle`, which
    # shifts the phase by half a base each row via its (c+r)%2 flip rule — see
    # the translation-invariant gate in test_grout_engine. Pure arithmetic, no
    # RNG; verified across two interpreters, one with PYTHONHASHSEED=1.
    ("stagger_tri", False): "6b3e2f599478a0bc00f7125a568d05dcddbe27fa00ac361ec454dbfc028f010d",
    ("stagger_tri", True): "86d4d1dd55bd8f457eb24658004a33c90c9158370847b9a5cce804ca6ea346ff",
    # braid (2026-07-18): basketweave rebuilt as a true partition — 2x1 bricks
    # in alternating horizontal/vertical pairs on a 2x2 checkerboard. NOT
    # `brick_wall` (single running bond, one orientation); the extra vertical
    # bricks are an orientation set no rigid motion adds, proven by the
    # translation-invariant gate in test_grout_engine. Pure arithmetic, no RNG;
    # verified across two interpreters, one with PYTHONHASHSEED=1.
    ("braid", False): "dad414ec41661081de5428f3310a43133d25e980e4290f302ef1f46fc2de46be",
    ("braid", True): "8e5016efb7dc46511cad5c2440001f09bb6d5a527285dcaf516c008844580bb4",
    # moire (2026-07-18): a quad grid displaced by a two-grating interference
    # field. Cells stay gap-free (shared displaced vertices) but warp in
    # shape/size with the beat — verified on a real render NOT to collapse to
    # `square` (CV of cell area ~0.27, only ~28% of edges axis-aligned; a square
    # lattice would be 0 and 100%). Pure arithmetic, no RNG; verified across two
    # interpreters, one with PYTHONHASHSEED=1.
    ("moire", False): "8336bda28f8ec30b16d7f19ec0948d29ae8675a2931cfad7467ff84a05f41550",
    ("moire", True): "ac4ccdd0520edaeb964160b5a3722d51856f916e059e68f0edb8bad11d045e02",
    # puzzle family (2026-07-19, sprint P): die-cut jigsaw tabs as per-edge
    # shared polylines (crc32-keyed, no RNG) on three lattices — classic
    # ribbon-cut grid, sine-warped ribbon grid, flat-top hex. Verified across
    # two interpreters, one with PYTHONHASHSEED=1. The dedup of the profile's
    # junction vertices is load-bearing: doubled consecutive points broke
    # Pillow's scanline parity inside the aa=4 masks (1-2 px strips).
    ("puzzle_classic", False): "bbc0a61ab8746653cfe5f185f1a1e1a2c40db60cfd084435e87e1398277045f0",
    ("puzzle_classic", True): "f7274bde01bcbaa5a652737903eaa0f05ea6affb3fc5d6fd25e9a36fda32261f",
    ("puzzle_ribbon", False): "31b145608317cf38bb91da2070f248336a6dc796bac5fe17f3ad68ae37c04534",
    ("puzzle_ribbon", True): "fab6606d2f89ffe51036ece2ce5a79bf44f6460ed4a89fc0ff20f294e92f5084",
    ("puzzle_hex", False): "7820d116503e4ea597678c6f54b143292827b58d196c9c30680649042ad6e3d4",
    ("puzzle_hex", True): "266aa84f46f127d1746f2096e248cc228ec1fba910919b459b103e6fbecf48af",
    # E4 (2026-07-19). dragon: order-8 twindragon rep-tile, boundary chained
    # from edge-cancelled unit squares (sharpest-left at pinches); (1+i)^8=16
    # so the tile lattice is the square lattice, u=base_s/16 -> area exactly
    # base_s^2. Only int/int-tuple hashing (unsalted), verified across two
    # interpreters, one with PYTHONHASHSEED=1.
    ("dragon", False): "59fab6218c63212e5c998a4c97d4bec85222d58a32ea356f05b94af5354d2d2f",
    ("dragon", True): "cb31d88dc16eeb16bf9211a05e5bdded05f0981dff4317100f8d98e3b9a62416",
    # koch_island: depth-2 Minkowski teragon walked on an INTEGER turtle
    # (exact coords), period 4^2 = 16 units (NOT the bbox — the 2026-07-03
    # trap), area-preserving generator -> tile area base_s^2 exactly.
    # koch_snowflake: two-size tessellation (big flakes + 2x small 1/sqrt(3)
    # rotated 30 deg in the lattice holes), depth FIXED at 4 — finite-depth
    # seams are sub-pixel (min coverage 0.686 vs voderberg's shipped 0.502).
    # Both verified across two interpreters, one with PYTHONHASHSEED=1.
    ("koch_island", False): "4846bf2bce6f242acd770e935427e43b6d1d06f5209024915b61a2233d7111e4",
    ("koch_island", True): "e0276d530e2c3bfb3a85e4c5a43cfe98add6ac3a99ce303abce3755431c9bcb5",
    ("koch_snowflake", False): "bc3ab5da6e18dcfb32889581cb8a13ef9d624a1ce45afa14dae5bb097b4a9d48",
    ("koch_snowflake", True): "aed2e738f1214d7b5f8caa39fe5271edff11834c041e46f3ac2bee180f6e2a41",
    # E5 (2026-07-19). gereh: 4.8.8 with every octagon split into 16 kites
    # (8-point khatam star, r_in=0.60*apothem); the gap square is the DIAMOND
    # with vertices on the axes — the scheme's axis-aligned square (phase
    # pi/4) was a real bug hidden by the proposal PNG's outlines (11k hole px,
    # caught by the coverage gate). rosette: 3.12.12, dodecagon -> 12 core
    # kites + 12 petals + 12 edge triangles; interstitial holes anchored
    # analytically at lattice-triangle centroids (the filtered-centre trap
    # cannot occur). Both pure trig, no RNG; verified across two
    # interpreters, one with PYTHONHASHSEED=1.
    ("gereh", False): "5d40447a2d685f42833a70625049589bcb17682e82edcaaf3f71ba4e76494852",
    ("gereh", True): "9228c2979ed97ef49b53dd7b90fe75fe61f303d05f5dbc0492fc09a873477ffd",
    ("rosette", False): "08ad071e2adbc28fe2bdaa4e042dd5c1606f997bc82e20fee77241cfe072bf81",
    ("rosette", True): "35925cdd6bbe16680d611d6e98c8e8be40d9d6045aaad50891fc2eded4f30a4f",
    # E6 (2026-07-20). scales: circles of r=base_s/sqrt(2) on the checkerboard
    # lattice (dx=2r, dy=r); each cell = its disk minus the two disks of the
    # row below, which cut it exactly at (+-r, 0) and (0, r). The boundary is
    # assembled from QUARTER arcs fetched through center(i, j), so a bite is
    # bit-for-bit the neighbour's dome quarter -> exact partition, no slivers.
    # Pitch from _arc_pitch (the scale radius does not grow with the frame —
    # the truchet_hex faceting trap). Pure trig, no RNG; verified across two
    # interpreters, one with PYTHONHASHSEED=1.
    ("scales", False): "04c12118e1f6a9d0c3dc4bbbd356650c85482b790a928c113c4f514b534e3ff8",
    ("scales", True): "35372e653a208248c65802a9988668a95589ae2036da3c80dae3e417a9b268b4",
    # nautilus: log-polar chambers about a pole OUTSIDE the frame
    # (-0.55*cx, -0.30*cy — the scheme's (-1.55, -1.30) in half-frame units),
    # constant nsec + g = 1 + 2*pi/nsec so chambers stay square as they grow.
    # The outside pole IS the 'good centre' answer: the visible radius band is
    # bounded away from zero, so no cap fan and nothing collapses. Per-ring
    # swirl makes ring arcs T-junction (voderberg precedent) — coverage is
    # gated in FLOAT, not by a formal partition. Verified across two
    # interpreters, one with PYTHONHASHSEED=1.
    ("nautilus", False): "746002a3808f5b69be929783721abb0b5f48c993d28ebda8671977903ca9b939",
    ("nautilus", True): "75be4093a3fd671c4477e709a7ab5ac116a0caf9a1a5e40a2874d648a494498b",
    # rosette_fractal: triangulated log-polar aloe whose sector count doubles
    # outward (the pole fix). The rings-per-doubling is DERIVED, m =
    # round(ln2/ln(1+2pi/N)), not the scheme's fixed 3 — a fixed m doubles the
    # cell aspect ratio every period (64:1 by the 8th doubling, ~5 of which a
    # 16K frame spans); the derived m holds it at 0.79-1.00 and reproduces
    # m=3 at N=24. Seams are _edge polylines addressed by (ring, vertex), so
    # both sides sample identically -> formally verified exact partition.
    # Verified across two interpreters, one with PYTHONHASHSEED=1.
    ("rosette_fractal", False): "b36ce7be050eb581a76222a560ebaa830d1903ff0799c10ad1a8d7dc519531e4",
    ("rosette_fractal", True): "e1eccedcd0073a91a72b731a9bc258f5b91ec04ef9b7d47e999c1727a482d27b",
    # E7 (2026-07-20). The Sierpinski family emits EVERY triangle/square as a
    # cell, gasket and hole alike — the fractal reads through photo SCALE
    # (holes become progressively larger single photos), not empty space.
    # T-junctions are inherent and intended: a hole is one cell facing
    # subdivided gasket neighbours, so coverage (min == 1.000, straight edges)
    # is the instrument, never a formal partition. sierpinski: depth 3 with an
    # S/2 brick stagger, verified to add no T-junctions beyond the inherent
    # ones (S/3 and S/5 do). sierpinski_d: checkerboard carrier (t+r)%2 on a
    # deliberately UNstaggered grid, big holes offset half a period per row.
    # carpet: depth 4, holes only from level 2 so the smallest is always 3x
    # the background cell; recursion pruned against the frame (42k -> 167
    # cells at 800x600). Pure integer/midpoint arithmetic, no RNG; verified
    # across two interpreters, one with PYTHONHASHSEED=1.
    ("sierpinski", False): "4ddb8ab3cd77a0256ed3ca44715e37286571b3b652b61af2070d8ca175b679f0",
    ("sierpinski", True): "6517aee3f9de729f2e90ed225463306cc1da116580a6d9e2feb6e647f09b4483",
    # S0 (2026-12-28): the last five registry shapes without a golden. They are
    # locked at their output of this date (no earlier baseline to match).
    # Verified across two interpreters with different PYTHONHASHSEED.
    ("brick_wall", False): "ae63b143bf6d92b370a28ac7356f6a6887027c218a3f7539ae86afeda9872972",
    ("brick_wall", True): "9827a3181e91d43cb67aab103770a2e350a0618a8bcfd88422bd5743799388db",
    ("hexagon", False): "16ec14172d30622b9936124f8c3370170b0a7e451a18a3881a321c434bd24082",
    ("hexagon", True): "9f84bcea51c78d50e48633c4775defe0b36bbeabcaaaee6e7d0c3543b91537e6",
    ("rectangle_3x1", False): "e656f91c8af32839410d92938aac9b32b6174acc3b2a2dafdd94c584a54ad9ab",
    ("rectangle_3x1", True): "88f4498a343560dd33b4fbbf5af2e84188ea55ed12f0ae3e0c97a4032172d1d8",
    ("romb", False): "293b158bc500dcf0e95cd81e0d31d4230d3ce94f3ac5d4f84e9659384d4a4b7e",
    ("romb", True): "07f8f2b95d84e1dd36a24f458ea7d50c22029d3796ddb11778664ce24bc72d05",
    ("triangle", False): "8d8380c88892c2e7b61338cdce1c241be9aa0843f4b15dc7a373d8b7783a5183",
    ("triangle", True): "72522cb63e1a54c9dfad3448a7c7cb00c2425547c83d2943b54d7d8e96135b34",
}


def _build_library(tmp_path, n=32):
    """Write n deterministic solid-colour PNG tiles; return (paths, features)."""
    e = SmartEngine(index_path="__none__.pkl")
    rng = np.random.default_rng(12345)
    paths, feats = [], []
    for i in range(n):
        col = tuple(int(v) for v in rng.integers(0, 256, size=3))
        p = tmp_path / f"tile_{i:03d}.png"
        Image.new("RGB", (120, 120), col).save(p)
        paths.append(str(p))
        feats.append(
            e._compute_sector_feature(Image.new("RGB", (120, 120), col), edge_aware=True)
        )
    return paths, np.array(feats, dtype=np.float32)


def _make_target(w=384, h=288):
    """Deterministic analytic RGB gradient (matches the golden-generation script)."""
    xs = np.linspace(0, 255, w, dtype=np.float32)
    ys = np.linspace(0, 255, h, dtype=np.float32)
    r = np.tile(xs, (h, 1))
    g = np.tile(ys[:, None], (1, w))
    b = r * 0.5 + g * 0.5
    arr = np.stack([r, g, b], axis=-1).astype(np.uint8)
    return Image.fromarray(arr, "RGB")


@pytest.fixture(scope="module")
def golden_engine(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("golden_lib")
    paths, feats = _build_library(tmp)
    e = SmartEngine(index_path="__none__.pkl")
    e.paths = paths
    e.features = feats
    # freq_tolerance_de is pinned to a literal rather than left to the engine
    # default on purpose: these hashes lock the *matcher*, so re-tuning the
    # shipped default must not silently invalidate the goldens (and a golden run
    # must not quietly start testing a different band than the one it locked).
    e.settings = {"allow_mirror": True, "edge_aware": False,
                  "freq_penalty": 30.0, "freq_tolerance_de": 2.0}
    return e


@pytest.mark.parametrize("shape,border", list(GOLDEN.keys()))
def test_render_matches_golden(golden_engine, shape, border):
    """_do_render output must be byte-for-byte identical to the locked golden."""
    # Isolate each render's neighbour cache so ordering can't leak between cases.
    golden_engine._neighbors_cache = {}
    golden_engine._neighbors_lock = threading.Lock()
    out = golden_engine._do_render(
        _make_target(), shape, tile_scale=0.5, border_mode=border
    )
    digest = hashlib.sha256(out.tobytes()).hexdigest()
    assert digest == GOLDEN[(shape, border)], (
        f"Render changed for shape={shape} border={border}: "
        f"got {digest}, expected {GOLDEN[(shape, border)]}"
    )
