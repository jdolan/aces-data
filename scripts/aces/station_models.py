"""Writes the stand-in models of a station's platform and a port's quay, `models/mapobjects/stations/`: a plain box a tile of ten metres, which a map's
`_stations.ent` lays end to end along a line and along a river, as the stone wall's are. They are OBJ, a metre to a unit, y up, x along the length, as the
buildings' are, in the stone wall's material, until models of their own are made.

  station_models.py target/aces/models/mapobjects/stations
"""
import os
import sys

# name: (length, width, top, bottom): the box is centred on its length and its width, and stands from `bottom` to `top` above its origin
MODELS = {
  "platform": (10.0, 3.6, 0.4, -1.5),
  "quay": (10.0, 4.0, 1.0, -4.0),
}


def box(length, width, top, bottom):
  x, z = length / 2, width / 2
  corners = [(-x, bottom, -z), (x, bottom, -z), (x, top, -z), (-x, top, -z), (-x, bottom, z), (x, bottom, z), (x, top, z), (-x, top, z)]
  # a face: its four corners, counter-clockwise from outside, and its normal
  faces = [((3, 2, 6, 7), (0, 1, 0)), ((0, 4, 5, 1), (0, -1, 0)), ((4, 5, 6, 7), (0, 0, 1)), ((1, 0, 3, 2), (0, 0, -1)),
           ((5, 1, 2, 6), (1, 0, 0)), ((0, 4, 7, 3), (-1, 0, 0))]
  lines = ["# a station's platform or a port's quay, a box, by scripts/aces/station_models.py", "usemtl mapobjects/stonewall/stonewall"]
  n = 0
  for idx, normal in faces:
    a, b, c = (corners[i] for i in idx[:3])
    u, v = [b[k] - a[k] for k in range(3)], [c[k] - a[k] for k in range(3)]
    cross = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
    if sum(cross[k] * normal[k] for k in range(3)) < 0:
      idx = idx[::-1]
    for i in idx:
      lines.append("v %.4f %.4f %.4f" % corners[i])
    h = (length if normal[1] else width) if normal[0] == 0 else width
    for uv in ((0, 0), (1, 0), (1, 1), (0, 1)):
      lines.append("vt %.4f %.4f" % (uv[0] * max(length, width) / 2, uv[1] * max(h, 1)))
    lines.append("vn %d %d %d" % normal)
    lines.append("f %d/%d/%d %d/%d/%d %d/%d/%d" % (n + 1, n + 1, n // 4 + 1, n + 2, n + 2, n // 4 + 1, n + 3, n + 3, n // 4 + 1))
    lines.append("f %d/%d/%d %d/%d/%d %d/%d/%d" % (n + 1, n + 1, n // 4 + 1, n + 3, n + 3, n // 4 + 1, n + 4, n + 4, n // 4 + 1))
    n += 4
  return "\n".join(lines) + "\n"


def main(argv):
  out = argv[1]
  os.makedirs(out, exist_ok=True)
  for name, spec in MODELS.items():
    with open(os.path.join(out, name + ".obj"), "w") as f:
      f.write(box(*spec))


if __name__ == "__main__":
  main(sys.argv)
