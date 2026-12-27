#!/usr/bin/env python3
"""
Gives the Caudrons' plain linen, `cover`, the colour of the skin that it lies beside, once `acdetail.py build` has
weathered that skin:

    cover.py [caudron-g3 | caudron-g4]

finishes.py moves the nacelle's stretched linen onto a plain linen of its own, which it writes in cream.py's cream.
The skin beside it is that cream weathered, darker and greener, and the nacelle read as two cloths, the join between
them plain to see. The fabric is one cloth from the cowl to the tail: so the plain linen takes the colour that the
built skin has in the faces that touch it, the middle one of them, which no streak of oil or shadow moves far.

Run with Python's -I, last: it is rebuild.sh's to run, after the skin is built. Run it again and nothing moves.
"""
import glob, os, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import finishes

SAMPLES = 40000         # how many places the skin is looked at, shared among its faces by their size


def beside(path, skin, cover):
    """The skin's faces that touch a face of the cover, in one OBJ: each as its corners' places and their texture
    coordinates."""
    v, vt, faces, material = [], [], [], None
    for line in open(path):
        if line.startswith('v '):
            v.append([float(a) for a in line.split()[1:4]])
        elif line.startswith('vt '):
            vt.append([float(a) for a in line.split()[1:3]])
        elif line.startswith('usemtl '):
            material = line.split()[1]
        elif line.startswith('f ') and material in (skin, cover):
            corners = [c.split('/') for c in line.split()[1:]]
            faces.append((material, [int(c[0]) - 1 for c in corners], [int(c[1]) - 1 for c in corners]))
    v, vt = np.array(v), np.array(vt)
    edge = {tuple(np.round(v[i], 4)) for material, at, _ in faces if material == cover for i in at}
    found = []
    for material, at, uv in faces:
        if material == skin and any(tuple(np.round(v[i], 4)) in edge for i in at):
            for k in range(1, len(at) - 1):                         # as triangles
                found.append((v[[at[0], at[k], at[k + 1]]], vt[[uv[0], uv[k], uv[k + 1]]]))
    return found


def main():
    name = sys.argv[1] if len(sys.argv) > 1 else 'caudron-g3'
    folder = os.path.join(finishes.SCRIPTS, '..', '..', 'target', 'aces', 'models', 'aircraft', name)
    skin, cover = 'aircraft/%s/texture' % name, 'aircraft/%s/cover' % name
    found = [face for path in sorted(glob.glob(os.path.join(folder, '*.obj'))) for face in beside(path, skin, cover)]
    if not found:
        print('%s: no skin beside the plain linen, which is left as it is' % name)
        return
    picture = np.asarray(Image.open(os.path.join(folder, 'texture.jpg')).convert('RGB')).astype(float)
    size = np.array([np.linalg.norm(np.cross(p[1] - p[0], p[2] - p[0])) / 2 for p, _ in found])
    share = np.maximum(1, np.round(SAMPLES * size / size.sum())).astype(int)
    random = np.random.default_rng(1915)
    seen = []
    for (_, uv), count in zip(found, share):
        a, b = random.random(count), random.random(count)
        over = a + b > 1
        a[over], b[over] = 1 - a[over], 1 - b[over]
        at = uv[0] + a[:, None] * (uv[1] - uv[0]) + b[:, None] * (uv[2] - uv[0])
        x = (at[:, 0] % 1 * picture.shape[1]).astype(int) % picture.shape[1]
        y = ((1 - at[:, 1] % 1) * picture.shape[0]).astype(int) % picture.shape[0]
        seen.append(picture[y, x])
    colour = np.median(np.concatenate(seen), axis=0)
    finishes.linen(folder, name, tuple(colour))
    print('%s: the plain linen is (%d, %d, %d), as the skin is in the %d faces beside it'
          % (name, *np.round(colour), len(found)))


if __name__ == '__main__':
    main()
