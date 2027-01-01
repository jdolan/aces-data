"""The Freycinet peniche, JohanC's glTF, as a towed barge of about 1914: the model is cut (no water, no wheelhouse, exhaust,
railings, table and chairs, ladder, steps or propeller), given a big rudder with a tiller, each part given a game material,
and written with texture coordinates as an OBJ in the game's axes, origin amidships on the centreline at the waterline.

    blender -b -P barge_bl.py -- <peniche.glb> <out dir>

It writes `barge.obj` and `barge.json`. Run by rivervessels.py.
"""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import blender_parts as bp

GLB, OUT = sys.argv[sys.argv.index('--') + 1:][:2]
WATERLINE = 1.2             # the model's own z of its load line, "Ligne_Flottaison"; the keel is at 0

parts = bp.load(GLB)

DROP = {'Water1_Water_0', 'Ligne_Flottaison_Line_0',
        'pCube7_lambert1_0', 'pCube7_Window_0',                              # the wheelhouse and its glass
        'pCylinder5_lambert1_0',                                             # the exhaust pipe
        'pCube29_lambert1_0', 'pCube70_lambert1_0',                          # the roof's handrail, the table
        'pCylinder2_lambert1_0', 'pCylinder3_lambert1_0', 'pCylinder4_lambert1_0',                 # the propeller's hub and shaft
        'pCube3_lambert1_0', 'pCube4_lambert1_0', 'pCube5_lambert1_0', 'pCube6_lambert1_0'}         # and its blades
DROP |= {'pCube%d_lambert1_0' % i for i in (17, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28)}            # rail posts and a chair
DROP |= {'pCube%d_lambert1_0' % i for i in (71, 72, 73, 74)}                                        # chairs
DROP |= {'pCube%d_lambert1_0' % i for i in (9, 10, 12, 13, 14, 15, 16)}                             # the ladder
DROP |= {'pCube%d_lambert1_0' % i for i in (30, 31, 32, 33, 34, 35, 36, 37)}                        # the steps to the wheelhouse
DROP |= {'pCylinder1_lambert1_0'}

def rule(name):
    """(material, ratio kept) of a part, or None."""
    if name in DROP:
        return None
    if name.startswith('polySurface'):
        return ('hull_tar', 1.0)
    if name == 'pCube8_Window_0':
        return ('window', 1.0)
    if name == 'pCube8_lambert1_0':
        return ('cabin', 1.0)
    if name == 'pCube18_lambert1_0':
        return ('hull_tar', 1.0)
    if name == 'pCube1_lambert1_0':
        return ('deck', 1.0)
    base = name.split('_')[0]
    if base.startswith('pCylinder'):
        k = int(base[len('pCylinder'):])
        return ('iron', 0.35 if 42 <= k <= 48 else 1.0)
    if base.startswith('pCube'):
        k = int(base[len('pCube'):])
        if 44 <= k <= 69:
            return ('hatch', 0.5)
        return ('iron', 1.0)
    raise KeyError(name)

TILE = {'hull_tar': 2.0, 'hull_inner': 2.0, 'hatch': 1.0, 'cabin': 1.0, 'window': 0.5, 'deck': 1.0, 'iron': 1.0, 'wood': 1.0}

named = {o.name: o for o in parts}
hull = named['polySurface4_lambert1_0']
lo4, hi4 = bp.bounds(hull)
lo3, hi3 = bp.bounds(named['polySurface3_lambert1_0'])
lo = np.minimum(lo4, lo3); hi = np.maximum(hi4, hi3)
centre = np.array([(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, WATERLINE])
print('hull', lo, hi, centre)


def game(co):
    """From the model's axes (its length along y, its bow toward +y, x to its right) to the game's: x ahead, y to the left, z up.
    A turn a quarter about z, so that handedness is kept."""
    co = np.asarray(co, float)
    return np.stack([co[..., 1], -co[..., 0], co[..., 2]], -1)

w = bp.Writer('barge', 1.0)
all_pts = []
hatch_tops = []
hull_pts = []
for name in sorted(named):
    r = rule(name)
    if r is None:
        continue
    material, ratio = r
    co, tris, normals = bp.world_mesh(named[name], ratio)
    co, normals = game(co - centre), game(normals)
    if name.startswith('polySurface'):
        # the hull's shell holds its decks too: what faces up, and is above the water, is planked; the rest is tarred
        up = (normals[:, :, 2].mean(1) > 0.8) & (co[tris][:, :, 2].mean(1) > -0.2)
        w.add('deck', co, tris[up], normals[up], TILE['deck'])
        w.add(material, co, tris[~up], normals[~up], TILE[material])
        # the shell is of one side: the inside of its sides, a little in, the other way about, is painted as a hold's is
        cn = np.zeros_like(co)
        for k, t in enumerate(tris):
            for c in range(3):
                cn[t[c]] += normals[k][c]
        cn /= np.linalg.norm(cn, axis=1, keepdims=True) + 1e-12
        inner = co - cn * 0.04
        w.add('hull_inner', inner, tris[~up][:, ::-1], -normals[~up][:, ::-1], TILE['hull_inner'])
        all_pts.append(co[np.unique(tris)])
        hull_pts.append(co[np.unique(tris)])
        continue
    w.add(material, co, tris, normals, TILE[material])
    all_pts.append(co[np.unique(tris)])
    if material == 'hatch':
        hatch_tops.append(co[np.unique(tris)])

# the rudder, hung on the sternpost, and its tiller, as a towed barge of the time had: oak, with iron straps
stern_y = float(lo[1] - centre[1])                 # the sternmost point of the hull
pivot = stern_y + 0.02
rudder_lo_z, rudder_top = 0.0 - WATERLINE + 0.05, 2.2 - WATERLINE
blade = bp.box((-0.09, pivot - 1.15, rudder_lo_z), (0.09, pivot, rudder_top + 0.25))
w.add('wood', game(blade[0]), blade[1], game(blade[2]), 1.0)
all_pts.append(game(blade[0]))
for z0 in (rudder_lo_z + 0.35, rudder_top - 0.35):                      # two iron straps across the blade
    strap = bp.box((-0.105, pivot - 1.15, z0), (0.105, pivot, z0 + 0.09))
    w.add('iron', game(strap[0]), strap[1], game(strap[2]), 1.0)
stock = bp.cylinder((0, pivot + 0.07, rudder_lo_z + 0.3), (0, pivot + 0.07, 2.42 - WATERLINE), 0.06, 8)
w.add('iron', game(stock[0]), stock[1], game(stock[2]), 1.0)
tiller_z = 2.42 - WATERLINE
tiller = bp.cylinder((0, pivot + 0.07, tiller_z + 0.03), (0, pivot + 1.55, tiller_z + 0.03), 0.055, 8, r1=0.04)
w.add('wood', game(tiller[0]), tiller[1], game(tiller[2]), 1.0)
handle = bp.cylinder((0, pivot + 1.55, tiller_z + 0.03), (0, pivot + 1.62, tiller_z + 0.42), 0.04, 8, r1=0.04)
w.add('wood', game(handle[0]), handle[1], game(handle[2]), 1.0)
all_pts += [game(tiller[0])]

# the mark: a patch of the tarpaulin over the middle of the hold, on the hatches
ht = np.vstack(hatch_tops)
top = float(ht[:, 2].max()) + 0.02
cy = float(ht[:, 0].mean()) + 2.0
quad = game(np.array([(-1.2, cy - 1.2, top), (1.2, cy - 1.2, top), (1.2, cy + 1.2, top), (-1.2, cy + 1.2, top)]))
uv = np.array([(0, 1), (1, 1), (1, 0), (0, 0)], float)
w.add('mark', quad, np.array([(0, 1, 2), (0, 2, 3)]), np.tile((0, 0, 1.0), (2, 3, 1)), uv_fixed=uv)
all_pts.append(quad)

count = w.write(os.path.join(OUT, 'barge.obj'), 'barge.obj: the Freycinet peniche by JohanC (CC BY 4.0), cut by scripts/aces/vessels/barge_bl.py.')
pts = np.vstack(all_pts)
body = {m: len(g) for m, g in w.groups.items()}
info = {'triangles': count, 'by_material': body,
        'mins': [float(x) for x in pts.min(0)], 'maxs': [float(x) for x in pts.max(0)],
        'hull_mins': [float(x) for x in np.vstack(hull_pts).min(0)], 'hull_maxs': [float(x) for x in np.vstack(hull_pts).max(0)],
        'hatch_top': top}
json.dump(info, open(os.path.join(OUT, 'barge.json'), 'w'), indent=1)
print('TRIANGLES', count, body)
