#!/usr/bin/env python3
"""
Gives a gun that wears a flat cut-out of a skin a metal of its own, in an aircraft's OBJs. Its faces move to
gunsteel, blued steel with grain, mapped across them, and those of its wooden grip to the aircraft's wood1. Its
convex edges are left light and its hollows dark in the vertex colours, as a gun wears.

    acgunmetal.py AIRCRAFT [MATERIAL]       MATERIAL is the gun's, `gun` unless named

Run with Python's -I; needs numpy, scipy and Pillow. Run it again and only the textures are written.
"""
import glob, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'target', 'aces', 'models')
TILE = 0.25                                     # metres to one repeat of the grain
STEEL, SHINE = (44.0, 48.0, 56.0), (108.0, 114.0, 126.0)
FINISH = dict(roughness=1.5, hardness=3.47, specularity=2.36)      # hardness and specularity as Jay set the gun's


def textures(folder, material):
    rng = np.random.default_rng(1915)
    noise = lambda sigma: (lambda a: (a - a.mean()) / a.std())(
        ndimage.gaussian_filter(rng.random((256, 256)), sigma, mode='wrap'))
    fine, broad = noise((0.8, 1.6)), noise(14)
    save = lambda a, name: Image.fromarray(np.clip(a, 0, 255).round().astype(np.uint8)).save(
        os.path.join(folder, name), quality=92)
    save(np.array(STEEL)[None, None] * (1 + 0.08 * fine + 0.025 * broad)[..., None], 'gunsteel.jpg')
    height = 0.3 * fine + 0.2 * noise(2.5)
    slope = lambda axis: (np.roll(height, -1, axis) - np.roll(height, 1, axis)) * 0.5
    n = np.dstack((-slope(1), slope(0), np.ones(height.shape)))
    save((n / np.linalg.norm(n, axis=2)[..., None] * 0.5 + 0.5) * 255, 'gunsteel_norm.jpg')
    shine = np.array(SHINE)[None, None] * (1 + 0.14 * fine + 0.04 * broad)[..., None]
    save(np.dstack((shine, 204 + 5 * broad)), 'gunsteel_spec.png')
    open(os.path.join(folder, 'gunsteel.mat'), 'w').write(
        '{\n\tdiffusemap %s/gunsteel\n\troughness %g\n\thardness %g\n\tspecularity %g\n}\n'
        % (material.rsplit('/', 1)[0], FINISH['roughness'], FINISH['hardness'], FINISH['specularity']))


def wear(v, faces):
    """Each vertex's shade: 1 on a sharp convex edge, less on a flat, least in a hollow."""
    weld = np.unique(np.round(v, 4), axis=0, return_inverse=True)[1].ravel()
    normals, edges = [], {}
    for f in faces:
        p = v[f]
        n = np.cross(p[1] - p[0], p[2] - p[0])
        normals.append(n / max(np.linalg.norm(n), 1e-12))
        for a, b in zip(f, f[1:] + f[:1]):
            key = tuple(sorted((int(weld[a]), int(weld[b]))))
            edges.setdefault(key, []).append(len(normals) - 1)
    middles = np.array([v[f].mean(0) for f in faces])
    out, hollow = np.zeros(weld.max() + 1), np.zeros(weld.max() + 1)
    for (a, b), beside in edges.items():
        if len(beside) != 2:
            continue
        i, j = beside
        turn = np.arccos(np.clip(normals[i] @ normals[j], -1, 1))
        # the file winds its faces reversed: a neighbour that lies along the normal is round a convex edge
        convex = normals[i] @ (middles[j] - middles[i]) > 0
        for k in (a, b):
            if convex:
                out[k] = max(out[k], turn)
            else:
                hollow[k] = max(hollow[k], turn)
    shade = 0.68 + 0.32 * np.clip(out / 1.1, 0, 1) - 0.22 * np.clip(hollow / 1.1, 0, 1)
    return shade[weld]


def main():
    aircraft, name = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else 'gun'
    folder = os.path.join(ROOT, 'aircraft', aircraft)
    gun = 'aircraft/%s/%s' % (aircraft, name)
    steel, wood = 'aircraft/%s/gunsteel' % aircraft, 'aircraft/%s/wood1' % aircraft
    textures(folder, gun)
    skin = None                                     # read for the first gun found: it goes with the gun's faces
    total = [0, 0]
    for path in sorted(glob.glob(os.path.join(folder, '*.obj'))):
        lines = open(path).read().split('\n')
        at = [k for k, l in enumerate(lines) if l.startswith('v ')]
        v = np.array([[float(a) for a in lines[k].split()[1:4]] for k in at])
        vt = [[float(a) for a in l.split()[1:3]] for l in lines if l.startswith('vt ')]
        kept, mine, material = [], [], None
        for line in lines:
            if line.startswith('usemtl '):
                material = line.split()[1]
            if line.startswith('f ') and material == gun:
                mine.append([c.split('/') for c in line.split()[1:]])
                continue
            kept.append(line)
        if not mine:
            continue
        if skin is None:
            file = next(os.path.join(folder, name + e) for e in ('.jpg', '.png')
                        if os.path.exists(os.path.join(folder, name + e)))
            skin = np.array(Image.open(file).convert('RGB'), float)
            h, w = skin.shape[:2]
        faces = [[int(c[0]) - 1 for c in corners] for corners in mine]
        shade = wear(v, faces)
        for i in sorted({i for f in faces for i in f}):
            s = lines[at[i]].split()
            if len(s) > 4:
                kept[kept.index(lines[at[i]])] = ' '.join(s[:4] + ['%.4g' % min(float(a) * shade[i], 1.0) for a in s[4:7]])
        groups, mapped = {steel: [], wood: []}, []
        for corners, f in zip(mine, faces):
            u, t = np.mean([vt[int(c[1]) - 1] for c in corners], axis=0)
            r, g, b = skin[int((1 - t % 1) * h) % h, int((u % 1) * w) % w]
            material = wood if r > 70 and r > 1.3 * g and g > b else steel
            p = v[f]
            across = np.abs(np.cross(p[1] - p[0], p[2] - p[0]))
            a, b = [i for i in range(3) if i != int(np.argmax(across))]
            for c, q in zip(corners, p):
                mapped.append('vt %.5f %.5f' % (q[a] / TILE, q[b] / TILE))
                c[1] = str(len(vt) + len(mapped))
            groups[material].append('f ' + ' '.join('/'.join(c) for c in corners))
        while kept and not kept[-1]:
            kept.pop()
        kept += mapped
        for material, fs in groups.items():
            if fs:
                kept += ['usemtl ' + material] + fs
        open(path, 'w').write('\n'.join(kept) + '\n')
        total[0] += len(groups[steel])
        total[1] += len(groups[wood])
    print('%d faces to gunsteel, %d to wood1' % tuple(total) if any(total) else 'the gun has its metal')


if __name__ == '__main__':
    main()
