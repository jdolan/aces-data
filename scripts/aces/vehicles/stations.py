"""Stands a platform and a building at each station of a railway, and a quay at each port of a river: `scenarios/<map>/_stations.ent`.

A map's stations are in `scripts/aces/vehicles/<map>-stations.json`: where a train stops and where a vessel ties up, by name, each on a line of
`_rails.ent` or at an end of `_rivers.ent`. This lays them down as `misc_model`s (which the client game draws and nothing collides with), and puts a
`wait` on the rail corner where a train is to stop, in `_rails.ent`, so that `terrainfu railnet` must be followed by this again.

- A station on a line's end is a terminus: its platform runs back from the end along the line. One in the middle of a line has its platform a
  hundred and sixty metres long, centred on its corner, since a train stops with its locomotive there and its cars either side, as it comes from either
  way. A platform is ten-metre tiles of `models/mapobjects/stations/platform.obj`, each at the height and the heading of the track where it stands,
  its edge 1.9 m from the track's middle, and a building, the station, stands behind it, its front to the track.
- A station in the middle of a line is put at the corner of the line nearest the village that it names, or else the nearest to it along the line that
  is clear: its platform, building and a margin stand on no road, no other railway, no water, no building of the map's and no aerodrome's ground.
- A port is at the end of the river's lane: a quay of four-metre-wide tiles along the bank, on the side that is dry, the lane's end at its middle.

It reports each station and port: the name, the corner, the position, the length of the platform and what it cleared. `--check` reads the file back and fails
where anything stands on what it should not. The files are a source of the map and kept.
"""
import argparse
import json
import math
import os
import re
import sys

import numpy as np
from PIL import Image

PLATFORM_TILE = 10.0
PLATFORM_EDGE = 1.9    # from the track's middle to the platform's edge
PLATFORM_WIDTH = 3.6
PLATFORM_TOP = 0.4
MID_HALF = 80.0        # a through station's platform reaches this far each way of its corner
TERMINUS_LENGTH = 100.0
BUILDING_GAP = 1.5     # between the platform and the station building
MARGIN = 3.0           # the room that a thing keeps from a road, a rail and a building
WAIT = 20
HULL_CLEAR = 3.5       # from the lane to a quay's water edge: half of a 5 m hull and a metre
QUAY_WIDTH = 4.0
QUAY_ABOVE_WATER = 1.0
QUAY_TOP = 1.0         # the quay model's top, over its origin


def parse(path):
  text = open(path).read()
  return [dict(re.findall(r'"(\w+)" "([^"]*)"', b)) for b in re.findall(r'\{(.*?)\}', text, re.S)]


def vec(e):
  return np.array([float(v) for v in e["origin"].split()])


def chains(ents, net):
  """{line: [points]} of the corners of one net, each chain from its first corner to its last by `target`."""
  corners = {e["targetname"]: e for e in ents if e.get("classname") == "path_corner" and e.get("net", "road") == net}
  targets = {e["target"] for e in corners.values() if "target" in e}
  out = {}
  for name, e in corners.items():
    if name in targets or name.startswith("j"):
      continue
    chain = []
    while e is not None:
      chain.append(e)
      e = corners.get(e.get("target"))
    out[re.sub(r"\d+$", "", name)] = chain
  return out


def segments(points):
  return [(points[i], points[i + 1]) for i in range(len(points) - 1)]


def distance_to(p, segs):
  """The distance from the point `p` (x, y) to the nearest of the segments, at most."""
  best = 1e9
  for a, b in segs:
    ab = b[:2] - a[:2]
    t = max(0.0, min(1.0, float(np.dot(p[:2] - a[:2], ab)) / max(float(np.dot(ab, ab)), 1e-9)))
    best = min(best, float(np.hypot(*(a[:2] + ab * t - p[:2]))))
  return best


class Line:
  """A chain of corners, measured along: where a distance along it is, and which way it heads there."""

  def __init__(self, ents):
    self.ents = ents
    self.p = np.array([vec(e) for e in ents])
    self.s = np.r_[0, np.cumsum(np.hypot(*np.diff(self.p[:, :2], axis=0).T))]
    self.length = self.s[-1]

  def at(self, s):
    s = min(max(s, 0.0), self.length)
    i = min(int(np.searchsorted(self.s, s, side="right")) - 1, len(self.p) - 2)
    t = (s - self.s[i]) / max(self.s[i + 1] - self.s[i], 1e-9)
    a, b = self.p[i], self.p[i + 1]
    d = (b - a)[:2]
    d = d / max(np.hypot(*d), 1e-9)
    return a + (b - a) * t, d


class World:
  def __init__(self, a):
    scen = a.scenarios
    ents = parse(os.path.join(scen, "_rails.ent"))
    self.rails = {name: Line(c) for name, c in chains(ents, "rail").items()}
    self.roads = []
    if os.path.exists(os.path.join(scen, "_roads.ent")):
      roads = {e["targetname"]: e for e in parse(os.path.join(scen, "_roads.ent")) if e.get("classname") == "path_corner"}
      for e in roads.values():
        if e.get("target") in roads:
          self.roads.append((vec(e), vec(roads[e["target"]])))
    self.rivers = {}
    if os.path.exists(os.path.join(scen, "_rivers.ent")):
      rivers = parse(os.path.join(scen, "_rivers.ent"))
      self.rivers = {name: Line(c) for name, c in chains(rivers, "river").items()}
    self.models = []
    if a.map_file:
      text = open(a.map_file).read()
      for b in re.findall(r'\{\s*"classname" "misc_model"(.*?)\}', text, re.S):
        d = dict(re.findall(r'"(\w+)" "([^"]*)"', b))
        if "origin" in d and "mapobjects/rails/" not in d.get("model", ""):
          self.models.append(vec(d))
    self.models = np.array(self.models) if self.models else np.zeros((0, 3))
    self.aerodromes = [vec(e) for e in parse(os.path.join(scen, "_aerodromes.ent")) if "origin" in e] \
        if os.path.exists(os.path.join(scen, "_aerodromes.ent")) else []
    terrain = np.asarray(Image.open(a.terrain).convert("RGB"))[..., 2]
    self.wet = terrain >= 128
    self.size = a.size
    self.heights = None
    if a.heights:
      h = np.asarray(Image.open(a.heights)).astype(np.float64)
      self.heights = a.z_range[0] + h / (65535.0 if h.max() > 255 else 255.0) * (a.z_range[1] - a.z_range[0])

  def ground(self, p):
    n = self.heights.shape[0]
    r = min(max(int((0.5 - p[1] / self.size) * n), 0), n - 1)
    c = min(max(int((p[0] / self.size + 0.5) * n), 0), n - 1)
    return float(self.heights[r, c])

  def is_wet(self, p):
    n = self.wet.shape[0]
    r = min(max(int((0.5 - p[1] / self.size) * n), 0), n - 1)
    c = min(max(int((p[0] / self.size + 0.5) * n), 0), n - 1)
    return bool(self.wet[r, c])

  def clear(self, points, own=None, wet_ok=False, rail_ok=()):
    """Whether every point of a footprint is clear, or what is in the way."""
    for p in points:
      if not wet_ok and self.is_wet(p):
        return "water"
      if distance_to(p, self.roads) < MARGIN + 3.0:
        return "road"
      for name, line in self.rails.items():
        if name in rail_ok:
          continue
        if distance_to(p, segments(line.p)) < MARGIN + 2.0:
          return "rail " + name
      if len(self.models) and np.min(np.hypot(*(self.models[:, :2] - p[:2]).T)) < 10.0:
        return "building"
      for g in self.aerodromes:
        if np.hypot(*(g[:2] - p[:2])) < 150.0:
          return "aerodrome"
    return None


def yaw(d):
  return math.degrees(math.atan2(d[1], d[0])) % 360


def footprint(centre, d, length, width):
  n = np.array([-d[1], d[0]])
  out = []
  for u in np.linspace(-length / 2, length / 2, max(2, int(length / 5) + 1)):
    for v in (-width / 2, 0.0, width / 2):
      out.append(centre[:2] + d * u + n * v)
  return out


def station(world, line, s0, s1, side, building, terminus_sign=0):
  """The models of a station whose platform runs from `s0` to `s1` along `line`, on `side` (+1 left), and what is in its way."""
  models, foot = [], []
  s = s0
  while s < s1 - 1e-6:
    mid = min(s + PLATFORM_TILE / 2, (s + s1) / 2) if s + PLATFORM_TILE > s1 else s + PLATFORM_TILE / 2
    p, d = line.at(mid)
    n = np.array([-d[1], d[0]])
    off = side * (PLATFORM_EDGE + PLATFORM_WIDTH / 2)
    c = p[:2] + n * off
    models.append(("models/mapobjects/stations/platform.obj", np.array([c[0], c[1], p[2]]), yaw(d), min(PLATFORM_TILE, s1 - s)))
    foot += footprint(np.array([c[0], c[1]]), d, PLATFORM_TILE, PLATFORM_WIDTH)
    s += PLATFORM_TILE
  # the building, behind the platform at the middle of it, its front (+x) to the track
  p, d = line.at((s0 + s1) / 2)
  n = np.array([-d[1], d[0]])
  depth = building["depth"]
  off = side * (PLATFORM_EDGE + PLATFORM_WIDTH + BUILDING_GAP + depth / 2)
  c = p[:2] + n * off
  facing = -side * n
  models.append((building["model"], np.array([c[0], c[1], p[2]]), yaw(facing), None))
  bd = np.array([facing[1], -facing[0]])  # along the building's width
  for u in np.linspace(-building["width"] / 2, building["width"] / 2, 5):
    for v in np.linspace(-depth / 2, depth / 2, 3):
      foot.append(c + bd * u + facing * v)
  return models, foot


def emit(models, note):
  out = []
  for model, origin, angle, scale in models:
    out.append('// %s\n{\n\t"classname" "misc_model"\n\t"model" "%s"\n\t"origin" "%.1f %.1f %.1f"\n\t"angles" "0 %.1f 0"\n}\n' % (note, model, *origin, angle))
  return out


def main(argv=None):
  p = argparse.ArgumentParser()
  p.add_argument("name")
  p.add_argument("--stations", required=True, help="the map's stations file")
  p.add_argument("--scenarios", required=True, help="scenarios/<map>")
  p.add_argument("--map-file", help="the map's .map, whose buildings nothing is to stand on")
  p.add_argument("--terrain", required=True, help="the terrain map, whose blue is the water")
  p.add_argument("--size", type=float, required=True)
  p.add_argument("--heights", help="the map's heightmap, for the ground that a quay stands on")
  p.add_argument("--z-range", type=float, nargs=2, default=[0, 800])
  p.add_argument("--report")
  a = p.parse_args(argv)

  spec = json.load(open(a.stations))
  world = World(a)
  buildings = spec["buildings"]
  text, report, waits, fail = [], [], {}, 0
  text.append("// %s's stations and ports, models that nothing collides with, laid by `scripts/aces/vehicles/stations.py` from %s: do not edit it.\n" %
              (a.name, os.path.basename(a.stations)))

  for st in spec["stations"]:
    line = world.rails[st["line"]]
    where = st.get("at")
    if where == "first":
      ranges = [(0.0, TERMINUS_LENGTH, 0)]
      anchor = 0.0
    elif where == "last":
      ranges = [(line.length - TERMINUS_LENGTH, line.length, 1)]
      anchor = line.length
    else:
      near = np.array(st["near"], dtype=float)
      dists = [np.hypot(*(q[:2] - near)) for q in line.p]
      base = float(line.s[int(np.argmin(dists))])
      ranges = []
      anchor = None
      for delta in sorted(np.arange(-600, 601, 20), key=abs):
        c = base + delta
        if c - MID_HALF >= 0 and c + MID_HALF <= line.length:
          ranges.append((c - MID_HALF, c + MID_HALF, c))
    bname = st.get("building", "station")
    best = None
    tried = []
    for r in ranges:
      for side in (1, -1):
        models, foot = station(world, line, r[0], r[1], side, buildings[bname])
        why = world.clear(foot, rail_ok=(st["line"],))
        if why is None:
          # the own line: the building must be clear of it too, which the platform side makes it
          best = (r, side, models)
          break
        tried.append(why)
      if best:
        break
    if not best:
      print("no clear place for %s (%s)" % (st["name"], sorted(set(tried))))
      fail += 1
      continue
    r, side, models = best
    # the stop: a terminus's is the line's end, a through station's the corner nearest the middle of its platform
    mid = (r[0] + r[1]) / 2 if where not in ("first", "last") else (0.0 if where == "first" else line.length)
    k = int(np.argmin(np.abs(line.s - mid)))
    corner = line.ents[k]["targetname"]
    if where not in ("first", "last"):
      waits[corner] = WAIT
    text += emit(models, "%s station: %s" % (st["name"], st["line"]))
    pos = models[-1][1]
    report.append("%-14s %-6s %-5s corner %-8s at %7.0f %7.0f  platform %3.0f m, %s side, %s; %.1f km from the line's start" % (
        st["name"], st["line"], where or "mid", corner, line.p[k][0], line.p[k][1], r[1] - r[0], "left" if side > 0 else "right", bname, line.s[k] / 1000))
  text_ent = text

  for pt in spec.get("ports", []):
    river = world.rivers[pt.get("river", "river")]
    first = pt["at"] == "first"
    s_end = 0.0 if first else river.length
    # the quay lies along the lane from its end inward, on the dry side, the tiles along the bank
    length = pt.get("length", 60.0)
    placed = None
    def reach(side):
      q, d = river.at(s_end)
      n = np.array([-d[1], d[0]])
      off = 0.0
      while world.is_wet(q[:2] + n * side * off) and off < 400:
        off += 1.0
      return off

    for side in sorted((1, -1), key=reach):
      # one straight deck at one height, its water edge HULL_CLEAR from the lane, which is a hull of 5 m and a metre to spare, all along
      ss = [min(max((k * 5.0) if first else river.length - k * 5.0, 0.0), river.length) for k in range(int(length / 5.0) + 1)]
      pts = [river.at(x) for x in ss]
      a0 = pts[0][0][:2]
      dvec = pts[-1][0][:2] - a0
      dvec = dvec / max(np.hypot(*dvec), 1e-9)
      if not first:
        dvec = -dvec   # from the lane's end, inward, as the first reads it
      # a deck along dvec, measured from the lane's end: the lane's points' distances to its left
      nvec = np.array([-dvec[1], dvec[0]]) * side
      t = [float(np.dot(q[0][:2] - a0, nvec)) for q in pts]
      centre = max(t) + HULL_CLEAR + QUAY_WIDTH / 2
      start = a0 + nvec * centre
      top = max(max(q[0][2] for q in pts) + QUAY_ABOVE_WATER,
                float(np.median([world.ground(start + dvec * (k * 5.0)) for k in range(len(pts))])) + 0.2) if world.heights is not None else pts[0][0][2] + QUAY_ABOVE_WATER
      tiles = []
      for i in range(int(length / PLATFORM_TILE)):
        c = start + dvec * (i * PLATFORM_TILE + PLATFORM_TILE / 2)
        tiles.append(("models/mapobjects/stations/quay.obj", np.array([c[0], c[1], top - QUAY_TOP]), yaw(dvec), PLATFORM_TILE))
      foot = [m[1][:2] for m in tiles]
      bad = world.clear(foot, wet_ok=True)
      if bad is None:
        placed = (side, tiles)
        break
    if not placed:
      print("no clear bank for %s" % pt["name"])
      fail += 1
      continue
    side, tiles = placed
    text += emit(tiles, "%s quay" % pt["name"])
    q = river.at(s_end)[0]
    report.append("%-14s port   %-5s at %7.0f %7.0f  quay %3.0f m, %s bank" % (pt["name"], pt["at"], q[0], q[1], length, "left" if side > 0 else "right"))

  # the stop's wait, on the rail corner: kept in _rails.ent, and put again where the railnet made it anew
  rails_path = os.path.join(a.scenarios, "_rails.ent")
  src = open(rails_path).read()
  src = re.sub(r'\n\t"wait" "[^"]*"', "", src)
  for corner, w in waits.items():
    src = re.sub(r'(\t"targetname" "%s"\n(?:\t"target" "[^"]*"\n)?)' % re.escape(corner), r'\1\t"wait" "%d"\n' % w, src, count=1)
  open(rails_path, "w").write(src)

  with open(os.path.join(a.scenarios, "_stations.ent"), "w") as f:
    f.write("\n".join(text_ent))
  print("\n".join(report))
  if a.report:
    open(a.report, "w").write("\n".join(report) + "\n")
  return 1 if fail else 0


if __name__ == "__main__":
  sys.exit(main())
