"""Lays a vessel's lane along a map's river: the corners of `scenarios/<map>/_rivers.ent`, about 100 m apart, on the river's middle.

The water is the blue of the terrain map (`<map>-world-terrain.png`, over half is wet). The lane is the path of least cost from one end
to the other that keeps to the deepest of it, so that it follows the middle of a reach and cuts across a pool, and is then smoothed and
laid down every `--spacing` metres. It reports the river's width along it, and where a vessel of the given length would not fit.

  rivernet.py cappy --terrain cappy-world-terrain.png --size 16224 --z-range 0 800 --heights cappy-world-heightmap.png \
      --from -8112 --to 8112 --ent target/aces/scenarios/cappy/_rivers.ent
"""
import argparse
import math
import sys

import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from skimage.graph import route_through_array

Image.MAX_IMAGE_PIXELS = None


def main(argv=None):
  p = argparse.ArgumentParser()
  p.add_argument("name")
  p.add_argument("--terrain", required=True)
  p.add_argument("--heights")
  p.add_argument("--size", type=float, required=True)
  p.add_argument("--z-range", type=float, nargs=2, default=[0, 800])
  p.add_argument("--start", type=float, nargs=2, required=True, help="x y near the lane's first end")
  p.add_argument("--end", type=float, nargs=2, required=True, help="x y near the lane's last end")
  p.add_argument("--via", type=float, nargs=2, action="append", default=[], help="x y the lane passes near")
  p.add_argument("--prefix", default="river")
  p.add_argument("--spacing", type=float, default=100.0)
  p.add_argument("--smooth", type=float, default=80.0, help="metres, Gaussian sigma of the lane's smoothing")
  p.add_argument("--ent")
  p.add_argument("--picture")
  p.add_argument("--trim", type=float, default=0.0, help="metres cut from each end, so that a quay stands inside the map")
  p.add_argument("--from", dest="cut_from", type=float, nargs=2, help="x y: the lane begins at the point of it nearest here")
  p.add_argument("--to", dest="cut_to", type=float, nargs=2, help="x y: the lane ends at the point of it nearest here")
  p.add_argument("--bank", type=float, default=7.0, help="metres from its quay's bank that the lane's ends come, by easing to it over the last 150 m")
  p.add_argument("--vessel", type=float, default=38.0)
  a = p.parse_args(argv)

  blue = np.asarray(Image.open(a.terrain).convert("RGB"))[..., 2]
  n = blue.shape[0]
  k = 2 if n > 4096 else 1
  if k > 1:
    blue = blue.reshape(n // k, k, n // k, k).mean(axis=(1, 3))
  n //= k
  u = a.size / n
  wet = blue >= 128
  depth = ndi.distance_transform_edt(wet)

  def px(x, y):
    return (min(max(int(round((0.5 - y / a.size) * n - .5)), 0), n - 1), min(max(int(round((x / a.size + 0.5) * n - .5)), 0), n - 1))

  def world(r, c):
    return ((c + .5) / n - .5) * a.size, (0.5 - (r + .5) / n) * a.size

  def snap(x, y):
    r, c = px(x, y)
    lab, _ = ndi.label(wet)
    dr, dc = ndi.distance_transform_edt(~wet, return_indices=True)[1]
    rr, cc = dr[r, c], dc[r, c]
    return int(rr), int(cc)

  # dry ground costs a great deal but is not a wall, so that a stream that is a pixel short of joining is crossed and reported
  cost = np.where(wet, 1.0 / (depth + 0.3) ** 2 + 0.02, 400.0)
  stops = [snap(*a.start)] + [snap(*v) for v in a.via] + [snap(*a.end)]
  path = []
  for s, e in zip(stops, stops[1:]):
    seg, _ = route_through_array(cost, s, e, fully_connected=True, geometric=True)
    path += seg if not path else seg[1:]
  pts = np.array([world(r, c) for r, c in path])
  # smooth along the path, then lay at spacing
  d = np.r_[0, np.cumsum(np.hypot(*np.diff(pts, axis=0).T))]
  grid = np.arange(0, d[-1], 4.0)
  xs, ys = np.interp(grid, d, pts[:, 0]), np.interp(grid, d, pts[:, 1])
  sg = a.smooth / 4.0
  xs, ys = ndi.gaussian_filter1d(xs, sg, mode="nearest"), ndi.gaussian_filter1d(ys, sg, mode="nearest")
  # the ends are held where they began
  xs[0], ys[0] = pts[0]; xs[-1], ys[-1] = pts[-1]
  d = np.r_[0, np.cumsum(np.hypot(np.diff(xs), np.diff(ys)))]
  if a.trim:
    keep = (d >= a.trim) & (d <= d[-1] - a.trim)
    xs, ys = xs[keep], ys[keep]
    d = np.r_[0, np.cumsum(np.hypot(np.diff(xs), np.diff(ys)))]
  def nearest(x, y):
    return int(np.argmin(np.hypot(xs - x, ys - y)))

  if a.cut_from or a.cut_to:
    i0 = nearest(*a.cut_from) if a.cut_from else 0
    i1 = nearest(*a.cut_to) if a.cut_to else len(xs) - 1
    xs, ys = xs[i0:i1 + 1], ys[i0:i1 + 1]
    d = np.r_[0, np.cumsum(np.hypot(np.diff(xs), np.diff(ys)))]

  # the ends come to the bank: the lane eases over its last 150 m toward the nearer bank, to a few metres from it, where its quay stands
  tx, ty = np.gradient(xs), np.gradient(ys)
  tl = np.hypot(tx, ty)
  nx, ny = -ty / tl, tx / tl

  def bank(i):
    best = (1e9, 1)
    for side in (1, -1):
      off = 0.0
      while off < 400 and wet[min(max(int((0.5 - (ys[i] + ny[i] * side * off) / a.size) * n), 0), n - 1),
                              min(max(int(((xs[i] + nx[i] * side * off) / a.size + 0.5) * n), 0), n - 1)]:
        off += 1.0
      best = min(best, (off, side))
    return best

  if a.cut_from or a.cut_to or a.trim:
    for end in (0, -1):
      reach, side = bank(0 if end == 0 else len(xs) - 1)
      shift = max(0.0, reach - a.bank)
      if not shift:
        continue
      rng = range(len(xs)) if end == 0 else range(len(xs) - 1, -1, -1)
      for k, i in enumerate(rng):
        dist = d[i] if end == 0 else d[-1] - d[i]
        if dist > 150:
          break
        w = shift * 0.5 * (1 + math.cos(math.pi * dist / 150))
        xs[i] += nx[i] * side * w
        ys[i] += ny[i] * side * w
    d = np.r_[0, np.cumsum(np.hypot(np.diff(xs), np.diff(ys)))]
  m = max(2, int(round(d[-1] / a.spacing)))
  t = np.linspace(0, d[-1], m + 1)
  cx, cy = np.interp(t, d, xs), np.interp(t, d, ys)

  hz = None
  if a.heights:
    h = np.asarray(Image.open(a.heights)).astype(np.float64)
    hz = h

  out, dry, narrow = [], 0, []
  for i, (x, y) in enumerate(zip(cx, cy)):
    r, c = px(x, y)
    r, c = min(max(r, 0), n - 1), min(max(c, 0), n - 1)
    if not wet[r, c]:
      dry += 1
    width = 2 * depth[r, c] * u
    if width < a.vessel / 4:
      narrow.append((i, round(x), round(y), round(width, 1)))
    z = 0.0
    if hz is not None:
      hn = hz.shape[0]
      rr, cc = int((0.5 - y / a.size) * hn), int((x / a.size + 0.5) * hn)
      hi = 65535.0 if hz.max() > 255 else 255.0
      z = a.z_range[0] + hz[min(rr, hn - 1), min(cc, hn - 1)] / hi * (a.z_range[1] - a.z_range[0])
    out.append((x, y, z, width))
  print("%s: %.2f km, %d corners, %d off the water, width min %.1f median %.1f max %.1f m" % (
      a.name, d[-1] / 1000, len(out), dry, min(o[3] for o in out), float(np.median([o[3] for o in out])), max(o[3] for o in out)))
  print("narrower than a quarter of the vessel (%d): %s" % (len(narrow), narrow[:40]))
  if a.ent:
    with open(a.ent, "w") as f:
      f.write("// %s's river lane, one chain of path_corner for the vessels that run on it: from its first end to its last, which a tow runs both ways.\n"
              "// Made by `scripts/aces/vehicles/rivernet.py`: do not edit it. Corners stand about %g m apart, on the middle of the water.\n\n" % (a.name, a.spacing))
      for i, (x, y, z, w) in enumerate(out):
        f.write('{\n\t"classname" "path_corner"\n\t"targetname" "%s%d"\n' % (a.prefix, i + 1))
        if i + 1 < len(out):
          f.write('\t"target" "%s%d"\n' % (a.prefix, i + 2))
        f.write('\t"net" "river"\n\t"origin" "%.1f %.1f %.1f"\n}\n\n' % (x, y, z))
  if a.picture:
    im = Image.fromarray(np.where(wet, 90, 0).astype(np.uint8)).convert("RGB")
    arr = np.asarray(im).copy()
    for x, y, _, _ in out:
      r, c = px(x, y)
      arr[max(r - 1, 0):r + 2, max(c - 1, 0):c + 2] = (255, 0, 0)
    Image.fromarray(arr).save(a.picture)


if __name__ == "__main__":
  sys.exit(main())
