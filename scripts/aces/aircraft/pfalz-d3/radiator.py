"""The Pfalz D.III's two radiators, let into the top wing: a material of their own.

    python3 -I -B scripts/aces/aircraft/pfalz-d3/radiator.py [directory]

finishes.py gave them `exhaust`, the pipes' dark steel, whose sheet repeats every half metre: on a slab 41 by 77 cm,
seen from above, its pits read as hammered rock. A radiator is a fine, even core within a plain frame. This takes
the two slabs' faces out of `exhaust`, in each file that holds them, into `aircraft/pfalz-d3/radiator`, and lays
them out from above: across the sheet the span, down it the chord, the same above and below. The sheet is drawn
here: a frame of painted sheet, the header tank ahead of the core as plain sheet, and the core as small round
tubes, 8 mm apart, packed as a honeycomb is. The shutter under the right radiator and the pipes stay `exhaust`.

No photograph in aces-sources/photos/pfalz-d3 shows an original's radiator from near: the cells' size is that of a
Teves & Braun core as the books describe it, and the frame's width is by eye.

A second run changes nothing: it finds no faces of `exhaust` in the slabs, and draws the same sheet.
"""
import collections, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, '..', '..')]
import acskinbake as ab

ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..'))
DIRECTORY = os.path.join(ROOT, 'target', 'aces', 'models', 'aircraft', 'pfalz-d3')
FILES = ('pfalz-d3.obj', 'wing-left.obj', 'wing-right.obj')
FROM, TO = 'aircraft/pfalz-d3/exhaust', 'aircraft/pfalz-d3/radiator'
# A slab, in the model's metres: x from its trailing edge to its leading, the span |z| from its inner end to its outer.
X, Z = (1.535, 2.308), (0.227, 0.638)
TANK = 2.079                            # ahead of this the header tank, behind it the core
FRAME = 0.018                           # the frame round the core
PITCH = 0.008                           # from tube to tube
W, H = 512, 1024                        # the sheet: the span across, the chord down; 0.8 mm a texel
SPECULARITY = 1.5                       # (1 + 1.5)^4 = 39: painted sheet, and a matt core

MAT = """{
	diffusemap aircraft/pfalz-d3/radiator
	normalmap aircraft/pfalz-d3/radiator_norm
	specularmap aircraft/pfalz-d3/radiator_spec
	roughness 1
	specularity %g
}
""" % SPECULARITY


def retarget(path):
    """Moves a file's slab faces from FROM to TO, with a layout from above. Returns how many."""
    lines = open(path).read().split('\n')
    V, material, faces = [], None, []                                 # faces: (line, vertex indices)
    vts = 0
    for i, line in enumerate(lines):
        p = line.split()
        if not p:
            continue
        if p[0] == 'v':
            V.append([float(a) for a in p[1:4]])
        elif p[0] == 'vt':
            vts += 1
        elif p[0] == 'usemtl':
            material = p[1]
        elif p[0] == 'f' and material == FROM:
            faces.append((i, [int(a.split('/')[0]) - 1 for a in p[1:]]))
    V = np.array(V)
    # pieces, by corners at one place
    key, parent = {}, []

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    weld = {}
    for i, f in faces:
        for a in f:
            k = tuple(np.round(V[a], 4))
            if k not in key:
                key[k] = len(parent)
                parent.append(len(parent))
            weld[a] = key[k]
        for a in f[1:]:
            parent[find(weld[a])] = find(weld[f[0]])
    pieces = collections.defaultdict(list)
    for i, f in faces:
        pieces[find(weld[f[0]])].append((i, f))
    moved, extra = [], []
    for piece in pieces.values():
        v = V[np.unique(np.concatenate([f for i, f in piece]))]
        lo, hi = v.min(0), v.max(0)
        span = np.abs(v[:, 2])
        # a slab: within the radiator's box, as thick as the wing (the shutter's slats are thin) and as wide as the
        # box (the filler's pipe, which stands on the tank, is not)
        if lo[0] > X[0] - 0.01 and hi[0] < X[1] + 0.01 and span.min() > Z[0] - 0.01 and span.max() < Z[1] + 0.01 \
                and hi[1] - lo[1] > 0.08 and span.max() - span.min() > 0.3:
            for i, f in piece:
                p = lines[i].split()
                corners = []
                for a, old in zip(f, p[1:]):
                    u = (abs(V[a][2]) - Z[0]) / (Z[1] - Z[0])
                    t = (V[a][0] - X[0]) / (X[1] - X[0])
                    extra.append('vt %.6f %.6f' % (u, t))
                    parts = old.split('/')
                    parts[1] = str(vts + len(extra))
                    corners.append('/'.join(parts))
                moved.append('f ' + ' '.join(corners))
                lines[i] = None
    if moved:
        lines = [line for line in lines if line is not None]
        while lines and not lines[-1]:
            lines.pop()
        lines += extra + ['usemtl ' + TO] + moved + ['']
        with open(path, 'w') as f:
            f.write('\n'.join(lines))
    return len(moved)


def sheet(directory):
    """The radiator's colour, relief and gloss."""
    ys, xs = np.mgrid[:H, :W]
    z = Z[0] + (xs + 0.5) / W * (Z[1] - Z[0])                         # the span
    x = X[0] + (1.0 - (ys + 0.5) / H) * (X[1] - X[0])                 # the chord: the picture's top is v = 1, the leading edge
    edge = np.minimum(np.minimum(z - Z[0], Z[1] - z), np.minimum(x - X[0], TANK - x))
    core = ab.smoothstep(FRAME - 0.0015, FRAME + 0.0015, edge)        # 1 in the core, 0 on the frame and the tank
    # tubes packed as a honeycomb: the distance to the nearest centre of two offset grids
    row = PITCH * np.sqrt(3.0) / 2.0

    def nearest(ox, oz):
        a = (x - ox) / (2 * row)
        c = (z - oz) / PITCH
        return np.hypot((a - np.round(a)) * 2 * row, (c - np.round(c)) * PITCH)

    d = np.minimum(nearest(0.0, 0.0), nearest(row, PITCH / 2))
    bore = 1.0 - ab.smoothstep(0.0024, 0.0034, d)                     # 1 in a tube's mouth, 0 on the wall between
    bore = bore * core
    # the colour: dark painted sheet, the tubes' mouths near black, their walls a worn dull brass
    frame = np.array((52, 55, 54), np.float32)
    wall = np.array((74, 66, 50), np.float32)
    hole = np.array((14, 14, 13), np.float32)
    colour = frame[None, None] * (1 - core[..., None]) + core[..., None] * (wall[None, None] * (1 - bore[..., None]) + hole[None, None] * bore[..., None])
    # the seam between the tank and the frame, and the frame's inner edge
    seam = ab.band(x - TANK, 0.0012, 0.0012)
    lip = ab.band(edge - FRAME, 0.0012, 0.0015)
    colour = colour * (1 - 0.35 * np.maximum(seam, lip * (x < TANK)))[..., None]
    Image.fromarray(np.clip(colour, 0, 255).astype(np.uint8), 'RGB').save(os.path.join(directory, 'radiator.jpg'), quality=92)
    # the relief: the core lies 1 mm under the frame, each mouth a shallow cup; the texels are 0.8 by 0.75 mm
    h = -0.001 * core - 0.0006 * bore - 0.0004 * seam
    h = ndimage.gaussian_filter(h, 0.7)
    sv, su = (X[1] - X[0]) / H, (Z[1] - Z[0]) / W
    gy, gx = np.gradient(h)
    sx, sy = np.clip(-gx / su, -1.0, 1.0), np.clip(gy / sv, -1.0, 1.0)
    ab.save_normals(ab.encode_normals(sx, sy), os.path.join(directory, 'radiator_norm.jpg'))
    # the gloss: a satin paint on the frame and the tank, the core matt
    gloss = 30.0 * (1 - core) + core * (10.0 * (1 - bore) + 4.0 * bore)
    alpha = ab.gloss_alpha(gloss, SPECULARITY)
    refl = 0.04 * (1 - 0.5 * bore)
    ab.save_specular(refl.astype(np.float32), alpha.astype(np.float32), os.path.join(directory, 'radiator_spec.png'))
    with open(os.path.join(directory, 'radiator.mat'), 'w') as f:
        f.write(MAT)


def main():
    directory = sys.argv[1] if len(sys.argv) > 1 else DIRECTORY
    for name in FILES:
        print('%s: %d faces to %s' % (name, retarget(os.path.join(directory, name)), TO))
    sheet(directory)


if __name__ == '__main__':
    main()
