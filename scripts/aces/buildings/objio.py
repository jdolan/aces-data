"""OBJ reading and the conversion between OBJ space (Y-up) and Quetoo's game space (Z-up).

Quetoo's loader reads `v a b c` as game (a, c, b), and `vt s t` as (s, -t). Everything here works in
game space, so a model is read with read_obj(...) into game coordinates and written back with
write_obj(...), which undoes the swap.
"""
import re

import numpy as np


class Mesh:
    """Triangles in game space: positions (T, 3, 3), uvs (T, 3, 2) in OBJ convention (v up),
    normals (T, 3, 3) or None, and per triangle a material name and an object name."""

    def __init__(self, positions, uvs, normals, materials, objects):
        self.positions = np.asarray(positions, dtype=np.float64).reshape(-1, 3, 3)
        self.uvs = np.asarray(uvs, dtype=np.float64).reshape(-1, 3, 2)
        self.normals = None if normals is None else np.asarray(normals, dtype=np.float64).reshape(-1, 3, 3)
        self.materials = list(materials)
        self.objects = list(objects)

    def select(self, keep):
        keep = np.asarray(keep, dtype=bool)
        return Mesh(self.positions[keep], self.uvs[keep],
                    None if self.normals is None else self.normals[keep],
                    [m for m, k in zip(self.materials, keep) if k],
                    [o for o, k in zip(self.objects, keep) if k])

    def __len__(self):
        return len(self.materials)


def obj_to_game(a):
    a = np.asarray(a, dtype=np.float64)
    return a[..., [0, 2, 1]]


game_to_obj = obj_to_game


def read_obj(path, up='y'):
    """Reads an OBJ into a game-space Mesh, fan-triangulating polygons. up names the source's up
    axis: 'y' for Blender's OBJ exporter and glTF, 'z' for a Z-up source written as is."""
    v, vt, vn = [], [], []
    pos, uv, nor, mats, objs = [], [], [], [], []
    material, obj, group = 'default', '', ''
    has_normals = True
    for line in open(path, encoding='utf-8', errors='replace'):
        parts = line.split()
        if not parts:
            continue
        key = parts[0]
        if key == 'v':
            v.append([float(x) for x in parts[1:4]])
        elif key == 'vt':
            vt.append([float(x) for x in parts[1:3]] if len(parts) >= 3 else [float(parts[1]), 0.0])
        elif key == 'vn':
            vn.append([float(x) for x in parts[1:4]])
        elif key == 'usemtl':
            material = line.strip()[len('usemtl'):].strip()
        elif key == 'o':
            obj = line.strip()[1:].strip()
        elif key == 'g':
            group = line.strip()[1:].strip()
        elif key == 'f':
            corners = []
            for c in parts[1:]:
                idx = c.split('/')
                vi = int(idx[0])
                ti = int(idx[1]) if len(idx) > 1 and idx[1] else 0
                ni = int(idx[2]) if len(idx) > 2 and idx[2] else 0
                vi = vi - 1 if vi > 0 else len(v) + vi
                ti = (ti - 1 if ti > 0 else len(vt) + ti) if ti else None
                ni = (ni - 1 if ni > 0 else len(vn) + ni) if ni else None
                corners.append((vi, ti, ni))
            for k in range(1, len(corners) - 1):
                tri = (corners[0], corners[k], corners[k + 1])
                pos.append([v[c[0]] for c in tri])
                uv.append([vt[c[1]] if c[1] is not None else [0.0, 0.0] for c in tri])
                if all(c[2] is not None for c in tri):
                    nor.append([vn[c[2]] for c in tri])
                else:
                    has_normals = False
                    nor.append([[0, 0, 0]] * 3)
                mats.append(material)
                objs.append(obj + ('/' + group if group else ''))
    pos = np.array(pos, dtype=np.float64).reshape(-1, 3, 3)
    nor = np.array(nor, dtype=np.float64).reshape(-1, 3, 3)
    if up == 'z':
        # a Z-up right-handed source: (x, y, z) -> Y-up (x, z, -y)
        pos = np.stack([pos[..., 0], pos[..., 2], -pos[..., 1]], axis=-1)
        nor = np.stack([nor[..., 0], nor[..., 2], -nor[..., 1]], axis=-1)
    elif up != 'y':
        raise ValueError('unknown up axis %s' % up)
    return Mesh(obj_to_game(pos), uv, obj_to_game(nor) if has_normals else None, mats, objs)


def read_mtl(path):
    """Returns {material: {'Kd': (r, g, b), 'map_Kd': path or None, 'd': alpha}}."""
    out, cur = {}, None
    for line in open(path, encoding='utf-8', errors='replace'):
        parts = line.split()
        if not parts:
            continue
        if parts[0] == 'newmtl':
            cur = line.strip()[len('newmtl'):].strip()
            out[cur] = {'Kd': (0.8, 0.8, 0.8), 'map_Kd': None, 'd': 1.0}
        elif cur is None:
            continue
        elif parts[0] == 'Kd':
            out[cur]['Kd'] = tuple(float(x) for x in parts[1:4])
        elif parts[0] == 'd':
            out[cur]['d'] = float(parts[1])
        elif parts[0] == 'map_Kd':
            out[cur]['map_Kd'] = re.sub(r'^(-\S+\s+\S+\s+)*', '', line.strip()[len('map_Kd'):].strip())
    return out


def write_obj(path, mesh, header=()):
    """Writes a game-space Mesh as OBJ, every corner v/vt/vn, grouped by material in first-seen
    order, with shared v, vt and vn values written once."""
    order = []
    for m in mesh.materials:
        if m not in order:
            order.append(m)
    vmap, tmap, nmap = {}, {}, {}
    vs, ts, ns = [], [], []

    def index(table, values, key):
        if key not in table:
            table[key] = len(values) + 1
            values.append(key)
        return table[key]

    faces = {m: [] for m in order}
    p = game_to_obj(mesh.positions)
    n = game_to_obj(mesh.normals)
    for i, m in enumerate(mesh.materials):
        corners = []
        for k in range(3):
            a = index(vmap, vs, tuple(round(float(x), 5) + 0.0 for x in p[i, k]))
            b = index(tmap, ts, tuple(round(float(x), 5) + 0.0 for x in mesh.uvs[i, k]))
            c = index(nmap, ns, tuple(round(float(x), 4) + 0.0 for x in n[i, k]))
            corners.append('%d/%d/%d' % (a, b, c))
        faces[m].append('f ' + ' '.join(corners))
    lines = ['# ' + h for h in header]
    lines += ['v %.5f %.5f %.5f' % x for x in vs]
    lines += ['vt %.5f %.5f' % x for x in ts]
    lines += ['vn %.4f %.4f %.4f' % x for x in ns]
    for m in order:
        lines.append('usemtl %s' % m)
        lines += faces[m]
    with open(path, 'w') as f:
        f.write('\n'.join(lines) + '\n')
