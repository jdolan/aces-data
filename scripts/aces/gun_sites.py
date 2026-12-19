#!/usr/bin/env python3
"""Finds cappy's gun sites, beside its roads, where its scenarios' artillery and anti-aircraft guns stand.

    gun_sites.py [--tools DIR] [--dry-run]

A gun stood in the middle of a field is all but lost from the air: a few pixels of olive among the crops. A real
position was found by what its crew did to the ground about it, and by the roads its ammunition came up, so each
site here is beside a road, and the ground is painted with a clearing of trampled earth about its pieces, a track
from it to the road, their pits and the blast before them (terrainfu ground --sites, through the Makefile and
cappy_front.sh).

SITES below lists the map's sites, each by the point it is wanted near: the batteries', each with the stretch of the
enemy's front-line trench it is laid for and the pieces that may stand there, and the anti-aircraft guns'. For each,
the level ground nearest that point is found that is clear of woods, rivers, roads, villages, aerodromes, no man's
land and the other sites, with a road SETBACK from it; and for a battery, from which each of its pieces, at either
of its places, reaches every point of its stretch of trench, and STRETCH more each way, within FACING degrees of the
way it faces, over the ground between, as the game flies its shells. src/aces/maps/cappy-sites.txt is written, X Y
ANGLE GUNS to a line, and the site's name after a #, which terrainfu paints the sites by, sceneryfu keeps its
buildings off, and scripts/aces/cappy_guns.py stands the scenarios' guns at.

It reads the source terrain map, heightmap and front mask in src/aces/maps, and the tools in quetoo's src/tools
(--tools, or ../quetoo/src/tools beside this repository). Run it with the quetoo tools' Python, after the roads; then
cappy_guns.py, and make the map and run cappy_front.sh:

    ../quetoo/src/tools/.venv/bin/python3 -I scripts/aces/gun_sites.py
"""

import argparse
import functools
import math
import os
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
MAPS = os.path.join(ROOT, "src", "aces", "maps")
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

# the sites: a name, the team, how many guns, the point wanted, and for a battery the stretch of the enemy's
# front-line trench that it is laid for, from south to north, and the pieces that may stand at it; an anti-aircraft
# gun's has neither. A battery's pieces face the middle of its stretch; an anti-aircraft gun faces the enemy until it
# turns to an aircraft. The batteries stand some 4 to 5 km from the trench they shell, and a heavy howitzer's 6 or
# more, as the 6-inch's range let it; the anti-aircraft guns behind the balloons they guard, or beside the roads past
# the aerodromes. New sites go at the end, so that those before them stand where they stood
LIGHT, FIELD, HEAVY = "light-gun", "field-howitzer", "heavy-howitzer"
SITES = (
  ("entente-chuignes", 1, 2, (-4100, 2850), (2250, 3500), (LIGHT, FIELD)),
  ("entente-suzanne", 1, 2, (-4100, -3450), (-4250, -3000), (FIELD, HEAVY)),
  ("entente-flak-south", 1, 1, (-4400, -2050), None, ()),
  ("entente-flak-middle", 1, 1, (-4250, 600), None, ()),
  ("entente-flak-north", 1, 1, (-3300, 2400), None, ()),
  ("bertangles-flak-1", 1, 1, (-6400, 2550), None, ()),
  ("bertangles-flak-2", 1, 1, (-7300, 2650), None, ()),
  ("central-dompierre", 2, 2, (4400, 2050), (1250, 2500), (LIGHT, FIELD)),
  ("central-herbecourt", 2, 2, (4300, -4950), (-4500, -3250), (LIGHT, FIELD, HEAVY)),
  ("central-flak-south", 2, 1, (5300, -2700), None, ()),
  ("central-flak-middle", 2, 1, (3700, 650), None, ()),
  ("central-flak-north", 2, 1, (3300, 3100), None, ()),
  ("cappy-flak-1", 2, 1, (5800, 1050), None, ()),
  ("cappy-flak-2", 2, 1, (6900, 350), None, ()),
  ("entente-north", 1, 2, (-4300, 4800), (3750, 5000), (LIGHT, FIELD)),
  ("entente-middle", 1, 2, (-4350, -300), (-1500, -250), (LIGHT, FIELD)),
  ("entente-heavy", 1, 1, (-5600, 2050), (1250, 2500), (HEAVY,)),
  ("central-north", 2, 2, (3400, 4000), (3500, 4750), (LIGHT, FIELD)),
  ("central-middle", 2, 2, (3650, 1400), (0, 1250), (LIGHT, FIELD, HEAVY)),
  ("central-heavy", 2, 1, (6600, -1500), (-2000, -750), (HEAVY,)),
)

# how far past each end of a battery's stretch, in metres, a scenario may lay it, so that no two shell the same
# stretch; and the spacing of the points of a stretch, the targets a battery's pieces shell in turn
STRETCH = 250.0
TARGET_SPACING = 250.0

# the mask's level at the front-line trenches, along the edges of its core, as terrainfu front draws them
TRENCH = 0.8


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

  def trench(self, team, y):
    """The x of the front-line trench that the team holds at y: the Entente's along the west edge of no man's
    land, and the Central Powers' along its east, where the front's mask rises to TRENCH."""
    np = self.np
    n = self.front.shape[0]
    row = self.front[int(round((HALF - y) / SIZE * (n - 1)))]
    core = np.nonzero(row >= TRENCH)[0]
    if not len(core):
      raise SystemExit(f"gun_sites: the front has no trench at y {y:.0f}")
    col = core[0] if team == 1 else core[-1]
    return -HALF + col / (n - 1) * SIZE

  def targets(self, team, stretch, offset=0.0):
    """The points of the enemy's front-line trench that a battery of the team is laid on: its stretch, south to
    north, moved `offset` metres north, a point each TARGET_SPACING."""
    y0, y1 = stretch[0] + offset, stretch[1] + offset
    count = int(round((y1 - y0) / TARGET_SPACING)) + 1
    ys = [y0 + k * TARGET_SPACING for k in range(count)]
    return [(round(self.trench(3 - team, y)), round(y)) for y in ys]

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
      # it reaches a little farther than the target, for its rounds' dispersal
      if not firing(piece, distance * 1.03, z0 - tz):
        return f"can not reach a target {distance:.0f} m off"
      # and laid on the target, as the game lays it, its round clears the ground between, as the heightmap has it:
      # over a crest, the terrain's triangles, coarser than the heightmap, lie below it
      v, elevation = firing(piece, distance, z0 - tz)
      np = self.np
      path = np.array([p for p in fly(v, drag, elevation, z0) if 50.0 < p[0] < distance - CREST])
      if len(path):
        ux, uy = (tx - x) / distance, (ty - y) / distance
        ground = self.z(x + ux * path[:, 0], y + uy * path[:, 0])
        under = np.nonzero(path[:, 1] < ground)[0]
        if len(under):
          return f"strikes the ground {distance - path[under[0], 0]:.0f} m short of a target"
    return None


def facing(x, y, targets):
  """The bearing, in whole degrees, of the middle of the targets from a point."""
  mx, my = sum(t[0] for t in targets) / len(targets), sum(t[1] for t in targets) / len(targets)
  return round(math.degrees(math.atan2(my - y, mx - x))) % 360


def find(land, name, team, guns, want, stretch, pieces, taken):
  """The site nearest the wanted point that the guns may stand at, and the angle they face."""
  np = land.np
  from terrainfu.sites import Site
  targets = land.targets(team, stretch) if stretch else []
  reach = land.targets(team, (stretch[0] - STRETCH, stretch[1] + STRETCH)) if stretch else []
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
    if reach:
      places = Site(x, y, angle, guns).pieces()
      if any(land.reaches(p, px, py, angle, reach) for p in pieces for px, py in places):
        continue
    return round(x), round(y), angle, slope
  raise SystemExit(f"gun_sites: no site for {name} within {SEARCH:.0f} m of {want}")


def main(argv=None):
  p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
  p.add_argument("--tools", default=os.path.join(ROOT, "..", "quetoo", "src", "tools"), help="quetoo's src/tools")
  p.add_argument("--dry-run", action="store_true", help="find the sites and say where, writing nothing")
  args = p.parse_args(argv)
  land = Land(os.path.abspath(args.tools))

  lines, taken = [], []
  for name, team, guns, want, stretch, pieces in SITES:
    x, y, angle, slope = find(land, name, team, guns, want, stretch, pieces, taken)
    taken.append((x, y))
    lines.append(f"{x} {y} {angle} {guns}  # {name}")
    road = float(land.sample(land.road, x, y)[0])
    detail = ""
    if stretch:
      reach = land.targets(team, (stretch[0] - STRETCH, stretch[1] + STRETCH))
      d = [math.hypot(tx - x, ty - y) for tx, ty in reach]
      detail = f", {min(d) / 1000:.1f} to {max(d) / 1000:.1f} km from its trench, for {', '.join(pieces)}"
    print(f"{name}: {x} {y}, facing {angle}, {road:.0f} m from the road, {slope:.1f} deg across, "
          f"{math.hypot(x - want[0], y - want[1]):.0f} m from where it was wanted{detail}", file=sys.stderr)

  if args.dry_run:
    return 0

  header = ["# cappy's gun sites, beside its roads, where scripts/aces/cappy_guns.py stands every scenario's artillery",
            "# and anti-aircraft guns: X Y ANGLE GUNS, and the site's name, as terrainfu ground --sites paints them.",
            "# Made by scripts/aces/gun_sites.py: edit SITES there, and run it again, rather than this."]
  open(os.path.join(MAPS, "cappy-sites.txt"), "w").write("\n".join(header + lines) + "\n")
  print(f"gun_sites: wrote {len(lines)} sites", file=sys.stderr)
  return 0


if __name__ == "__main__":
  sys.exit(main())
