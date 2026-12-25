#!/usr/bin/env python3
"""
Smooths the Albatros B.II's cowl, and gives its fin the fabric's material.

The cowl's faces carry a normal each, so that the sun lights it as facets: every corner takes the mean of the normals
of the cowl's faces that meet at it, those within 50 degrees of its own (a crease stays a crease). The fin is fabric
(Malmen's Sk 1), but lies on the fuselage's part of the sheet and so took the fuselage's material: its faces, those of
tail.obj's fuselage material that stand above the fuselage, go to the tail's.

    smooth.py

Run it after shared.py, with Python's -I; needs numpy. Run again it changes nothing.
"""
import glob, os, sys
import numpy as np

FOLDER = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..',
                                       'target', 'aces', 'models', 'aircraft', 'albatros-b2'))
COWL = 'aircraft/albatros-b2/cowl'
FUSELAGE, TAIL = 'aircraft/albatros-b2/texture_fuselage', 'aircraft/albatros-b2/texture_tail'
CREASE = np.cos(np.radians(50.0))
MARK = '# acleather.py'


def smooth(path):
    lines = open(path).read().split('\n')
    end = next((i for i, l in enumerate(lines) if l.startswith(MARK)), len(lines))
    v = np.array([[float(a) for a in l.split()[1:4]] for l in lines if l.startswith('v ')])
    vn = np.array([[float(a) for a in l.split()[1:4]] for l in lines if l.startswith('vn ')])
    faces, material = [], None                      # (line, corners) of the cowl
    for i, l in enumerate(lines[:end]):
        if l.startswith('usemtl '):
            material = l.split()[1]
        elif l.startswith('f ') and material == COWL:
            faces.append((i, [c.split('/') for c in l.split()[1:]]))
    if not faces or not len(vn):
        return 0
    normals, at = [], {}
    for k, (i, c) in enumerate(faces):
        q = v[[int(a[0]) - 1 for a in c]]
        n = np.cross(q[1] - q[0], q[2] - q[0])
        own = vn[int(c[0][2]) - 1]
        n = n if n @ own >= 0 else -n               # the faces wind either way: the face's own normal says which
        normals.append(n)                           # its length is twice the face's area: the mean is weighted by it
        for a in c:
            at.setdefault(tuple(np.round(v[int(a[0]) - 1], 4)), []).append(k)
    normals = np.array(normals)
    unit = normals / np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-12)
    fresh, changed = [], 0
    for k, (i, c) in enumerate(faces):
        for a in c:
            near = [j for j in at[tuple(np.round(v[int(a[0]) - 1], 4))] if unit[j] @ unit[k] > CREASE]
            n = normals[near].sum(0)
            n = n / max(np.linalg.norm(n), 1e-12)
            if np.abs(vn[int(a[2]) - 1] - n).max() > 2e-4:
                fresh.append('vn %.4f %.4f %.4f' % tuple(n))
                a[2] = str(len(vn) + len(fresh))
                changed += 1
        lines[i] = 'f ' + ' '.join('/'.join(a) for a in c)
    if fresh:
        last = max(i for i, l in enumerate(lines[:end]) if l.startswith('vn ')) + 1
        lines[last:last] = fresh
        open(path, 'w').write('\n'.join(lines))
    return changed


def fin(path):
    """tail.obj's faces of the fuselage's material above the fuselage, to the tail's material, in place."""
    lines = open(path).read().split('\n')
    v = [[float(a) for a in l.split()[1:4]] for l in lines if l.startswith('v ')]
    out, material, wearing, moved = [], None, None, 0
    for l in lines:
        if l.startswith('usemtl '):
            material = wearing = l.split()[1]
            out.append(l)
            continue
        if l.startswith('f ') and material in (FUSELAGE, TAIL):
            up = np.mean([v[int(c.split('/')[0]) - 1][1] for c in l.split()[1:]])
            want = TAIL if (material == TAIL or up > 0.45) else FUSELAGE
            if want != wearing:
                out.append('usemtl ' + want)
                wearing = want
                moved += material != want
        out.append(l)
    if moved:
        open(path, 'w').write('\n'.join(out))
    return moved


BELLY = 'aircraft/albatros-b2/belly'


def belly(path):
    """The fuselage's underside has no area on the sheet: its faces lie on the row of texels along each side's lower
    edge, which smears across it as bands. They go to a plain varnished plywood of their own, laid flat: a metre of
    the underside to the picture's width."""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
    import rewood
    body, rest = rewood.read_obj(path)
    v = [[float(a) for a in l.split()[1:4]] for l in body if l.startswith('v ')]
    vts = sum(l.startswith('vt ') for l in body)
    out, fresh, faces, material = [], [], [], None
    for l in body:
        if l.startswith('usemtl '):
            material = l.split()[1]
        elif l.startswith('f ') and material == FUSELAGE:
            c = [a.split('/') for a in l.split()[1:]]
            q = np.array([v[int(a[0]) - 1] for a in c])
            n = np.cross(q[1] - q[0], q[2] - q[0])
            if abs(n[1]) > 0.8 * np.linalg.norm(n) and q[:, 1].mean() < 0:
                for a, x in zip(c, q):
                    fresh.append('vt %.6f %.6f' % (x[0], x[2]))
                    a[1] = str(vts + len(fresh))
                faces.append('f ' + ' '.join('/'.join(a) for a in c))
                continue
        out.append(l)
    if faces:
        rewood.write_obj(path, out, rest, vts, fresh, {BELLY: faces})
    return len(faces)


def belly_material():
    """The underside's picture and maps: the fuselage's varnish (crosses.py), a little darker, with a faint grain
    along the fuselage and no relief; its shine is the fuselage's own, read from the skin's map."""
    from PIL import Image
    rng = np.random.default_rng(1914)
    grain = np.repeat(rng.normal(0, 1, (256, 1)), 256, 1)           # lines along u, which is along the fuselage
    grain = (grain + np.roll(grain, 1, 0) + np.roll(grain, -1, 0)) / 3
    rgb = np.array((150.0, 97.0, 50.0)) * 0.92 * (1 + 0.025 * grain)[..., None]
    Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).save(os.path.join(FOLDER, 'belly.jpg'), quality=92)
    Image.new('RGB', (256, 256), (128, 128, 255)).save(os.path.join(FOLDER, 'belly_norm.jpg'), quality=92)
    spec = Image.open(os.path.join(FOLDER, 'texture_spec.png')).convert('RGBA')
    w, h = spec.size
    at = np.asarray(spec.crop((int(0.45 * w), int(0.28 * h), int(0.55 * w), int(0.32 * h))))      # the fuselage's side
    Image.new('RGBA', (256, 256), tuple(int(a) for a in np.median(at.reshape(-1, 4), 0))).save(os.path.join(FOLDER, 'belly_spec.png'))
    open(os.path.join(FOLDER, 'belly.mat'), 'w').write(
        '{\n\tdiffusemap %s\n\troughness 1\n\thardness 1\n\tspecularity 3.25\n\tnormalmap %s_norm\n\tspecularmap %s_spec\n}\n'
        % ((BELLY,) * 3))


def main():
    if sys.argv[1:] == ['mat']:       # after acsurfaces.py, which rewrites the .mat and makes the skin's maps
        return belly_material()
    n = sum(smooth(p) for p in sorted(glob.glob(os.path.join(FOLDER, '*.obj'))))
    print('%d faces of the underside to a plywood of their own' % sum(belly(os.path.join(FOLDER, f)) for f in ('albatros-b2.obj', 'tail.obj')))
    print("%d corners of the cowl smoothed, %d faces of the fin to the tail's material"
          % (n, fin(os.path.join(FOLDER, 'tail.obj'))))


if __name__ == '__main__':
    main()
