#!/usr/bin/env python3
"""
Lines the Zeppelin-Staaken R.VI's cabin in plywood of its own, and clears its windows.

The conversion lines the cabin with the fuselage's own faces turned in (mgg8.py's line(), spec.LINING), on a strip
of the fittings' sheet some 120 texels high, which the pilots saw as a tan smear over walls and roof. Here those
faces, found as the fittings' faces that lie 8 mm inside a face of the fuselage, move to cabin: a tile of varnished
plywood between wooden formers every half metre and stringers every quarter, laid by where each face is, along the
fuselage and up its wall or across its roof.

The windows: the conversion's glass has a stage that draws the sky over it, which on panes this large reads as pale
blue opaque slabs from outside, whatever the glass's colour or specularity (tried: no colour and specularity 0 left
them as pale). Here the stage goes, and the specularity is GLASS_SPECULARITY: the cabin is seen through them.

    cabin.py [airframe.obj]

Run it after board.py and before acocclusion.py. A file whose lining is cabin already is left as it is; the
textures are written the same each time. Run with Python's -I; needs numpy, scipy and Pillow.
"""
import os, re, sys
import numpy as np
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
from acmaps import noise, write_material

AIRCRAFT = 'staaken-r6'
FOLDER = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..', 'target', 'aces', 'models', 'aircraft', AIRCRAFT))
M = 'aircraft/%s/' % AIRCRAFT
X, UP, ACROSS = 0, 1, 2         # the OBJ's axes: toward the nose, up, toward the left wing
INSET = 0.008                   # how far inside the fuselage mgg8.py lays the lining
FROM_X = 6.5                    # the cabin is forward of this; the few matches aft of it are chance
TILE = 1.0                      # metres of wall that the tile covers, each way
SIZE = 1024
FORMER, STRINGER = 0.5, 0.25    # the frames' spacing round the cabin, and the stringers' along it, in metres
PLY = (92.0, 66.0, 42.0)        # varnished birch ply, honey brown
FRAME = (62.0, 44.0, 29.0)      # the formers and stringers, ash, darker under their varnish
FINISH = (1.0, 1.0, 1.5)        # roughness, hardness, specularity: a satin varnish
GLASS_SPECULARITY = 1.5


def skin():
    """The cabin's tile: u along the fuselage, v up its wall or across its roof, TILE metres each way."""
    u, v = np.meshgrid((np.arange(SIZE) + 0.5) / SIZE * TILE, (np.arange(SIZE) + 0.5) / SIZE * TILE)
    near = lambda a, every: np.abs((a / every + 0.5) % 1 - 0.5) * every     # metres from the nearest line
    grain = noise((SIZE, SIZE), (1.5, 60), 3101)            # the ply's grain, long along the fuselage
    cloud = noise((SIZE, SIZE), 50, 3102)
    panel = (np.floor(u / FORMER) * 3 + np.floor(v / STRINGER)) % 5   # each panel's sheet a shade from the next
    tone = 1 + 0.05 * (panel - 2) / 2 + 0.05 * grain + 0.03 * cloud
    colour = np.array(PLY) * tone[..., None]
    height = 0.12 * grain
    former = near(u, FORMER) < 0.02
    stringer = near(v, STRINGER) < 0.008
    frame = former | stringer
    colour[frame] = (np.array(FRAME) * (1 + 0.04 * grain)[..., None])[frame]
    height[former] += 2.0
    height[stringer & ~former] += 1.0
    edge = ((near(u, FORMER) >= 0.02) & (near(u, FORMER) < 0.026)) | \
           ((near(v, STRINGER) >= 0.008) & (near(v, STRINGER) < 0.012) & ~former)
    colour[edge] *= 0.78                                    # the shadow beside a frame
    # the panels' nails along each former, 6 cm apart
    nail = (np.abs(near(u, FORMER) - 0.03) < 0.003) & (near(v, 0.06) < 0.003)
    colour[nail] = (40.0, 36.0, 32.0)
    shine = np.dstack((36 * (1 + 0.1 * cloud),) * 3)
    write_material(FOLDER, M, 'cabin', colour, height, shine, 110 + 8 * cloud, FINISH)


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(FOLDER, AIRCRAFT + '.obj')
    skin()
    glass = os.path.join(os.path.dirname(path), 'glass.mat')
    if os.path.exists(glass):
        text = open(glass).read()
        text = re.sub(r'\n\s*\{\s*envmap sky\s*\}', '', text)
        open(glass, 'w').write(re.sub(r'(?m)^(\s*specularity)\s+\S+', r'\g<1> %g' % GLASS_SPECULARITY, text))
    lines = open(path).read().split('\n')
    if any(l == 'usemtl ' + M + 'cabin' for l in lines):
        print('the cabin is lined')
        return
    while lines and not lines[-1]:
        lines.pop()
    v = np.array([[float(a) for a in l.split()[1:4]] for l in lines if l.startswith('v ')])
    material, skins, fittings = None, [], []
    for k, line in enumerate(lines):
        if line.startswith('usemtl '):
            material = line.split()[1]
        elif line.startswith('f '):
            corners = [int(c.split('/')[0]) - 1 for c in line.split()[1:]]
            if material == M + 'fuselage':
                skins.append(v[corners].mean(0))
            elif material == M + 'fittings':
                fittings.append((k, corners))
    d, _ = cKDTree(np.array(skins)).query(np.array([v[c].mean(0) for _, c in fittings]))
    lining = [(k, c) for (k, c), dk in zip(fittings, d) if abs(dk - INSET) < 0.0012 and v[c][:, X].mean() > FROM_X]
    if not lining:
        sys.exit('cabin.py: found no lining in ' + path)
    texels = sum(l.startswith('vt ') for l in lines)
    uvs, faces = [], []
    for k, corners in lining:
        p = v[corners]
        n = np.cross(p[1] - p[0], p[2] - p[0])
        across = abs(n[UP]) > abs(n[ACROSS])                # the roof and the floor: across; the walls: up
        q = p[:, [X, ACROSS if across else UP]] / TILE
        parts = lines[k].split()[1:]
        out = []
        for c, (a, b) in zip(parts, q):
            uvs.append('vt %.5f %.5f' % (a, b))
            f = c.split('/')
            out.append('/'.join([f[0], str(texels + len(uvs))] + f[2:]))
        faces.append('f ' + ' '.join(out))
        lines[k] = None
    # the new texture coordinates go after the last of the file's own, so that no index before them moves
    last = max(i for i, l in enumerate(lines) if l is not None and l.startswith('vt '))
    lines = lines[:last + 1] + uvs + lines[last + 1:]
    lines = [l for l in lines if l is not None] + ['usemtl ' + M + 'cabin'] + faces
    open(path, 'w').write('\n'.join(lines) + '\n')
    print('%d faces of the cabin lined in plywood' % len(faces))


if __name__ == '__main__':
    main()
