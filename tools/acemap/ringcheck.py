"""The check that no water is painted in a map's border without real water over it.

The ring (the border) is ground of brushes under a painted texture, and its rivers, lakes and sea are water brushes of the map's own material, at their levels. The painter also
paints the ring's water blue in the world terrain map, so that the bed shows the colour of the water over it. Where that blue has no water brush over it, the ground stands
over the box's top or there is no box, and the player sees a flat painted strip, of another colour, where a real river runs inside the map. This finds those places: the
painted water (the world terrain map's blue, outside the map's square) that the ground's top stands over, or that no water box's top reaches.

    python3 ringcheck.py MAP.map WORLD-TERRAIN.png --map NAME --size UNITS --ring-size UNITS [--water TEXTURE] [--allow HECTARES] [--picture OUT.png]

Exits 1 if more than `--allow` hectares (default 20) are so painted, or any one stretch of more than a fifth of it, and lists the largest."""
import argparse
import re
import sys

import numpy as np
from PIL import Image
from scipy import ndimage

Image.MAX_IMAGE_PIXELS = None
BEACH = 0.6   # the ground may stand this far above the water at its edge: the beach that the rings' banks end in
FACE = re.compile(r"\( (-?[\d.]+) (-?[\d.]+) (-?[\d.]+) \) \( (-?[\d.]+) (-?[\d.]+) (-?[\d.]+) \) \( (-?[\d.]+) (-?[\d.]+) (-?[\d.]+) \) (\S+) ")
CORNER = re.compile(r"\( (-?[\d.]+) (-?[\d.]+) (-?[\d.]+) \)")


def rasterize(arr, tri, half, unit):
    """Lays the highest z of the triangle `tri` (three (x, y, z)) into `arr`, a square of texels `unit` units across, rows from the north."""
    n = arr.shape[0]
    (ax, ay, az), (bx, by, bz), (cx, cy, cz) = tri
    c0, c1 = max(int((min(ax, bx, cx) + half) / unit), 0), min(int((max(ax, bx, cx) + half) / unit) + 1, n)
    r0, r1 = max(int((half - max(ay, by, cy)) / unit), 0), min(int((half - min(ay, by, cy)) / unit) + 1, n)
    d = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
    if c1 <= c0 or r1 <= r0 or abs(d) < 1e-9:
        return
    gx, gy = np.meshgrid((np.arange(c0, c1) + 0.5) * unit - half, half - (np.arange(r0, r1) + 0.5) * unit)
    u = ((by - cy) * (gx - cx) + (cx - bx) * (gy - cy)) / d
    v = ((cy - ay) * (gx - cx) + (ax - cx) * (gy - cy)) / d
    inside = (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6)
    z = u * az + v * bz + (1 - u - v) * cz
    block = arr[r0:r1, c0:c1]
    block[inside] = np.maximum(block[inside], z[inside])


def check(map_path, terrain_path, name, size, ring_size, water="aces/water", picture=None):
    """(total hectares, [(hectares, x0, x1, y0, y1), ...] largest first) of the border's painted water with no water over it."""
    with Image.open(terrain_path) as image:
        blue = np.asarray(image.convert("RGB"))[..., 2] > 128
    n = blue.shape[0]
    half = ring_size / 2.0
    unit = ring_size / n
    ground = np.full((n, n), -1e9)
    top = np.full((n, n), -1e9)
    text = open(map_path, errors="replace").read()
    for brush in re.findall(r"// brush \d+\n\{\n(.*?)\n\}", text, re.S):
        if water in brush:
            corners = [tuple(map(float, c)) for c in CORNER.findall(brush)]
            x0, x1 = min(c[0] for c in corners), max(c[0] for c in corners)
            y0, y1 = min(c[1] for c in corners), max(c[1] for c in corners)
            if max(abs(x0), abs(x1), abs(y0), abs(y1)) <= size / 2 + 0.01:
                continue  # the map's own
        for m in FACE.finditer(brush):
            v = [float(x) for x in m.groups()[:9]]
            a, b, c = v[0:3], v[3:6], v[6:9]
            tex = m.group(10)
            if tex == name + "/ring":
                rasterize(ground, (a, b, c), half, unit)
            elif tex == water and abs(a[2] - b[2]) < 1e-6 and abs(a[2] - c[2]) < 1e-6 and a[2] > -90:
                z = a[2]   # the top face of a box: three of its four corners are given
                rasterize(top, ((x0, y0, z), (x1, y0, z), (x1, y1, z)), half, unit)
                rasterize(top, ((x0, y0, z), (x1, y1, z), (x0, y1, z)), half, unit)
    axis = (np.arange(n) + 0.5) * unit - half
    gx, gy = np.meshgrid(axis, axis[::-1])
    border = (np.abs(gx) > size / 2) | (np.abs(gy) > size / 2)
    bad = blue & border & ((top < -1e8) | (ground > top + BEACH))
    hectare = unit * unit / 1e4
    labels, count = ndimage.label(ndimage.binary_dilation(bad, iterations=2))
    found = []
    for k in range(1, count + 1):
        ys, xs = np.nonzero((labels == k) & bad)
        if len(xs):
            found.append((len(xs) * hectare, gx[0, xs.min()], gx[0, xs.max()], gy[ys.max(), 0], gy[ys.min(), 0]))
    found.sort(reverse=True)
    if picture:
        Image.fromarray(np.stack([bad * 255, (top > -1e8) * 100, blue * 80], -1).astype(np.uint8)).resize((2048, 2048), Image.NEAREST).save(picture)
    return bad.sum() * hectare, found


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("map_path")
    p.add_argument("terrain")
    p.add_argument("--map", required=True, help="the map's name, for its ring texture name/ring")
    p.add_argument("--size", type=float, required=True)
    p.add_argument("--ring-size", type=float, default=64000.0)
    p.add_argument("--water", default="aces/water")
    p.add_argument("--allow", type=float, default=20.0, help="the hectares of such water that pass (default %(default)s)")
    p.add_argument("--picture")
    a = p.parse_args(argv)
    total, found = check(a.map_path, a.terrain, a.map, a.size, a.ring_size, a.water, a.picture)
    print("ringcheck: %.0f ha of painted water in the border with no water over it" % total)
    for ha, x0, x1, y0, y1 in found[:12]:
        print("  %5.0f ha  x %d .. %d  y %d .. %d" % (ha, x0, x1, y0, y1))
    if total > a.allow or (found and found[0][0] > max(a.allow / 5.0, 1.0)):
        print("ringcheck: FAILS: no water may be painted in a border without a water brush over it (allowed %.0f ha)" % a.allow)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
