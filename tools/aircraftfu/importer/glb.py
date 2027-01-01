"""The glTF importer (.glb): the file's meshes, with the nodes' transforms applied, turned into game axes (x nose, y left, z up) and scaled to metres
by the told span. A glTF is y up; its nose is a settings choice ("nose": "+z", "-x", ...) or a guess (the shorter horizontal extent, the end with
more detail), and the report says which.

Its pieces are the connected pieces of each mesh, by shared positions: "plane#3". A surface that is welded into its wing (a glTF made as
one mesh) is cut out by a box in the settings, in metres in game axes from the middle of the model:

    "cut": { "aileron-left": [[[x0, y0, z0], [x1, y1, z1]]], "elevator": [box, box] }

Triangles are clipped to the box exactly, and both sides of each cut are capped, so the surface turns on its hinge with no hole in the wing.

The file's own PBR maps become the game's: the base colour (cut to 2048), the normal map with its green flipped (glTF's is OpenGL, ours is
DirectX), a height in its alpha from the colour, and a specular made from the roughness and metalness.
"""
import io, json, math, os, re, struct
import numpy as np

EXTENSIONS = ('.glb',)
SCALED = True                      # pieces() already gives metres: the told span has scaled them
MAX_TEXTURE = 2048
_cache = {}


def _read(path):
    data = open(path, 'rb').read()
    off, js, blob = 12, None, b''
    while off < len(data):
        n, kind = struct.unpack('<I4s', data[off:off + 8])
        chunk = data[off + 8:off + 8 + n]
        off += 8 + n
        if kind == b'JSON':
            js = json.loads(chunk)
        elif kind.startswith(b'BIN'):
            blob = chunk
    if js is None:
        raise SystemExit('aircraftfu: %s is not a glTF binary (no JSON chunk)' % path)
    return js, blob


_COMPONENTS = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
_WIDTH = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}


def _accessor(js, blob, i):
    a = js['accessors'][i]
    view = js['bufferViews'][a['bufferView']]
    dtype = np.dtype(_COMPONENTS[a['componentType']])
    width = _WIDTH[a['type']]
    start = view.get('byteOffset', 0) + a.get('byteOffset', 0)
    stride = view.get('byteStride') or dtype.itemsize * width
    if stride == dtype.itemsize * width:
        arr = np.frombuffer(blob, dtype, a['count'] * width, start)
    else:
        raw = np.frombuffer(blob, np.uint8, stride * a['count'], start).reshape(a['count'], stride)
        arr = raw[:, :dtype.itemsize * width].copy().view(dtype).reshape(-1)
    return arr.reshape(a['count'], width) if width > 1 else arr


def _local(node):
    if 'matrix' in node:
        return np.array(node['matrix'], float).reshape(4, 4).T
    t = np.array(node.get('translation', [0, 0, 0]), float)
    q = node.get('rotation', [0, 0, 0, 1])
    s = np.array(node.get('scale', [1, 1, 1]), float)
    x, y, z, w = q
    r = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                  [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                  [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
    m = np.eye(4)
    m[:3, :3] = r * s
    m[:3, 3] = t
    return m


def _load(path):
    """-> dict: js, blob, and the triangles in the glTF's own world (y up): pos (T,3,3), nrm (T,3,3), uv (T,3,2), mat (T,), mesh (T,)."""
    js, blob = _read(path)
    pos, nrm, uv, mat, mesh = [], [], [], [], []
    names = []

    def walk(i, parent):
        node = js['nodes'][i]
        m = parent @ _local(node)
        if 'mesh' in node:
            mi = node['mesh']
            for pr in js['meshes'][mi]['primitives']:
                if pr.get('mode', 4) != 4:
                    continue
                at = pr['attributes']
                p = _accessor(js, blob, at['POSITION']).astype(float)
                p = p @ m[:3, :3].T + m[:3, 3]
                if 'NORMAL' in at:
                    n = _accessor(js, blob, at['NORMAL']).astype(float) @ np.linalg.inv(m[:3, :3]).T
                    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
                else:
                    n = np.zeros_like(p)
                t = _accessor(js, blob, at['TEXCOORD_0']).astype(float) if 'TEXCOORD_0' in at else np.zeros((len(p), 2))
                idx = _accessor(js, blob, pr['indices']).astype(np.int64) if 'indices' in pr else np.arange(len(p))
                idx = idx[:len(idx) // 3 * 3].reshape(-1, 3)
                if np.linalg.det(m[:3, :3]) < 0:
                    idx = idx[:, ::-1]
                pos.append(p[idx]); nrm.append(n[idx]); uv.append(t[idx])
                mat.append(np.full(len(idx), pr.get('material', 0)))
                label = js['meshes'][mi].get('name') or node.get('name') or 'mesh%d' % mi
                mname = js['materials'][pr['material']].get('name') if 'material' in pr else None
                names.append(len(idx))
                mesh.append(np.full(len(idx), len(names) - 1))
                _load.labels.append(re.sub(r'[^A-Za-z0-9_-]+', '_', mname or label))
        for c in node.get('children', []):
            walk(c, m)
    _load.labels = []
    for s in js['scenes'][js.get('scene', 0)]['nodes']:
        walk(s, np.eye(4))
    return dict(js=js, blob=blob, pos=np.concatenate(pos), nrm=np.concatenate(nrm), uv=np.concatenate(uv), mat=np.concatenate(mat),
                mesh=np.concatenate(mesh), labels=list(_load.labels))


def _axes(world, setting, notes):
    """The rotation from glTF world to game axes. -> a 3x3 matrix M with game = world @ M.T, and a note on how the nose was chosen."""
    up = np.array([0.0, 1.0, 0.0])
    if setting:
        sign = -1.0 if setting.startswith('-') else 1.0
        axis = 'xyz'.index(setting.lstrip('+-').lower())
        ahead = np.zeros(3); ahead[axis] = sign
        how = 'told: the nose is %s of the file' % setting
    else:
        p = world.reshape(-1, 3)
        ext = p.max(axis=0) - p.min(axis=0)
        axis = 0 if ext[0] < ext[2] else 2                   # a biplane's span is its longer horizontal extent
        c = p[:, axis]
        lo, hi = c.min(), c.max()
        front = (c > hi - 0.25 * (hi - lo)).sum()
        back = (c < lo + 0.25 * (hi - lo)).sum()
        ahead = np.zeros(3); ahead[axis] = 1.0 if front >= back else -1.0
        how = 'guessed: the nose is %s%s of the file (the shorter horizontal extent, %.2f against %.2f, and the end with more vertices)' % (
            '+' if ahead[axis] > 0 else '-', 'xyz'[axis], ext[axis], ext[2 - axis])
    left = np.cross(up, ahead)
    return np.array([ahead, left, up]), how


def _model(path, settings):
    key = (path, json.dumps(settings.get('nose')), json.dumps(settings.get('cut')), settings.get('span'))
    if key in _cache:
        return _cache[key]
    notes = settings.setdefault('notes', [])
    d = _load(path)
    M, how = _axes(d['pos'], settings.get('nose'), notes)
    notes.append('axes ' + how)
    game = lambda a: a @ M.T
    pos, nrm = game(d['pos']), game(d['nrm'])
    # scale to metres from the told span, along y
    ys = pos[:, :, 1].max() - pos[:, :, 1].min()
    span = settings.get('span')
    scale = 1.0
    if span:
        scale = span / ys
        notes.append('scaled by %.4f: the model is %.2f across, the span told is %g m' % (scale, ys, span))
    elif ys < 3 or ys > 60:
        notes.append('WARNING: the model is %.2f across and no span is told: tell it' % ys)
    pos = pos * scale
    lo, hi = pos.reshape(-1, 3).min(axis=0), pos.reshape(-1, 3).max(axis=0)
    pos = pos - (lo + hi) / 2
    T = len(pos)
    # connected pieces by shared positions, within a mesh
    key3 = np.round(pos.reshape(-1, 3) / 1e-4).astype(np.int64)
    _, ids = np.unique(key3, axis=0, return_inverse=True)
    ids = ids.reshape(-1).reshape(T, 3)
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    nv = ids.max() + 1
    rows = np.concatenate([ids[:, 0], ids[:, 1], ids[:, 2]])
    cols = np.concatenate([ids[:, 1], ids[:, 2], ids[:, 0]])
    n, lab = connected_components(coo_matrix((np.ones(len(rows)), (rows, cols)), shape=(nv, nv)), directed=False)
    comp = lab[ids[:, 0]]
    tris = dict(pos=pos, nrm=nrm, uv=d['uv'], mat=d['mat'], label=np.array(d['labels'])[d['mesh']], comp=comp)
    names = {}
    order = np.argsort(-np.bincount(comp))
    per_label = {}
    for c in order:
        if not (comp == c).any():
            continue
        label = tris['label'][np.argmax(comp == c)]
        per_label[label] = per_label.get(label, 0) + 1
        names[c] = '%s#%d' % (label, per_label[label])
    tris['name'] = np.array([names[c] for c in comp])
    model = dict(d=d, t=tris, scale=scale)
    _cut(model, settings, notes)
    _cache[key] = model
    return model


# --- cutting a surface out of its wing by a box -----------------------------------------------------------------------------------------

def _clip_poly(poly, axis, value, keep_greater):
    """Sutherland-Hodgman against one plane. poly: list of (pos, nrm, uv) tuples of arrays. -> the part on the kept side."""
    out = []
    def inside(v):
        return v[0][axis] >= value if keep_greater else v[0][axis] <= value
    for i in range(len(poly)):
        a, b = poly[i], poly[(i + 1) % len(poly)]
        ia, ib = inside(a), inside(b)
        if ia:
            out.append(a)
        if ia != ib:
            t = (value - a[0][axis]) / (b[0][axis] - a[0][axis])
            out.append(tuple(x + t * (y - x) for x, y in zip(a, b)))
    return out


def _split_box(tri, lo, hi):
    """One triangle against a box -> (inside polygons, outside polygons): each a list of vertex lists."""
    inside, outside = [list(tri)], []
    for axis in range(3):
        for value, greater in ((lo[axis], True), (hi[axis], False)):
            nxt = []
            for poly in inside:
                keep = _clip_poly(poly, axis, value, greater)
                drop = _clip_poly(poly, axis, value, not greater)
                if len(keep) >= 3:
                    nxt.append(keep)
                if len(drop) >= 3:
                    outside.append(drop)
            inside = nxt
    return inside, outside


def _fan(poly):
    return [[poly[0], poly[i], poly[i + 1]] for i in range(1, len(poly) - 1)]


def _cap(tris_pos, planes, outward_sign):
    """Cap an open section lying in the planes of a box: the part's boundary edges on a plane, chained into loops and fanned from their middle.
    tris_pos: (T,3,3) positions; planes: [(axis, value, outward direction sign)]. -> cap triangles (positions, normals, uv-less) as arrays."""
    caps = []
    key = lambda p: tuple(np.round(p * 1e5).astype(np.int64))
    edges = {}
    for t in tris_pos:
        for i in range(3):
            a, b = t[i], t[(i + 1) % 3]
            k = (key(a), key(b))
            edges[k] = (a, b)
    for axis, value, sign in planes:
        boundary = []
        for (ka, kb), (a, b) in edges.items():
            if (kb, ka) in edges:
                continue
            if abs(a[axis] - value) < 1e-5 and abs(b[axis] - value) < 1e-5:
                boundary.append((a, b))
        # chain
        nxt = {key(a): (a, b) for a, b in boundary}
        seen = set()
        for start in list(nxt):
            if start in seen:
                continue
            loop, k = [], start
            while k in nxt and k not in seen:
                seen.add(k)
                a, b = nxt[k]
                loop.append(a)
                k = key(b)
            if len(loop) < 3:
                continue
            c = np.mean(loop, axis=0)
            normal = np.zeros(3); normal[axis] = sign * outward_sign
            for i in range(len(loop)):
                tri = np.array([loop[i], loop[(i + 1) % len(loop)], c])
                g = np.cross(tri[1] - tri[0], tri[2] - tri[0])
                if np.dot(g, normal) < 0:
                    tri = tri[[0, 2, 1]]
                caps.append((tri, normal))
    return caps


def _cut(model, settings, notes):
    cuts = settings.get('cut') or {}
    if not cuts:
        return
    t = model['t']
    for stem, boxes in cuts.items():
        pieces_in = []
        for box in boxes:
            only = None
            if isinstance(box, dict):                                   # {"box": [lo, hi], "in": "regex over the piece's name"}
                only, box = box.get('in'), box['box']
            lo, hi = np.array(box[0], float), np.array(box[1], float)
            T = len(t['pos'])
            # triangles whose bounds touch the box
            tlo, thi = t['pos'].min(axis=1), t['pos'].max(axis=1)
            near = np.all(thi >= lo, axis=1) & np.all(tlo <= hi, axis=1)
            if only:
                near &= np.array([bool(re.search(only, n)) for n in t['name']])
            if not near.any():
                notes.append('WARNING: the box of %s holds no part of the model' % stem)
                continue
            keep = {k: [] for k in ('pos', 'nrm', 'uv', 'mat', 'label', 'comp', 'name')}
            ins = {k: [] for k in keep}
            def add(into, poly, i, name=None):
                for tri in _fan(poly):
                    into['pos'].append([v[0] for v in tri]); into['nrm'].append([v[1] for v in tri]); into['uv'].append([v[2] for v in tri])
                    into['mat'].append(t['mat'][i]); into['label'].append(t['label'][i]); into['comp'].append(t['comp'][i])
                    into['name'].append(name or t['name'][i])
            keepmask = ~near
            for i in np.nonzero(near)[0]:
                tri = [(t['pos'][i][k], t['nrm'][i][k], t['uv'][i][k]) for k in range(3)]
                inside, outside = _split_box(tri, lo, hi)
                for poly in inside:
                    add(ins, poly, i, stem)
                for poly in outside:
                    add(keep, poly, i)
            inner = np.array(ins['pos']).reshape(-1, 3, 3)
            outer = np.array(keep['pos']).reshape(-1, 3, 3) if keep['pos'] else np.zeros((0, 3, 3))
            if not len(inner):
                notes.append('WARNING: the box of %s holds no triangle' % stem)
                continue
            # caps: the cut's faces, each side's own, facing away from what it closes
            planes = []
            for axis in range(3):
                planes.append((axis, lo[axis], -1.0)); planes.append((axis, hi[axis], 1.0))
            mat0 = ins['mat'][0]; label0 = ins['label'][0]; comp0 = ins['comp'][0]
            uv0 = np.mean(np.array(ins['uv']).reshape(-1, 2), axis=0)
            capped = []
            nout = len(keep['name'])
            for part, sign, dest, name in ((inner, 1.0, ins, stem), (outer, -1.0, keep, None)):
                if not len(part):
                    continue
                for tri, normal in _cap(part, planes, sign):
                    dest['pos'].append(list(tri)); dest['nrm'].append([normal] * 3); dest['uv'].append([uv0] * 3)
                    dest['mat'].append(mat0); dest['label'].append(label0); dest['comp'].append(comp0)
                    dest['name'].append(name or (max(set(keep['name'][:nout]), key=keep['name'][:nout].count) if nout else 'cap')); capped.append(1)
            for k in keep:
                keep[k] = np.array(keep[k]) if k not in ('pos', 'nrm', 'uv') else np.array(keep[k]).reshape(-1, 3, 3 if k != 'uv' else 2)
            for k in ins:
                ins[k] = np.array(ins[k]) if k not in ('pos', 'nrm', 'uv') else np.array(ins[k]).reshape(-1, 3, 3 if k != 'uv' else 2)
            # outer caps that were named 'cap' take the name of the component they closed
            for k in t:
                parts = [t[k][keepmask]]
                if len(keep['pos']):
                    parts.append(keep[k])
                parts.append(ins[k])
                t[k] = np.concatenate(parts)
            notes.append('%s cut out by a box: %d triangles inside it, capped on both sides' % (stem, len(ins['pos'])))


# --- the interface ---------------------------------------------------------------------------------------------------------------------

def pieces(path, settings):
    from importer import Piece
    m = _model(path, settings)
    t = m['t']
    out = []
    for name in dict.fromkeys(t['name']):
        sel = t['name'] == name
        p = t['pos'][sel].reshape(-1, 3)
        path_ = '%s/%s' % (t['label'][sel][0], name)
        out.append(Piece(name, path_, int(sel.sum()), tuple(p.min(axis=0)), tuple(p.max(axis=0)), None))
    return out


def animations(path, settings):
    return []


def convert(path, out, name, assign, settings):
    """Writes <name>.obj, one OBJ for each assigned part (the propeller's at its hub), and each material's textures and .mat."""
    from PIL import Image
    m = _model(path, settings)
    t, d = m['t'], m['d']
    drops = [re.compile(r) for r in settings.get('drop', [])]
    pc = pieces(path, settings)
    pathof = {p.name: p.path for p in pc}
    keep = np.array([not any(r.search(pathof[n]) for r in drops) for n in t['name']])
    pk = t['pos'][keep].reshape(-1, 3)
    centre = (pk.min(axis=0) + pk.max(axis=0)) / 2
    group = np.full(len(t['pos']), '', dtype=object)
    for stem, regex in assign.items():
        r = re.compile(regex)
        for n in dict.fromkeys(t['name']):
            if r.search(pathof[n]):
                group[t['name'] == n] = stem
    prop_mid = None
    if 'propeller' in assign:
        p = t['pos'][(group == 'propeller') & keep].reshape(-1, 3)
        prop_mid = (p.min(axis=0) + p.max(axis=0)) / 2
    materials = {}

    def mat_name(i):
        label = d['js']['materials'][i].get('name') or 'material%d' % i
        return re.sub(r'[^a-z0-9_-]+', '_', label.lower())

    def write(stem, mask, shift):
        v, vt, vn, faces = {}, {}, {}, []
        for mi in sorted(set(t['mat'][mask])):
            faces.append('usemtl aircraft/%s/%s' % (name, mat_name(mi)))
            materials[mi] = True
            for i in np.nonzero(mask & (t['mat'] == mi))[0]:
                corner = []
                for k in (0, 2, 1):                                   # the OBJ's v X Z Y mirrors the winding
                    p = t['pos'][i][k] - shift
                    n = t['nrm'][i][k]
                    u = t['uv'][i][k]
                    a = v.setdefault('%.5f %.5f %.5f' % (p[0], p[2], p[1]), len(v) + 1)
                    b = vt.setdefault('%.5f %.5f' % (u[0], 1 - u[1]), len(vt) + 1)
                    c = vn.setdefault('%.5f %.5f %.5f' % (n[0], n[2], n[1]), len(vn) + 1)
                    corner.append('%d/%d/%d' % (a, b, c))
                faces.append('f ' + ' '.join(corner))
        text = ['# %s of %s from %s by aircraftfu importer/glb.py' % (stem, name, os.path.basename(path))] + ['v ' + k for k in v] + \
               ['vt ' + k for k in vt] + ['vn ' + k for k in vn] + faces
        open(os.path.join(out, stem + '.obj'), 'w').write('\n'.join(text).replace('-0.00000', '0.00000') + '\n')

    rest = keep & (group == '')
    write(name, rest, centre)
    for stem in assign:
        mask = keep & (group == stem)
        if not mask.any():
            continue
        write(stem, mask, prop_mid if stem == 'propeller' else centre)
    _textures(d, out, name, sorted(materials), mat_name, settings)
    settings.setdefault('notes', []).append('the model carries its own crew and guns as written (drop pieces in the settings to leave them out)'
                                           if not drops else 'dropped by the settings: %s' % ', '.join(settings.get('drop', [])))


def _texture(d, index):
    from PIL import Image
    tex = d['js']['textures'][index]
    img = d['js']['images'][tex['source']]
    view = d['js']['bufferViews'][img['bufferView']]
    return Image.open(io.BytesIO(d['blob'][view.get('byteOffset', 0):view.get('byteOffset', 0) + view['byteLength']]))


def _textures(d, out, name, mats, mat_name, settings):
    from PIL import Image
    from importer import maps
    notes = settings.setdefault('notes', [])
    for mi in mats:
        m = d['js']['materials'][mi]
        base = mat_name(mi)
        pbr = m.get('pbrMetallicRoughness', {})
        if 'baseColorTexture' in pbr:
            img = _texture(d, pbr['baseColorTexture']['index']).convert('RGBA')
            size = img.size
            if max(size) > MAX_TEXTURE:
                img = img.resize((MAX_TEXTURE * size[0] // max(size), MAX_TEXTURE * size[1] // max(size)), Image.LANCZOS)
                notes.append('%s: base colour cut from %dx%d to %dx%d' % (base, size[0], size[1], img.size[0], img.size[1]))
        else:
            c = [int(round(255 * x)) for x in pbr.get('baseColorFactor', [1, 1, 1, 1])]
            img = Image.new('RGBA', (16, 16), tuple(c))
        alpha = img.getchannel('A').getextrema()[0] < 250
        (img if alpha else img.convert('RGB')).save(os.path.join(out, base + '.png'))
        mat = '{\n\tdiffusemap aircraft/%s/%s\n\troughness 0\n\tspecularity 4\n' % (name, base)
        if alpha:
            mat = mat.rstrip('\n') + '\n\tsurface "alpha_test"\n\talpha_test 0.5\n'
        maps.from_source(out, base, img.convert('RGB'),
                         _texture(d, m['normalTexture']['index']) if 'normalTexture' in m else None,
                         _texture(d, pbr['metallicRoughnessTexture']['index']) if 'metallicRoughnessTexture' in pbr else None, notes,
                         factors=(pbr.get('metallicFactor', 1.0 if 'metallicRoughnessTexture' in pbr else 0.0),
                                  pbr.get('roughnessFactor', 1.0 if 'metallicRoughnessTexture' in pbr else 0.5)))
        mat += '\tnormalmap aircraft/%s/%s_norm\n\tspecularmap aircraft/%s/%s_spec\n}\n' % (name, base, name, base)
        open(os.path.join(out, base + '.mat'), 'w').write(mat)
