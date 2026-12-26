#!/usr/bin/env python3
"""Draws what London's ground is painted by, which london.xcf does not say: its main roads, railways, squares, parks,
cemeteries, allotments and foreshore, from Ordnance Survey's open data (see target/aces/docs/maps-london.txt).

    london_survey.py OSDIR OUTPUT [--pixels 8192]

OSDIR holds vmdvec_tq.zip (OS VectorMap District) and greenspace_tq.zip (OS Open Greenspace). Each texel of OUTPUT, a
grey PNG, holds one of the classes below, north at the top, over the map's 18 km: its origin lies at E 534500, N 180000.
terrainfu ground reads it as --survey.
"""

import argparse
import math
import struct
import zipfile

from PIL import Image, ImageDraw

E0, N0, SIZE = 534500, 180000, 18000
BOX = (E0 - SIZE / 2, N0 - SIZE / 2, E0 + SIZE / 2, N0 + SIZE / 2)
# the classes, as terrainfu's london.py knows them
ROAD, RAIL, SQUARE, PARK, CEMETERY, ALLOTMENTS, FORESHORE, LINE = range(1, 9)
YARD_TRACKS = (-13.0, -6.5, 6.5, 13.0)  # the tracks either side of a yard's middle one
ROAD_WIDTHS = {"A Road": 18.0, "Primary": 18.0, "B Road": 13.0}
RAIL_WIDTH = 13.0
YARD_WIDTH = 40.0
# the termini, in map metres, whose throats of tracks are yards from above
TERMINI = [(-7944, 1380), (-4210, 3140), (-4440, 3060), (-1262, 1719), (-5601, -1052), (-3494, -120), (-4220, 430),
           (-1850, 825), (-1450, 100)]
YARD_REACH = 1100.0
SQUARE_LARGEST = 20000.0  # square metres: a garden or churchyard larger than this is a park
GREENS = {"Public Park Or Garden": PARK, "Playing Field": PARK, "Golf Course": PARK, "Religious Grounds": SQUARE,
          "Cemetery": CEMETERY, "Allotments Or Community Growing Spaces": ALLOTMENTS}


def read(zip_path, name, fields=()):
  """Yields (parts, attributes) of each shape of the zip's `name`.shp that meets BOX: parts as lists of (e, n)."""
  with zipfile.ZipFile(zip_path) as z:
    member = next(m for m in z.namelist() if m.endswith(f"{name}.shp"))
    shp = z.read(member)
    dbf = z.read(member[:-4] + ".dbf") if fields else None
  if dbf:
    _, head, size = struct.unpack_from("<IHH", dbf, 4)
    columns, at, offset = {}, 32, 1
    while dbf[at] != 0x0d:
      title = dbf[at:at + 11].split(b"\0")[0].decode("latin-1")
      columns[title] = (offset, dbf[at + 16])
      offset += dbf[at + 16]
      at += 32
  pos, i = 100, 0
  while pos < len(shp):
    _, words = struct.unpack_from(">ii", shp, pos)
    body = pos + 8
    pos = body + words * 2
    kind = struct.unpack_from("<i", shp, body)[0]
    i += 1
    if kind not in (3, 5, 13, 15):  # lines and polygons
      continue
    x0, y0, x1, y1 = struct.unpack_from("<4d", shp, body + 4)
    if x0 > BOX[2] or x1 < BOX[0] or y0 > BOX[3] or y1 < BOX[1]:
      continue
    nparts, npoints = struct.unpack_from("<ii", shp, body + 36)
    starts = list(struct.unpack_from(f"<{nparts}i", shp, body + 44)) + [npoints]
    points = struct.unpack_from(f"<{npoints * 2}d", shp, body + 44 + nparts * 4)
    parts = [[(points[2 * k], points[2 * k + 1]) for k in range(starts[p], starts[p + 1])] for p in range(nparts)]
    attrs = {}
    if dbf:
      record = head + (i - 1) * size
      for f in fields:
        off, width = columns[f]
        attrs[f] = dbf[record + off:record + off + width].decode("latin-1").strip()
    yield parts, attrs


def signed_area(ring):
  return sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1])) / 2.0


def draw(osdir, pixels):
  scale = pixels / SIZE

  def at(point):
    return (point[0] - BOX[0]) * scale, (BOX[3] - point[1]) * scale

  image = Image.new("L", (pixels, pixels), 0)
  d = ImageDraw.Draw(image)

  def fill(parts, value):
    # a shapefile's outer rings wind clockwise, and its holes the other way; a hole is left as it was
    if not any(signed_area(r) > 0 for r in parts):
      for ring in parts:
        d.polygon([at(p) for p in ring], fill=value)
      return
    mask = Image.new("L", (pixels, pixels), 0)
    m = ImageDraw.Draw(mask)
    for ring in sorted(parts, key=lambda r: signed_area(r) > 0):
      m.polygon([at(p) for p in ring], fill=0 if signed_area(ring) > 0 else 255)
    image.paste(value, (0, 0), mask)

  vmd = f"{osdir}/vmdvec_tq.zip"
  greens = {}
  for parts, a in read(f"{osdir}/greenspace_tq.zip", "TQ_GreenspaceSite", ("function",)):
    value = GREENS.get(a["function"])
    if value is None:
      continue
    area = sum(-signed_area(r) for r in parts)
    if value == PARK and a["function"] == "Public Park Or Garden" and area < SQUARE_LARGEST:
      value = SQUARE
    greens.setdefault(value, []).append((area, parts))
  # the larger first, so that a churchyard or an allotment within a park is drawn upon it
  for area, parts, value in sorted(((a, p, v) for v, held in greens.items() for a, p in held), key=lambda g: -g[0]):
    fill(parts, value)
  for parts, _ in read(vmd, "TQ_Foreshore"):
    fill(parts, FORESHORE)
  for parts, a in read(vmd, "TQ_Road", ("CLASSIFICA",)):
    width = next((w for k, w in ROAD_WIDTHS.items() if a["CLASSIFICA"].startswith(k)), None)
    if width:
      for part in parts:
        d.line([at(p) for p in part], fill=ROAD, width=round(width * scale), joint="curve")
  tracks = []
  for parts, _ in read(vmd, "TQ_RailwayTrack"):
    for part in parts:
      for p, q in zip(part, part[1:]):
        mx, my = (p[0] + q[0]) / 2 - E0, (p[1] + q[1]) / 2 - N0
        yard = any((mx - x) ** 2 + (my - y) ** 2 < YARD_REACH ** 2 for x, y in TERMINI)
        d.line([at(p), at(q)], fill=RAIL, width=round((YARD_WIDTH if yard else RAIL_WIDTH) * scale))
        tracks.append((p, q, yard))
  # the tracks themselves, over every bed, and more of them in a yard
  for p, q, yard in tracks:
    long = math.dist(p, q)
    if long > 0:
      nx, ny = -(q[1] - p[1]) / long, (q[0] - p[0]) / long
      for off in (0.0,) + (YARD_TRACKS if yard else ()):
        d.line([at((p[0] + nx * off, p[1] + ny * off)), at((q[0] + nx * off, q[1] + ny * off))], fill=LINE, width=1)
  return image


def main():
  p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
  p.add_argument("osdir")
  p.add_argument("output")
  p.add_argument("--pixels", type=int, default=8192)
  args = p.parse_args()
  Image.MAX_IMAGE_PIXELS = None
  image = draw(args.osdir, args.pixels)
  image.save(args.output, optimize=True)
  counts = image.histogram()
  total = args.pixels ** 2
  names = ("main road", "railway", "square", "park", "cemetery", "allotments", "foreshore", "track")
  print(", ".join(f"{n} {counts[i + 1] / total:.1%}" for i, n in enumerate(names)))


if __name__ == "__main__":
  main()
