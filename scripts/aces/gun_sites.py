#!/usr/bin/env python3
"""Stands cappy's artillery and anti-aircraft guns beside its roads, each at a gun site that shows from the air.

    gun_sites.py [--tools DIR] [--dry-run]

A gun stood in the middle of a field is all but lost from the air: a few pixels of olive among the crops. A real
position was found by what its crew did to the ground about it, and by the roads its ammunition came up, so each
site here is beside a road, and the ground is painted with a clearing of trampled earth about its pieces, a track
from it to the road, their pits and the blast before them (terrainfu ground --sites, through the Makefile and
cappy_front.sh).

SITES below lists the map's sites: each battery's and each anti-aircraft gun's, by the point it is wanted near, and
the places its guns stood at before, by which the scenarios' entities are found. For each, the level ground nearest
that point is found that is clear of woods, rivers, roads, villages, aerodromes, no man's land and the other sites,
with a road SETBACK from it, and for a battery, from which each of its pieces reaches all its targets, within 25
degrees of the way it faces, over the ground between, as the game flies its shells. Then:

- src/aces/maps/cappy-sites.txt is written, X Y ANGLE GUNS to a line, which terrainfu paints the sites by, and
  sceneryfu keeps its buildings off; and
- every scenario in target/aces/scenarios/cappy that stands a func_artillery or func_flak at a site's old place
  stands it at the site, a battery's pieces SPACING apart across the way they face, which they face. Each keeps its
  team, its name, its model and its targets; the machine gun nests stay where they are.

It reads the source terrain map, heightmap and front mask in src/aces/maps, and the tools in quetoo's src/tools
(--tools, or ../quetoo/src/tools beside this repository). Run it with the quetoo tools' Python, after the roads, and
then make the map and run cappy_front.sh:

    ../quetoo/src/tools/.venv/bin/python3 -I scripts/aces/gun_sites.py
"""

import argparse
import functools
import math
import os
import re
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
MAPS = os.path.join(ROOT, "src", "aces", "maps")
SCENARIOS = os.path.join(ROOT, "target", "aces", "scenarios", "cappy")
SIZE = 16224.0
HALF = SIZE / 2
Z_RANGE = (0.0, 800.0)

# the aerodromes' fields, which the sites keep clear of by AERODROME
FIELDS = ((-6821.5, 3318.5), (6637.1, 1290.5))

# what each site keeps from: a road's middle, near and far, so that its track runs some 15 to 40 m to it; a village's
# middle; the meeting of two roads; an aerodrome's field; another site; and a river's or a wood's edge
SETBACK = (34.0, 60.0)
VILLAGE = 320.0
JUNCTION = 120.0
AERODROME = 450.0
APART = 150.0
WATER = 30.0
WOOD = 25.0

# the steepest the ground may be across a site, in degrees, which a valley's floor wants, and how far from its wanted
# point one is looked for; of the sites that may stand, the one taken is the nearest it, a degree of slope above
# LEVEL counting as SLOPE_COST metres further
STEEPEST = 8.0
LEVEL = 2.0
SLOPE_COST = 60.0
SEARCH = 700.0

# each piece's muzzle velocity in m/s, drag, greatest elevation and muzzle height, as g_aces_flight.c has them, and how
# far short of a target its round may strike the ground before the game warns
PIECES = {
  "light-gun": (492.0, 1.605e-4, 16.0, 1.47, 1),
  "field-howitzer": (308.0, 7.952e-5, 45.0, 1.96, 5),
  "heavy-howitzer": (430.0, 9.451e-5, 45.0, 1.95, 5),
}
CREST = 100.0
FACING = 25.0

# the sites: a name, the team, how many guns, the point wanted, and the places its guns stood before. A battery's
# pieces face its targets; an anti-aircraft gun faces the enemy until it turns to an aircraft. The batteries stand
# some 4.5 km from the trench they shell, and the anti-aircraft guns behind the balloons they guard, or beside the
# roads past the aerodromes
SITES = (
  ("Chuignes battery", 1, 2, (-4100, 2850), ((-3600, 2990), (-3600, 3010))),
  ("Suzanne howitzers", 1, 2, (-4100, -3450), ((-4000, -3510), (-4000, -3490))),
  ("the Entente's southern balloon's gun", 1, 1, (-4400, -2050), ((-4890, -2290),)),
  ("the Entente's middle balloon's gun", 1, 1, (-4250, 600), ((-4000, 700),)),
  ("the Entente's northern balloon's gun", 1, 1, (-3300, 2400), ((-3260, 2960),)),
  ("Bertangles' first gun", 1, 1, (-6400, 2550), ((-6500, 2600),)),
  ("Bertangles' second gun", 1, 1, (-7300, 2650), ((-6890, 3960),)),
  ("Dompierre battery", 2, 2, (4400, 2050), ((5200, 1390), (5200, 1410))),
  ("Herbecourt howitzers", 2, 2, (4300, -4950), ((4600, -3810), (4600, -3790))),
  ("the Central Powers' southern balloon's gun", 2, 1, (5300, -2700), ((4900, -2600),)),
  ("the Central Powers' middle balloon's gun", 2, 1, (3700, 650), ((3690, -120),)),
  ("the Central Powers' northern balloon's gun", 2, 1, (3300, 3100), ((3210, 2910),)),
  ("Cappy's first gun", 2, 1, (5800, 1050), ((6500, 1950),)),
  ("Cappy's second gun", 2, 1, (6900, 350), ((6810, 690),)),
)


def read_entities(path):
  """The scenario's entities, each as its keys and the span of its block in the text."""
  text = open(path).read()
  out = []
  for m in re.finditer(r"\{([^{}]*)\}", text):
    keys = dict(re.findall(r'"([^"]+)"\s+"([^"]*)"', m.group(1)))
    if keys:
      out.append((keys, m.span(1)))
  return text, out


def set_key(block, key, value):
  """The block with its key's value set, in place, as the block wrote it."""
  new, n = re.subn(r'("%s"\s+")[^"]*(")' % re.escape(key), lambda m: m.group(1) + value + m.group(2), block, count=1)
  if not n:
    raise ValueError(f"no {key} in {block!r}")
  return new


def fly(velocity, drag, elevation, height, dt=0.01):
  """The path of a shell from a muzzle `height` above the ground, as Pm_ProjectileMove flies it: its distance along
  the ground and its height at each step, until it falls back to the ground's level or two minutes pass."""
  p = math.radians(elevation)
  s, z, vs, vz, t = 0.0, height, velocity * math.cos(p), velocity * math.sin(p), 0.0
  path = [(s, z)]
  while t < 120.0:
    k = 1.0 / (1.0 + drag * math.hypot(vs, vz) * dt)
    vs, vz = vs * k, vz * k - 10.0 * dt
    s, z, t = s + vs * dt, z + vz * dt, t + dt
    path.append((s, z))
    if z <= 0 and vz < 0:
      break
  return path


def shell_range(velocity, drag, elevation, height):
  """How far a shell flies to the ground `height` below its muzzle, as Pm_ShellRange reckons it; -1 if it does not
  rise above it and come down to it."""
  path = fly(velocity, drag, elevation, height)
  (s0, z0), (s1, z1) = path[-2], path[-1]
  if z1 > 0 or max(z for _, z in path) <= 0:
    return -1.0
  return s0 + z0 / (z0 - z1) * (s1 - s0)


def peak(velocity, drag, limit, height):
  """The elevation, to `limit`, at which a shell reaches farthest, and that range, as Pm_ShellPeak finds them."""
  step = 2.5
  coarse = [min(-5.0 + k * step, limit) for k in range(int((limit + 5.0) / step) + 2)]
  farthest, best = max((shell_range(velocity, drag, e, height), e) for e in coarse)
  a, b = max(best - step, -5.0), min(best + step, limit)
  ratio = 0.618034
  c, d = b - ratio * (b - a), a + ratio * (b - a)
  rc, rd = shell_range(velocity, drag, c, height), shell_range(velocity, drag, d, height)
  for _ in range(12):
    if rc > rd:
      b, d, rd = d, c, rc
      c = b - ratio * (b - a)
      rc = shell_range(velocity, drag, c, height)
    else:
      a, c, rc = c, d, rd
      d = a + ratio * (b - a)
      rd = shell_range(velocity, drag, d, height)
  found = 0.5 * (a + b)
  r = shell_range(velocity, drag, found, height)
  return (found, r) if r >= farthest else (best, farthest)


def firing(piece, distance, height):
  """The firing data of `firing_`, to the nearest 5 m and 1 m, which is as near as a site needs it."""
  return firing_(piece, round(distance / 5.0) * 5.0, float(round(height)))


@functools.lru_cache(maxsize=None)
def firing_(piece, distance, height):
  """The muzzle velocity and elevation by which a piece reaches a target `distance` off and `height` below it, as
  Pm_FiringData finds them, or None if it can not: a gun's low arc at its full charge, a howitzer's least charge that
  reaches, at its high arc where its barrel elevates to it."""
  velocity, drag, limit, _, charges = PIECES[piece]
  for charge in range(1, charges + 1):
    v = velocity * (0.5 + 0.5 * (charge - 1) / (charges - 1)) if charges > 1 else velocity
    top, farthest = peak(v, drag, limit, height)
    if farthest < distance:
      continue
    if charges > 1 and top < limit and shell_range(v, drag, limit, height) <= distance:
      lo, hi, rising = top, limit, False
    elif shell_range(v, drag, -5.0, height) >= distance:
      return v, -5.0
    else:
      lo, hi, rising = -5.0, top, True
    for _ in range(18):
      mid = 0.5 * (lo + hi)
      if (shell_range(v, drag, mid, height) < distance) == rising:
        lo = mid
      else:
        hi = mid
    return v, 0.5 * (lo + hi)
  return None


class Land:
  """The ground, its roads, woods and rivers, the front, the villages, and the slope, as the sites need them."""

  def __init__(self, tools):
    import numpy as np
    from PIL import Image
    from scipy.ndimage import distance_transform_edt, map_coordinates
    sys.path.insert(0, tools)
    import sceneryfu
    from terrainfu.terrainmap import load_heights
    self.np, self.map_coordinates = np, map_coordinates
    self.terrain = np.asarray(Image.open(os.path.join(MAPS, "cappy-terrain.png")).convert("RGB"), dtype=np.float64) / 255
    self.front = np.asarray(Image.open(os.path.join(MAPS, "cappy-front.png")).convert("L"), dtype=np.float64) / 255
    self.heights = Z_RANGE[0] + (Z_RANGE[1] - Z_RANGE[0]) * load_heights(os.path.join(MAPS, "cappy-heightmap.png"))
    n = self.terrain.shape[0]
    self.px = SIZE / (n - 1)
    red, green, blue = self.terrain[..., 0], self.terrain[..., 1], self.terrain[..., 2]
    self.road = distance_transform_edt(red < 0.5) * self.px
    self.wood = distance_transform_edt(green < 0.5) * self.px
    self.water = distance_transform_edt(blue < 0.25) * self.px
    self.lone = green
    places = sceneryfu.TerrainMap(self.terrain, (-HALF, -HALF, HALF, HALF))
    self.villages = places.villages(220.0)
    self.junctions = places.junctions

  def sample(self, image, x, y, order=1):
    """An image over the terrain's extent, its corner pixels' centres on the terrain's corners, at points."""
    np = self.np
    n = image.shape[0]
    c = (np.asarray(x, dtype=float) + HALF) / SIZE * (n - 1)
    r = (HALF - np.asarray(y, dtype=float)) / SIZE * (n - 1)
    return self.map_coordinates(image, [np.atleast_1d(r), np.atleast_1d(c)], order=order, mode="nearest")

  def z(self, x, y):
    return self.sample(self.heights, x, y)

  def clear(self, x, y, angle, guns, others):
    """Why a site centred at (x, y) may not stand there, or None if it may; and the slope across it, in degrees."""
    np = self.np
    from terrainfu.sites import CORNER, DEPTH, SIDE, SPACING
    if any(math.hypot(x - ox, y - oy) < APART for ox, oy in others):
      return "near another site", 0.0
    if any(math.hypot(x - vx, y - vy) < VILLAGE for vx, vy in self.villages):
      return "in a village", 0.0
    if any(math.hypot(x - jx, y - jy) < JUNCTION for jx, jy in self.junctions):
      return "at a junction", 0.0
    if any(math.hypot(x - fx, y - fy) < AERODROME for fx, fy in FIELDS):
      return "on an aerodrome", 0.0
    road = float(self.sample(self.road, x, y)[0])
    if not SETBACK[0] <= road <= SETBACK[1]:
      return "not beside a road", 0.0
    # the clearing's footprint, with a margin, and its corners for the slope
    a = math.radians(angle)
    fx, fy, half = math.cos(a), math.sin(a), (guns - 1) * SPACING / 2 + SIDE
    us, vs = np.meshgrid(np.linspace(-DEPTH, DEPTH, 7), np.linspace(-half, half, 9))
    px, py = x + us * fx - vs * fy, y + us * fy + vs * fx
    if self.sample(self.road, px.ravel(), py.ravel()).min() < 12.0:
      return "on the road", 0.0
    if self.sample(self.water, px.ravel(), py.ravel()).min() < WATER:
      return "by a river", 0.0
    if self.sample(self.wood, px.ravel(), py.ravel()).min() < WOOD:
      return "in a wood", 0.0
    if self.sample(self.front, px.ravel(), py.ravel()).max() > 0.02:
      return "in no man's land", 0.0
    zs = self.z(px.ravel(), py.ravel())
    slope = math.degrees(math.atan((zs.max() - zs.min()) / (2 * math.hypot(DEPTH, half))))
    if slope > STEEPEST:
      return "not level", slope
    return None, slope

  def reaches(self, piece, x, y, angle, targets):
    """Why a piece at (x, y), facing `angle`, can not shell every one of its targets, or None if it can."""
    velocity, drag, _, muzzle, _ = PIECES[piece]
    z0 = float(self.z(x, y)[0]) + muzzle
    for tx, ty in targets:
      distance = math.hypot(tx - x, ty - y)
      bearing = math.degrees(math.atan2(ty - y, tx - x))
      if abs((bearing - angle + 540) % 360 - 180) > FACING:
        return "faces away from a target"
      tz = float(self.z(tx, ty)[0])
      fire = firing(piece, distance * 1.03, z0 - tz)
      if not fire:
        return f"can not reach a target {distance:.0f} m off"
      v, elevation = fire
      # fly it over the ground between, and see whether it strikes it short of the target
      np = self.np
      path = np.array([p for p in fly(v, drag, elevation, z0) if 50.0 < p[0] < distance - CREST])
      if len(path):
        ux, uy = (tx - x) / distance, (ty - y) / distance
        ground = self.z(x + ux * path[:, 0], y + uy * path[:, 0])
        under = np.nonzero(path[:, 1] + 0.0 < ground)[0]
        if len(under):
          return f"strikes the ground {distance - path[under[0], 0]:.0f} m short of a target"
    return None


def targets_of(entities, keys):
  """The points of the target chain a func_artillery shells, from its target on, as the game finds them."""
  named = {k.get("targetname"): k for k, _ in entities}
  first = named.get(keys.get("target"))
  if not first:
    return []
  team = first.get("team")
  chain = [k for k, _ in entities if team and k.get("team") == team and k.get("classname") == "info_notnull"]
  chain = chain or [first]
  return [tuple(float(v) for v in k["origin"].split()[:2]) for k in chain]


def facing(x, y, targets):
  """The bearing, in whole degrees, of the middle of the targets from a point."""
  mx, my = sum(t[0] for t in targets) / len(targets), sum(t[1] for t in targets) / len(targets)
  return round(math.degrees(math.atan2(my - y, mx - x))) % 360


def find(land, name, team, guns, want, pieces, targets, taken):
  """The site nearest the wanted point that the guns may stand at, and the angle they face."""
  np = land.np
  from terrainfu.sites import Site
  candidates = []
  for r in np.arange(0.0, SEARCH + 1, 10.0):
    steps = max(1, int(2 * math.pi * r / 10.0))
    for k in range(steps):
      x, y = want[0] + r * math.cos(2 * math.pi * k / steps), want[1] + r * math.sin(2 * math.pi * k / steps)
      angle = facing(x, y, targets) if targets else (0 if team == 1 else 180)
      why, slope = land.clear(x, y, angle, guns, taken)
      if not why:
        candidates.append((r + SLOPE_COST * max(0.0, slope - LEVEL), x, y, angle, slope))
  for _, x, y, angle, slope in sorted(candidates):
    if targets:
      site = Site(x, y, angle, guns)
      if any(land.reaches(p, px, py, angle, targets) for p, (px, py) in zip(pieces, site.pieces())):
        continue
    return round(x), round(y), angle, slope
  raise SystemExit(f"gun_sites: no site for {name} within {SEARCH:.0f} m of {want}")


def main(argv=None):
  p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
  p.add_argument("--tools", default=os.path.join(ROOT, "..", "quetoo", "src", "tools"), help="quetoo's src/tools")
  p.add_argument("--dry-run", action="store_true", help="find the sites and say what would move, writing nothing")
  args = p.parse_args(argv)
  land = Land(os.path.abspath(args.tools))
  from terrainfu.sites import Site

  scenarios = {}
  for name in sorted(os.listdir(SCENARIOS)):
    if name.endswith(".ent"):
      scenarios[name] = list(read_entities(os.path.join(SCENARIOS, name)))

  # the sites as they were written last, so that the guns are found where this stood them, as well as where they
  # stood before it
  written = {}
  listed = os.path.join(MAPS, "cappy-sites.txt")
  if os.path.exists(listed):
    for line in open(listed):
      words, _, comment = line.partition("#")
      if len(words.split()) == 4:
        x, y, angle, guns = words.split()
        written[comment.strip()] = Site(float(x), float(y), float(angle), int(guns)).pieces()

  def slot(keys, places):
    """Which of the places, one to a piece, the entity stands at, the nearest within half a battery's spacing;
    or None."""
    if "origin" not in keys:
      return None
    x, y = (float(v) for v in keys["origin"].split()[:2])
    near = [(math.hypot(x - px, y - py), k) for k, spots in enumerate(places) for px, py in spots]
    d, k = min(near)
    return k if d < 9.0 else None

  lines, moves, taken = [], {name: [] for name in scenarios}, []
  for name, team, guns, want, old in SITES:
    cls = "func_artillery" if guns > 1 else "func_flak"
    places = [[o] + ([written[name][k]] if name in written else []) for k, o in enumerate(old)]
    found = [(scenario, keys, span, slot(keys, places)) for scenario, (_, entities) in scenarios.items()
             for keys, span in entities if keys.get("classname") == f"{cls}_team{team}"]
    found = [f for f in found if f[3] is not None]
    pieces, targets = [], []
    for scenario, keys, span, k in found:
      if guns > 1 and not targets:
        targets = targets_of(scenarios[scenario][1], keys)
    if guns > 1:
      # the battery's pieces, in the order they stood, the first the one named
      models = {k: re.sub(r".*/", "", keys.get("model", "light-gun")).replace(".obj", "") for _, keys, _, k in found}
      if len(models) != guns or not targets:
        raise SystemExit(f"gun_sites: {name} has no battery of {guns} standing at {old} with targets")
      pieces = [models[k] for k in range(guns)]
    x, y, angle, slope = find(land, name, team, guns, want, pieces, targets, taken)
    taken.append((x, y))
    site = Site(x, y, angle, guns)
    road = float(land.sample(land.road, x, y)[0])
    lines.append(f"{x} {y} {angle} {guns}  # {name}")
    spots = site.pieces()
    for scenario, keys, span, k in found:
      moves[scenario].append((span, spots[k], angle, keys))
    detail = ""
    if targets:
      d = [math.hypot(tx - x, ty - y) for tx, ty in targets]
      detail = f", {min(d) / 1000:.1f} to {max(d) / 1000:.1f} km from its targets"
    print(f"{name}: {x} {y}, facing {angle}, {road:.0f} m from the road, {slope:.1f} deg across, "
          f"{math.hypot(x - want[0], y - want[1]):.0f} m "
          f"from where it was wanted{detail}; {len(found)} guns in {len({f[0] for f in found})} scenarios", file=sys.stderr)

  if args.dry_run:
    return 0

  header = ["# cappy's gun sites, beside its roads, where scripts/aces/gun_sites.py stands every scenario's artillery and",
            "# anti-aircraft guns: X Y ANGLE GUNS, as terrainfu ground --sites paints them. Made by gun_sites.py: edit",
            "# SITES there, and run it again, rather than this."]
  open(os.path.join(MAPS, "cappy-sites.txt"), "w").write("\n".join(header + lines) + "\n")

  for scenario, edits in moves.items():
    if not edits:
      continue
    path = os.path.join(SCENARIOS, scenario)
    text = scenarios[scenario][0]
    for (start, end), (x, y), angle, keys in sorted(edits, key=lambda e: -e[0][0]):
      z = keys["origin"].split()[2]
      block = set_key(text[start:end], "origin", f"{x:.0f} {y:.0f} {z}")
      if "angle" in keys:
        block = set_key(block, "angle", f"{angle}")
      text = text[:start] + block + text[end:]
    open(path, "w").write(text)
    print(f"gun_sites: moved {len(edits)} guns in {scenario}", file=sys.stderr)
  return 0


if __name__ == "__main__":
  sys.exit(main())
