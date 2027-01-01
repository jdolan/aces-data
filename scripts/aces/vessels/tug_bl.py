"""The steam tug Aglae, from Gabrielcambreling's glTF, as the tug's parts: the model is cut and decimated, each part given
a game material, and written with texture coordinates as an OBJ in the game's axes, origin amidships on the centreline at the
waterline.

    blender -b -P tug_bl.py -- <aglae.glb> <out dir>

It writes `tug.obj` and `tug.json`, which holds the box and the places (the funnel's top, the awning's mark) that the files
of the vehicle are made from. Run by rivervessels.py.
"""
import json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import blender_parts as bp

GLB, OUT = sys.argv[sys.argv.index('--') + 1:][:2]

WATERLINE = 0.15            # in the model's own z: where its red anti-fouling meets the black, amidships

# part name -> (material, ratio kept by the decimation). None, for a part that is left out.
RULES = {
    'Object_4': ('hull_bottom', 1), 'Object_6': ('hull_bottom', 1), 'Object_8': ('hull_bottom', 1),
    'Object_10': ('engine', 1), 'Object_12': ('engine', 1),
    'Object_14': ('iron', .6), 'Object_16': ('iron', .5), 'Object_18': ('engine', 1), 'Object_20': ('funnel', 1),
    'Object_22': ('funnel', 1), 'Object_24': ('wood', .5), 'Object_26': ('iron', .5),
    'Object_28': ('engine', 1), 'Object_30': ('engine', 1), 'Object_32': ('engine', .5), 'Object_34': ('iron', 1),
    'Object_36': ('engine', 1), 'Object_38': ('iron', 1), 'Object_40': ('engine', 1),
    'Object_42': ('engine', .35), 'Object_44': ('engine', .35), 'Object_46': ('engine', .4),
    'Object_48': ('engine', .5), 'Object_50': ('engine', 1), 'Object_52': ('iron', .5), 'Object_54': ('iron', .5),
    'Object_56': ('engine', 1), 'Object_58': ('engine', .5), 'Object_60': ('engine', 1),
    'Object_62': ('wood', .3), 'Object_63': ('wood', .4), 'Object_65': ('engine', 1),
    'Object_67': ('iron', .08), 'Object_69': ('iron', .08),
    'Object_71': ('brass', .3), 'Object_72': ('hull_bottom', 1),
    'Object_74': ('iron', .16), 'Object_76': ('iron', .16),
    'Object_78': ('canvas', 1), 'Object_80': ('canvas', 1), 'Object_82': ('iron', .6),
    'Object_84': ('engine', 1), 'Object_86': ('engine', 1), 'Object_88': ('iron', .5),
    'Object_90': ('hull_trim', .2), 'Object_91': ('hull_tar', .14), 'Object_92': ('hull_bottom', .14),
    'Object_93': ('hull_bottom', .14),
    'Object_94': ('deck', 1),
}
TILE = {'hull_tar': 2.0, 'hull_bottom': 2.0, 'hull_trim': 1.0, 'deck': 1.0, 'canvas': 1.0, 'iron': 1.0, 'engine': 1.0,
        'funnel': 8.0, 'wood': 1.0, 'brass': 1.0}

parts = bp.load(GLB)
named = {o.name: o for o in parts}
missing = sorted(set(named) - set(RULES))
assert not missing, missing

hull = named['Object_91']
lo, hi = bp.bounds(hull)
centre = np.array([(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, WATERLINE])
print('hull', lo, hi, 'centre', centre)

w = bp.Writer('tug', 1.0)
all_pts = []
canvas_pts = []
funnel_top = None
for name, rule in RULES.items():
    if rule is None:
        continue
    material, ratio = rule
    co, tris, normals = bp.world_mesh(named[name], ratio)
    co = co - centre
    w.add(material, co, tris, normals, TILE[material])
    all_pts.append(co[np.unique(tris)])
    if material == 'canvas':
        canvas_pts.append(co[np.unique(tris)])
    if name == 'Object_22':
        funnel_top = co[np.unique(tris)]

# the awning is a pitched roof, its ridge along the tug and its two slopes 0.48 of the sideways: a mark, a square of painted
# canvas with the team's marking, lies on each slope, a little above it, so that it is seen from either side and from above
cp = np.vstack(canvas_pts)
ridge_y = float(cp[np.argmax(cp[:, 2]), 1])
ridge_z = float(cp[:, 2].max())
eave_y = float(np.abs(cp[:, 1] - ridge_y).max())
slope = (ridge_z - float(cp[:, 2].min())) / eave_y
cx = float(cp[:, 0].min() + cp[:, 0].max()) / 2
half = 0.62
origins = []
for sgn in (1, -1):
    up = np.array([0.0, -sgn, slope]); up /= np.linalg.norm(up)           # toward the ridge
    nrm = np.array([0.0, sgn * slope, 1.0]); nrm /= np.linalg.norm(nrm)
    centre_y = ridge_y + sgn * 0.85
    at = np.array([cx, centre_y, ridge_z - slope * 0.85]) + nrm * 0.02
    quad = np.array([at + s_ * 1.0 * np.array([1.0, 0, 0]) + t * half * up for s_, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    uv = np.array([(0, 1), (1, 1), (1, 0), (0, 0)], float)
    w.add('mark', quad, np.array([(0, 1, 2), (0, 2, 3)]), np.tile(nrm, (2, 3, 1)), uv_fixed=uv)
    all_pts.append(quad)
    origins.append(at)
origin = origins[0]

count = w.write(os.path.join(OUT, 'tug.obj'), 'tug.obj: the steam tug Aglae by Gabrielcambreling (CC BY 4.0), cut by scripts/aces/vessels/tug_bl.py.')
pts = np.vstack(all_pts)
body = {m: len(g) for m, g in w.groups.items()}
info = {
    'triangles': count, 'by_material': body,
    'mins': [float(x) for x in pts.min(0)], 'maxs': [float(x) for x in pts.max(0)],
    'hull_mins': [float(x) for x in (np.array(lo) - centre)], 'hull_maxs': [float(x) for x in (np.array(hi) - centre)],
    'funnel_top': [float(x) for x in funnel_top[np.argmax(funnel_top[:, 2])]],
    'funnel_centre': [float(x) for x in funnel_top[funnel_top[:, 2] > funnel_top[:, 2].max() - 0.05].mean(0)],
    'mark': [float(x) for x in origin],
}
json.dump(info, open(os.path.join(OUT, 'tug.json'), 'w'), indent=1)
print('TRIANGLES', count, body)
