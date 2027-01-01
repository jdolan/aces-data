"""Converts a building model to aces' building convention: metres, standing on z = 0 with its
foundations sunk below, its footprint centred on the origin, and its front facing game +X.

Usage: python3 -I convert.py <src.obj> --name NAME --out DIR [options]

  --up y|z              the source's up axis (y for Blender's OBJ exporter and assimp's output)
  --drop REGEX          drop the triangles of objects (o/g names) matching REGEX
  --keep REGEX          keep only the triangles of objects matching REGEX
  --drop-mat REGEX      drop the triangles of materials matching REGEX
  --yaw DEG             turn the model about game Z, counter-clockwise seen from above
  --scale S | --height H | --length L
                        scale uniformly by S, or to a height of H, or to a longest side of L
  --ground Z            the source height of the ground, if not the model's lowest point
  --sink M              lower the base, every vertex within --base-eps of the ground, by M metres
  --mat SRC=NAME:IMAGE[:PX]
                        write source material SRC (a regex) as material NAME, with IMAGE as its
                        diffusemap, at most PX on a side (--max-tex by default). IMAGE may be
                        #rrggbb for a flat colour.
  --uv-scale SRC=SU,SV  scale the UVs of source material SRC
  --flip-v              flip every v, for sources whose UV origin is the top left

Writes NAME.obj, a .mat and a .png per material under DIR, and prints a JSON summary on the last line.
"""
import argparse, json, math, os, re, sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from objio import Mesh, read_obj, write_obj  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument('src')
ap.add_argument('--name', required=True)
ap.add_argument('--out', required=True)
ap.add_argument('--prefix', default='mapobjects/buildings')
ap.add_argument('--up', default='y')
ap.add_argument('--drop', action='append', default=[])
ap.add_argument('--keep')
ap.add_argument('--share', help='NAME: use the materials of building NAME, written by its own conversion')
ap.add_argument('--keep-x', help='XMIN,XMAX: keep only the triangles lying within this range of source x, in game space')
ap.add_argument('--drop-mat', action='append', default=[])
ap.add_argument('--yaw', type=float, default=0.0)
ap.add_argument('--scale', type=float)
ap.add_argument('--height', type=float)
ap.add_argument('--length', type=float)
ap.add_argument('--ground', type=float)
ap.add_argument('--sink', type=float, default=0.75)
ap.add_argument('--base-eps', type=float, default=0.06)
ap.add_argument('--mat', action='append', default=[])
ap.add_argument('--uv-scale', action='append', default=[])
ap.add_argument('--max-tex', type=int, default=512)
ap.add_argument('--flip-v', action='store_true')
ap.add_argument('--fix-transparent', action='append', default=[],
                help='SRC=IMAGE:DST:TILE: triangles of SRC whose texels in IMAGE are transparent become '
                     'source material DST, box-projected at TILE metres to the texture')
ap.add_argument('--uv-set', action='append', default=[], help='SRC=U,V: every UV of source material SRC, for a flat colour from an atlas')
ap.add_argument('--opaque', action='store_true', help='drop the textures\' alpha channels')
ap.add_argument('--crease', type=float, default=40.0)
ap.add_argument('--header', action='append', default=[])
args = ap.parse_args()

mesh = read_obj(args.src, args.up)
print('read %s: %d triangles; objects %s; materials %s' % (
    args.src, len(mesh), sorted(set(mesh.objects))[:40], sorted(set(mesh.materials))))

keep = np.ones(len(mesh), dtype=bool)
for i, (o, m) in enumerate(zip(mesh.objects, mesh.materials)):
    if args.keep and not re.search(args.keep, o):
        keep[i] = False
    if any(re.search(d, o) for d in args.drop) or any(re.search(d, m) for d in args.drop_mat):
        keep[i] = False
if args.keep_x:
    x0, x1 = (float(a) for a in args.keep_x.split(','))
    keep &= (mesh.positions[:, :, 0].min(1) >= x0) & (mesh.positions[:, :, 0].max(1) <= x1)
mesh = mesh.select(keep)

# degenerate triangles are dropped
area = np.linalg.norm(np.cross(mesh.positions[:, 1] - mesh.positions[:, 0], mesh.positions[:, 2] - mesh.positions[:, 0]), axis=1)
mesh = mesh.select(area > 1e-10 * max(1.0, float(np.abs(mesh.positions).max()) ** 2))

if args.flip_v:
    mesh.uvs[..., 1] = 1.0 - mesh.uvs[..., 1]
for spec in args.uv_scale:
    src, s = spec.split('=', 1)
    su, sv = (float(x) for x in s.split(','))
    for i, m in enumerate(mesh.materials):
        if re.fullmatch(src, m):
            mesh.uvs[i, :, 0] *= su
            mesh.uvs[i, :, 1] *= sv

for spec in args.uv_set:
    src, s_ = spec.split('=', 1)
    u, v = (float(x) for x in s_.split(','))
    for i, m in enumerate(mesh.materials):
        if re.fullmatch(src, m):
            mesh.uvs[i] = (u, v)

# turn, about the footprint's centre
c, s = math.cos(math.radians(args.yaw)), math.sin(math.radians(args.yaw))
R = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
mesh.positions = mesh.positions @ R.T
if mesh.normals is not None:
    mesh.normals = mesh.normals @ R.T

P = mesh.positions.reshape(-1, 3)
lo, hi = P.min(0), P.max(0)
ground = lo[2] if args.ground is None else args.ground
if args.scale:
    k = args.scale
elif args.height:
    k = args.height / (hi[2] - ground)
elif args.length:
    k = args.length / max(hi[0] - lo[0], hi[1] - lo[1])
else:
    k = 1.0
mesh.positions = (mesh.positions - np.array([(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, ground])) * k

# triangles whose UVs land on empty atlas texels are given a tiling texture, box-projected
for spec in args.fix_transparent:
    src, rest = spec.split('=', 1)
    image, dst, tile = rest.rsplit(':', 2)
    tile = float(tile)
    im = Image.open(image).convert('RGBA')
    alpha = np.asarray(im)[..., 3]
    h_, w_ = alpha.shape
    fixed = 0
    for i, m in enumerate(mesh.materials):
        if not re.fullmatch(src, m):
            continue
        c = np.mod(mesh.uvs[i].mean(0), 1.0)
        if alpha[min(h_ - 1, int((1 - c[1]) * h_)), min(w_ - 1, int(c[0] * w_))] >= 128:
            continue
        p = mesh.positions[i]
        n = np.cross(p[1] - p[0], p[2] - p[0])
        axis = int(np.argmax(np.abs(n)))
        if axis == 2:
            uv = p[:, [0, 1]]
        elif axis == 0:
            uv = p[:, [1, 2]] * np.array([np.sign(n[0]), 1.0])
        else:
            uv = p[:, [0, 2]] * np.array([-np.sign(n[1]), 1.0])
        mesh.uvs[i] = uv / tile
        mesh.materials[i] = dst
        fixed += 1
    print('gave %d triangles of %s on transparent texels %s' % (fixed, src, dst))

# foundations: each wall's bottom edge on the ground gets a skirt hanging down to -sink, which
# repeats the edge's texels, so that nothing above the ground changes
skirts = 0
if args.sink > 0:
    P = mesh.positions
    fn = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-12)
    add_p, add_uv, add_m, add_o = [], [], [], []
    for i in range(len(P)):
        if abs(fn[i, 2]) > 0.7:
            continue
        for a, b in ((0, 1), (1, 2), (2, 0)):
            if P[i, a, 2] <= args.base_eps and P[i, b, 2] <= args.base_eps:
                u, v = P[i, a].copy(), P[i, b].copy()
                u2, v2 = u.copy(), v.copy()
                u2[2] = v2[2] = -args.sink
                # the texels a little above the edge, inside the wall's own island of the atlas
                e = np.stack([P[i, 1] - P[i, 0], P[i, 2] - P[i, 0]], axis=1)
                d = np.stack([mesh.uvs[i, 1] - mesh.uvs[i, 0], mesh.uvs[i, 2] - mesh.uvs[i, 0]], axis=1)
                J = d @ np.linalg.pinv(e)
                rise = min(0.15, 0.25 * (P[i, :, 2].max() - P[i, :, 2].min()))
                tu = mesh.uvs[i, a] + J @ np.array([0.0, 0.0, rise])
                tv = mesh.uvs[i, b] + J @ np.array([0.0, 0.0, rise])
                add_p += [[v, u, u2], [v, u2, v2]]
                add_uv += [[tv, tu, tu], [tv, tu, tv]]
                add_m += [mesh.materials[i]] * 2
                add_o += [mesh.objects[i]] * 2
                skirts += 1
    if add_p:
        mesh = Mesh(np.concatenate([mesh.positions, np.array(add_p)]), np.concatenate([mesh.uvs, np.array(add_uv)]),
                    None, mesh.materials + add_m, mesh.objects + add_o)
    print('added %d skirts below the walls' % skirts)

# normals: faceted across creases, smooth within them. The faces wind counter-clockwise, seen from
# outside, in OBJ space, as the engine draws them; game space mirrors OBJ space, swapping y and z, so
# here they wind clockwise, and the outward normal is the cross product taken the other way about
P = mesh.positions
fn = np.cross(P[:, 2] - P[:, 0], P[:, 1] - P[:, 0])
fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-12)
cos_crease = math.cos(math.radians(args.crease))
key = {}
for i in range(len(P)):
    for k_ in range(3):
        key.setdefault(tuple(np.round(P[i, k_], 4)), []).append(i)
normals = np.zeros_like(P)
for i in range(len(P)):
    for k_ in range(3):
        acc = np.zeros(3)
        for j in key[tuple(np.round(P[i, k_], 4))]:
            if fn[i] @ fn[j] >= cos_crease:
                w = np.linalg.norm(np.cross(P[j, 1] - P[j, 0], P[j, 2] - P[j, 0]))
                acc += fn[j] * w
        n = np.linalg.norm(acc)
        normals[i, k_] = acc / n if n > 0 else fn[i]
mesh.normals = normals

# materials
os.makedirs(args.out, exist_ok=True)
mapping = []
for spec in args.mat:
    src, rest = spec.split('=', 1)
    parts = rest.split(':')
    name, image = parts[0], parts[1]
    px = int(parts[2]) if len(parts) > 2 else args.max_tex
    mapping.append((src, name, image, px))
written, out_materials = {}, []
for i, m in enumerate(mesh.materials):
    for src, name, image, px in mapping:
        if re.fullmatch(src, m):
            break
    else:
        sys.exit('no --mat for source material %r' % m)
    q = '%s/%s/%s' % (args.prefix, args.share or args.name, name)
    out_materials.append(q)
    if name in written:
        continue
    if args.share:
        written[name] = (None, None)
        continue
    if image.startswith('#'):
        im = Image.new('RGB', (8, 8), tuple(int(image[j:j + 2], 16) for j in (1, 3, 5)))
    else:
        im = Image.open(image)
        im.load()
        if im.mode in ('P', 'LA', 'RGBA') and not args.opaque:
            im = im.convert('RGBA')
            if im.getchannel('A').getextrema()[0] >= 250:
                im = im.convert('RGB')
        else:
            im = im.convert('RGB')
        # at most px on a side, and a power of two on each, which normalized UVs do not notice
        k_ = min(1.0, px / max(im.size))
        size = tuple(1 << max(0, round(math.log2(max(1.0, d * k_)))) for d in im.size)
        size = tuple(min(d, px) for d in size)
        if size != im.size:
            im = im.resize(size, Image.LANCZOS)
    alpha = im.mode == 'RGBA'
    im.save(os.path.join(args.out, name + '.png'), optimize=True)
    with open(os.path.join(args.out, name + '.mat'), 'w') as f:
        f.write('{\n\tdiffusemap %s\n\troughness 0\n\tspecularity 0.163265\n' % q)
        if alpha:
            f.write('\tsurface "alpha_test"\n\talpha_test 0.5\n')
        f.write('}\n')
    Image.new('L', (8, 8), 0).save(os.path.join(args.out, name + '_spec.jpg'), quality=95)  # no highlight: black
    written[name] = (im.size, alpha)
mesh.materials = out_materials

write_obj(os.path.join(args.out, args.name + '.obj'), mesh, header=args.header)

P = mesh.positions.reshape(-1, 3)
lo, hi = P.min(0), P.max(0)
summary = {
    'name': args.name,
    'triangles': len(mesh),
    'footprint': [round(float(hi[0] - lo[0]), 2), round(float(hi[1] - lo[1]), 2)],
    'height': round(float(hi[2]), 2),
    'bounds': [[round(float(x), 2) for x in lo], [round(float(x), 2) for x in hi]],
    'scale': k,
    'materials': {n: ({'size': list(s), 'alpha': a} if s else {'shared': args.share}) for n, (s, a) in written.items()},
}
print(json.dumps(summary))
