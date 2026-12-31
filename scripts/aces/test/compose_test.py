#!/usr/bin/env python3
"""compose_test.py WORKDIR OUT.xcf: the `test` map's painting, from Cappy's own layers (a piece of its river valley, cropped whole pixels) and what is painted over them.

Layers are 512 px for 4056 units (7.92 units a pixel), as Cappy's are at 2048 for 16224. Everything but the heightmap and the river is cleared or added here;
the layers' names are Cappy's."""
import os, sys
import numpy as np
from scipy import ndimage as nd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import xcfio

D = os.path.expanduser("~/Coding/aces-sources/test/cappy-dump")
WORK = sys.argv[1]
OUT = sys.argv[2]
N = 512
SIZE = 4056.0
U = SIZE / N
R0, C0 = 768, 74
Z_LOW, Z_HIGH = 0.0, 800.0
os.makedirs(WORK, exist_ok=True)

ORDER = "bridges rails forest-aerodromes roads-aerodromes forest-orchards forest-copses forest-riverside forest-roadside forest-hedges forest roads city water-lakes water front heightmap-roads heightmap".split()
L = {name: xcfio.load(D, name, 2048)[R0:R0 + N, C0:C0 + N].copy() for name in ORDER}
rows, cols = np.mgrid[0:N, 0:N]


def world(c, r):
    return -SIZE / 2 + (c + 0.5) * U, SIZE / 2 - (r + 0.5) * U


def pix(x, y):
    return (x + SIZE / 2) / U - 0.5, (SIZE / 2 - y) / U - 0.5


def z_of(v):
    return v / 65535.0 * (Z_HIGH - Z_LOW) + Z_LOW


def v_of(z):
    return np.clip((z - Z_LOW) / (Z_HIGH - Z_LOW), 0, 1) * 65535.0


def paint(name, mask, alpha=65535, color=(65535, 65535, 65535)):
    layer = L[name]
    m = mask > 0
    for c in range(3):
        layer[..., c] = np.where(m, color[c], layer[..., c])
    layer[..., 3] = np.where(m, alpha, layer[..., 3])


def clear(name, mask=None):
    m = np.ones((N, N), bool) if mask is None else mask
    L[name][m] = 0


def line(p0, p1, width):
    """pixels within width/2 of the segment p0-p1 (pixels)"""
    (x0, y0), (x1, y1) = p0, p1
    dx, dy = x1 - x0, y1 - y0
    t = np.clip(((cols - x0) * dx + (rows - y0) * dy) / max(dx * dx + dy * dy, 1e-9), 0, 1)
    d = np.hypot(cols - (x0 + t * dx), rows - (y0 + t * dy))
    return d <= width / 2


def soft_line(p0, p1, width):
    """the coverage, 0 to 1, of the segment p0-p1 at `width` pixels: a half pixel of soft edge, as the roads that are painted by hand have"""
    (x0, y0), (x1, y1) = p0, p1
    dx, dy = x1 - x0, y1 - y0
    t = np.clip(((cols - x0) * dx + (rows - y0) * dy) / max(dx * dx + dy * dy, 1e-9), 0, 1)
    d = np.hypot(cols - (x0 + t * dx), rows - (y0 + t * dy))
    return np.clip(width / 2 + 0.75 - d, 0, 1)


def soft_polyline(points, width):
    cov = np.zeros((N, N))
    for a, b in zip(points[:-1], points[1:]):
        cov = np.maximum(cov, soft_line(a, b, width))
    return cov


def paint_soft(name, cov, color=(65535, 0, 0)):
    layer = L[name]
    a = np.round(cov * 65535).astype(np.int64)
    take = a > layer[..., 3]
    for c in range(3):
        layer[..., c] = np.where(take, color[c], layer[..., c])
    layer[..., 3] = np.maximum(layer[..., 3], a).astype(np.uint16)


def polyline(points, width):
    m = np.zeros((N, N), bool)
    for a, b in zip(points[:-1], points[1:]):
        m |= line(a, b, width)
    return m


height = L["heightmap"][..., 0].astype(np.float64)
# the relief of the piece is a third of Cappy's, about its lowest ground: banks and surfaces keep their order, so the river stays carved as it was
BASE = float(np.percentile(height, 2))
RELIEF = 0.40
height = BASE + (height - BASE) * RELIEF

# ---- the aerodromes: a flat of the field and a feather round it, west for team 1 and east for team 2
FIELD = (62, 34)                                    # half the box of an aerodrome, in pixels (737 x 369 units, a margin)
wet = (L["water"][..., 3] > 0) | (L["water-lakes"][..., 3] > 0)
away = nd.distance_transform_edt(~wet)


def best_site(c0, c1, r0, r1, margin=30):
    """the window of the field's size whose ground is the flattest, clear of the water by 30 pixels"""
    best = None
    for cy in range(max(r0, FIELD[1] + 2), min(r1, N - FIELD[1] - 2), 4):
        for cx in range(max(c0, FIELD[0] + 2), min(c1, N - FIELD[0] - 2), 4):
            win = height[cy - FIELD[1]:cy + FIELD[1] + 1, cx - FIELD[0]:cx + FIELD[0] + 1]
            if away[max(cy - FIELD[1] - margin, 0):cy + FIELD[1] + margin + 1, max(cx - FIELD[0] - margin, 0):cx + FIELD[0] + margin + 1].min() < margin:
                continue
            score = float(win.max() - win.min())
            if best is None or score < best[0]:
                best = (score, cx, cy)
    return best


west, east = best_site(0, 215, 300, N), best_site(350, 406, 150, 260, margin=12)
print("sites (score in z units)", west[0] / 65535 * 800, west[1:], east[0] / 65535 * 800, east[1:])
SITES = {"west": west[1:], "east": east[1:]}


def flat_at(site, level=None, feather=18):
    cx, cy = site
    inside = (np.abs(cols - cx) <= FIELD[0]) & (np.abs(rows - cy) <= FIELD[1])
    dist = nd.distance_transform_edt(~inside)
    w = np.clip(1.0 - dist / feather, 0, 1)
    w = w * w * (3 - 2 * w)
    if level is None:
        level = float(np.median(height[inside]))
    return w, level


global_levels = {}
for key, site in SITES.items():
    w, level = flat_at(site)
    height = height * (1 - w) + level * w
    global_levels[key] = z_of(level)

# ---- the ravine of the viaduct: north-south across a low plain, a road over it
RAV_C, RAV_R0, RAV_R1 = 175, 60, 205
ravine = np.exp(-((cols - RAV_C) / 7.0) ** 4) * np.clip(1 - np.abs(rows - (RAV_R0 + RAV_R1) / 2) / ((RAV_R1 - RAV_R0) / 2), 0, 1) ** 0.5
height = height - ravine * 50.0 / (Z_HIGH - Z_LOW) * 65535

# ---- one more pond, west of the front, on level ground: a flat bowl whose rim is the ground
POND = (95, 170, 6)   # pixel col, row, radius
pc, pr, prad = POND
disc = np.hypot(cols - pc, rows - pr) <= prad
ring = nd.binary_dilation(disc, iterations=3) & ~disc
level = float(height[ring].min())
height = np.where(disc, level, height)
# a gentle bank: the ground outside the disc is not below the surface
near = nd.binary_dilation(disc, iterations=3) & ~disc
height = np.where(near, np.maximum(height, level), height)
pond_depth = 8.0 / 32.4   # of water_depth
paint("water-lakes", disc, alpha=int(pond_depth * 65535), color=(0, 0, 65535))

# ---- the front: a band 300 m wide, north to south, through the middle
FRONT_C0, FRONT_C1 = 237, 275
paint("front", (cols >= FRONT_C0) & (cols <= FRONT_C1), color=(144 * 257, 94 * 257, 0))

# ---- what is cleared of Cappy's: its aerodromes' roads and trees, laid anew by `terrainfu aerodromes`
clear("roads-aerodromes")
clear("forest-aerodromes")
# nothing of Cappy's stands on the aerodromes' fields: no woods, hedges or roads on the flats
for key, site in SITES.items():
    cx, cy = site
    field = (np.abs(cols - cx) <= FIELD[0] + 4) & (np.abs(rows - cy) <= FIELD[1] + 4)
    for name in ("forest", "forest-hedges", "forest-copses", "forest-orchards", "forest-riverside", "forest-roadside", "roads", "rails"):
        clear(name, field)

# ---- the ravine is clear of woods and hedges, so that the viaduct is seen from far and flown under
ravine_box = (np.abs(cols - RAV_C) <= 28) & (rows >= RAV_R0 - 25) & (rows <= RAV_R1 + 10)
for name in ("forest", "forest-hedges", "forest-copses", "forest-orchards", "forest-riverside", "forest-roadside"):
    clear(name, ravine_box)

# ---- the second village's crossroads, west of the front; the first is Cappy's, NE
VW = (110, 105)
paint_soft("roads", soft_polyline([(VW[0] - 28, VW[1]), (VW[0] + 28, VW[1])], 1.8))
paint_soft("roads", soft_polyline([(VW[0], VW[1] - 24), (VW[0], VW[1] + 28)], 1.8))

CITY_R = 15
paint("city", np.hypot(cols - VW[0], rows - VW[1]) <= CITY_R, color=(65535, 65535, 0))

# ---- the viaduct: a deck across the ravine, 130 units, on the road below
sys.path.insert(0, os.path.expanduser("~/Coding/quetoo-paint/src/tools"))
from terrainfu import bridges as bridge_module
import json, tempfile
ax, ay = world(175, 135)
spec = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False)
json.dump({"bridges": [{"name": "viaduct", "kind": "road", "at": [round(ax, 1), round(ay, 1)], "heading": 0.0, "length": 130.0, "width": 6.0}]}, spec)
spec.close()
stroke = bridge_module.paint(bridge_module.read(spec.name), SIZE, N)
bl = L["bridges"]
bl[..., 3] = np.maximum(bl[..., 3], np.round(stroke * 65535).astype(np.uint16))
for c in range(3):
    bl[..., c] = np.where(stroke > 0, 65535, bl[..., c])
# ---- the viaduct's road across the ravine, joined to the village's
paint_soft("roads", soft_polyline([(VW[0] + 28, VW[1]), (140, 135), (175, 135), (225, 128)], 1.8))

# ---- the side road from the main road, over the fork's bridge and the front, to the west field
paint_soft("roads", soft_polyline([(436, 376), (420, 380), (400, 385), (360, 378), (330, 373), (317, 373), (250, 385), (150, 395), (60, 402), (44, 430)], 1.8))

# ---- a stretch of the river's south bank at 50 degrees, 300 m (38 pixels) long, for the bare rock: the ground rises 1.2 units for each unit across, to 80 units over the water
water_now = (L["water"][..., 3] > 0)
BANK_C0, BANK_C1 = 70, 108
for c in range(BANK_C0, BANK_C1):
    wr = np.nonzero(water_now[:, c])[0]
    if not len(wr):
        continue
    r_edge = wr.max()
    surface_v = height[r_edge, c]
    for k in range(1, 14):
        r = r_edge + k
        if r >= N:
            break
        target = surface_v + min(1.2 * k * U, 80.0) / (Z_HIGH - Z_LOW) * 65535
        w = min(1.0, (c - BANK_C0) / 5.0, (BANK_C1 - 1 - c) / 5.0)   # eased at the stretch's ends
        height[r, c] = max(height[r, c], surface_v + (target - surface_v) * w)

heights = np.clip(height, 0, 65535).astype(np.uint16)
H = L["heightmap"]
H[..., 0] = H[..., 1] = H[..., 2] = heights
H[..., 3] = 65535

for name in ORDER:
    xcfio.save(WORK, name, L[name])
xcfio.pack(list(reversed(list(reversed(ORDER)))), N, OUT, WORK)
import json as _json
_json.dump({"sites": {k: list(world(*v)) + [global_levels[k]] for k, v in SITES.items()}, "village_west": list(world(*VW)), "ravine": list(world(RAV_C, 135))}, open(os.path.join(WORK, "sites.json"), "w"))
print("flat levels", global_levels, "pond level", z_of(level))
