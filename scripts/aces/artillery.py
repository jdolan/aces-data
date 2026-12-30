#!/usr/bin/env python3
"""Converts the three artillery pieces, which Jay made with Meshy.ai, to aces' models/mapobjects/artillery/:
each piece's OBJ, turned to face +x and scaled to the real piece it stands for, with its texture as a JPEG and
a .mat beside it.

    artillery.py SOURCES OUT

SOURCES is the directory that holds the three Meshy zips as they were downloaded,
Meshy_AI_Low_Poly_WW1_<Piece>_20261219_texture.zip, each an OBJ, its .mtl and one 2048 px PNG; OUT is
target/aces/models/mapobjects/artillery. Each piece is written to OUT/<name>/: <name>.obj, skin.jpg and
skin.mat.

| Zip | Name | Stands for | Its wheels |
|---|---|---|---|
| Light_Cannon | light-gun | the QF 18-pounder field gun | 4 ft 8 in, 1.42 m |
| Field_Howitzer | field-howitzer | the QF 4.5-inch howitzer | 4 ft 8 in, 1.42 m, the 18-pounder's |
| Heavy_Howitzer | heavy-howitzer | the BL 6-inch 26 cwt howitzer, on its girdled wheels | 5 ft, 1.52 m |

Each is scaled uniformly so that its wheels are the real piece's: a wheel is the one part of a Meshy model
whose size is plain, and a real piece's wheels are recorded where little else of its carriage is. Their
diameters in the source's units are measured here, from the vertices of the wheels (WHEELS gives where they
lie across the piece), and printed with the result.

Meshy writes y up, in no particular unit, with the barrel toward -x, the piece's foot at y = 0 and its middle
at x = z = 0. Quetoo reads `v a b c` as the game's (a, c, b), x forward, y left and z up, so a Y-up OBJ written
as Blender writes one loads upright as it is, its faces counterclockwise in its own axes. The piece is turned
180 degrees about y, a rotation, which turns no face inside out, so that its barrel points along the game's +x,
the way its entity's angle faces; and it is moved so that the middle of its footprint is the origin, at the
ground. Normals are turned with it. Every triangle is kept, and nothing is decimated: these are low poly
models already.

The textures are opaque, and 2048 px, which is aces' cap: each is written as a JPEG at quality 92. There is no
normal or specular map: the .mat is a dull painted steel's.

Printed for each: its scale, its size in metres, and its muzzle, the middle of the barrel's far end, where the
game fires its shells from and the client game flashes it, which src/game/aces/g_aces_artillery.c in the
quetoo repository holds, with the size, as the piece's own: so run this again only with that in mind.

Needs numpy and Pillow: run it with the quetoo tools' venv, `src/tools/.venv/bin/python3 -I`.
"""
import argparse, io, os, sys, zipfile
import numpy as np
from PIL import Image

STAMP = '20261219'

# zip piece, our name, the real wheels' diameter in metres, and where the wheels lie across the piece, as a
# band of |z| in the source's units and the height they stand below, which takes in a wheel's rim and spokes and
# not the hubs that stand out of it, nor the shield or the trail that reach as wide.
PIECES = [
    ('Light_Cannon', 'light-gun', 1.42, (.70, .82, 9.)),
    ('Field_Howitzer', 'field-howitzer', 1.42, (.70, .88, 1.5)),
    ('Heavy_Howitzer', 'heavy-howitzer', 1.52, (1.20, 1.80, 9.)),
]

QUALITY = 92

MATERIAL = """{
	diffusemap %s
	roughness 1
	hardness 1
	specularity 0.5
}
"""


def read_obj(text):
  """The OBJ's positions, texcoords and normals, and its faces, each three (v, vt, vn) indices from 0."""
  v, vt, vn, faces = [], [], [], []
  for line in text.splitlines():
    p = line.split()
    if not p:
      continue
    if p[0] == 'v':
      v.append([float(x) for x in p[1:4]])
    elif p[0] == 'vt':
      vt.append([float(x) for x in p[1:3]])
    elif p[0] == 'vn':
      vn.append([float(x) for x in p[1:4]])
    elif p[0] == 'f':
      corners = [[int(i) - 1 for i in c.split('/')] for c in p[1:]]
      if len(corners) != 3:
        sys.exit('a face of %d corners: these are triangulated' % len(corners))
      faces.append(corners)
  return np.array(v), np.array(vt), np.array(vn), faces


def wheel_diameter(v, band):
  """The diameter of the wheels, in the source's units: the height of the vertices in the band across the
  piece where they stand, which rest on the ground at y = 0."""
  z = np.abs(v[:, 2])
  w = v[(z > band[0]) & (z < band[1]) & (v[:, 1] < band[2])]
  return w[:, 1].max() - w[:, 1].min()


def convert(zip_path, name, wheels, band, out):
  piece = os.path.basename(zip_path)
  with zipfile.ZipFile(zip_path) as z:
    names = z.namelist()
    obj = next(n for n in names if n.endswith('.obj'))
    png = next(n for n in names if n.endswith('.png'))
    v, vt, vn, faces = read_obj(z.read(obj).decode('utf-8'))
    texture = Image.open(io.BytesIO(z.read(png))).convert('RGB')

  # the height of the wheels, as they rest on the ground: across, the band takes in the parts beside them
  diameter = wheel_diameter(v, band)
  scale = wheels / diameter

  # turned 180 degrees about y, so that the barrel, toward -x, points along +x; and scaled
  turn = np.array([-1.0, 1.0, -1.0])
  p = v * turn * scale
  n = vn * turn

  # the middle of the footprint at the origin, on the ground
  lo, hi = p.min(0), p.max(0)
  p -= np.array([(lo[0] + hi[0]) / 2, lo[1], (lo[2] + hi[2]) / 2])
  lo, hi = p.min(0), p.max(0)

  # the muzzle: the middle of the barrel's far end, the vertices within 5 cm of the foremost
  end = p[p[:, 0] > hi[0] - .05]
  muzzle = np.array([hi[0], (end[:, 1].min() + end[:, 1].max()) / 2, (end[:, 2].min() + end[:, 2].max()) / 2])

  os.makedirs(os.path.join(out, name), exist_ok=True)
  material = 'mapobjects/artillery/%s/skin' % name

  lines = ['# %s, made by Jay Dolan with Meshy.ai (%s): turned to face +x, and scaled by %.4f, so that its wheels'
           % (name, piece, scale),
           '# are %.2f m across, as the real piece\'s are; see scripts/aces/artillery.py and SOURCES.md.' % wheels,
           'usemtl %s' % material]
  lines += ['v %.6f %.6f %.6f' % tuple(x) for x in p]
  lines += ['vt %.6f %.6f' % tuple(x) for x in vt]
  lines += ['vn %.6f %.6f %.6f' % tuple(x / max(np.linalg.norm(x), 1e-9)) for x in n]
  lines += ['f ' + ' '.join('%d/%d/%d' % (a + 1, b + 1, c + 1) for a, b, c in f) for f in faces]

  with open(os.path.join(out, name, name + '.obj'), 'w') as f:
    f.write('\n'.join(lines) + '\n')

  texture.save(os.path.join(out, name, 'skin.jpg'), quality=QUALITY, optimize=True)

  with open(os.path.join(out, name, 'skin.mat'), 'w') as f:
    f.write(MATERIAL % material)

  # in the game's axes, which are the file's x, z and y
  size = hi - lo
  print('%s: %s' % (name, piece))
  print('  wheels %.3f in the source, scaled by %.4f to %.2f m' % (diameter, scale, wheels))
  print('  %d vertices, %d triangles' % (len(p), len(faces)))
  print('  long %.2f m, wide %.2f m, high %.2f m' % (size[0], size[2], size[1]))
  print('  bounds in the game\'s axes: x %.2f..%.2f, y %.2f..%.2f, z %.2f..%.2f'
        % (lo[0], hi[0], lo[2], hi[2], lo[1], hi[1]))
  print('  muzzle in the game\'s axes: (%.2f, %.2f, %.2f)' % (muzzle[0], muzzle[2], muzzle[1]))


def main():
  parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
  parser.add_argument('sources', help='the directory of the three Meshy zips')
  parser.add_argument('out', help='target/aces/models/mapobjects/artillery')
  args = parser.parse_args()

  for piece, name, wheels, band in PIECES:
    path = os.path.join(args.sources, 'Meshy_AI_Low_Poly_WW1_%s_%s_texture.zip' % (piece, STAMP))
    convert(path, name, wheels, band, args.out)

  sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
  sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'tools', 'aircraftfu', 'convert'))
  import acocclusion  # the ambient occlusion of what was written, which writing it dropped
  for _, name, _, _ in PIECES:
    acocclusion.one(os.path.join(args.out, name, name + '.obj'))


if __name__ == '__main__':
  main()
