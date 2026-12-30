"""A software picture of the assembled aircraft, from aircraft.json alone: the airframe, then every part it lists placed as the game places it (a
part's OBJ is in the airframe's coordinates; a propeller's is at its hub and is moved there). Side, top and front, z-buffered, flat shaded, each
part a colour of its own, so that a part left out shows as missing. -> the PNG's path."""
import json, os
import numpy as np
from PIL import Image
from importer import checks, settings

COLOURS = [(150, 150, 160), (230, 90, 70), (70, 160, 230), (90, 200, 110), (230, 190, 60), (180, 100, 220), (60, 200, 200), (240, 140, 180)]


def assemble(out):
    """-> [(name, triangles Nx3x3 in the airframe's coordinates)]: the airframe, each listed part, each propeller at its hub."""
    d = json.loads(settings.strip_comments(open(os.path.join(out, 'aircraft.json')).read()))
    name = os.path.basename(out.rstrip('/'))
    items = []

    def add(label, path, shift=(0, 0, 0)):
        if os.path.exists(path):
            v, f = checks.read_obj(path)
            if len(f):
                items.append((label, v[f] + np.array(shift)))
    add('airframe', os.path.join(out, name + '.obj'))

    def walk(parts):
        for p in parts:
            if p.get('model'):
                add(p['name'], os.path.join(out, p['model']))
            walk(p.get('parts', []))
    walk(d.get('parts', []))
    for k, p in enumerate(d['propellers']):
        add('propeller%d' % k, os.path.join(out, p['model'] + '.obj'), p['hub'])
    return items


def draw(items, path, size=700):
    allp = np.concatenate([t.reshape(-1, 3) for _, t in items])
    lo, hi = allp.min(axis=0), allp.max(axis=0)
    views = (('side', 0, 2, 1, 1), ('top', 0, 1, 2, 1), ('front', 1, 2, 0, 1))      # horizontal axis, vertical axis, depth axis
    sheet = Image.new('RGB', (size * 3, size), (220, 220, 220))
    for v, (label, hx, vy, dz, sg) in enumerate(views):
        img = np.full((size, size, 3), 220, np.uint8)
        zb = np.full((size, size), -1e9)
        span = max(hi[hx] - lo[hx], hi[vy] - lo[vy])
        sc = 0.9 * size / span
        for k, (name, tris) in enumerate(items):
            colour = np.array(COLOURS[k % len(COLOURS)], float)
            for t in tris:
                n = np.cross(t[1] - t[0], t[2] - t[0])
                ln = np.linalg.norm(n)
                if ln < 1e-12:
                    continue
                shade = 0.45 + 0.55 * abs(n[dz]) / ln
                xs = (t[:, hx] - lo[hx]) * sc + size * 0.05
                ys = size - ((t[:, vy] - lo[vy]) * sc + size * 0.05)
                if label == 'top':
                    ys = size - ys
                x0, x1 = int(max(xs.min(), 0)), int(min(xs.max(), size - 1))
                y0, y1 = int(max(ys.min(), 0)), int(min(ys.max(), size - 1))
                if x1 < x0 or y1 < y0:
                    continue
                gx, gy = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
                d = (xs[1] - xs[0]) * (ys[2] - ys[0]) - (xs[2] - xs[0]) * (ys[1] - ys[0])
                if abs(d) < 1e-9:
                    img_y = gy[0:1]
                    continue
                u = ((gx - xs[0]) * (ys[2] - ys[0]) - (xs[2] - xs[0]) * (gy - ys[0])) / d
                w = ((xs[1] - xs[0]) * (gy - ys[0]) - (gx - xs[0]) * (ys[1] - ys[0])) / d
                inside = (u >= -0.02) & (w >= -0.02) & (u + w <= 1.02)
                depth = (t[0, dz] + u * (t[1, dz] - t[0, dz]) + w * (t[2, dz] - t[0, dz])) * (1 if label != 'side' else -1)
                if label == 'top':
                    depth = -depth
                better = inside & (depth > zb[gy, gx])
                zb[gy[better], gx[better]] = depth[better]
                img[gy[better], gx[better]] = (colour * shade).astype(np.uint8)
        sheet.paste(Image.fromarray(img), (size * v, 0))
    sheet.save(path)
    return path


def make(out, path=None):
    items = assemble(out)
    path = path or os.path.join(out, 'assembled.png')
    draw(items, path)
    return path, [n for n, _ in items]
