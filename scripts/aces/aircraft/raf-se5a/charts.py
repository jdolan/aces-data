#!/usr/bin/env python3
"""Lays four places of the S.E.5a out afresh, where the source's texture coordinates were wrong.

    python3 -I -B scripts/aces/aircraft/raf-se5a/charts.py [directory]

- The decking ahead of the cockpit wore the fuselage's side view, seen edge on: its top had a tenth of the texels
  across that it had along, and every mark on it was a streak. It is unrolled now, on sheet that no face used.
- The decking aft of the cockpit wore the same, and its stringers drew as a ladder down the spine. It is laid out from
  above.
- The upper wing's edge about the cut-out over the cockpit: each face lay by itself, turned its own way, on a few
  texels of the underside. It is one strip now, unrolled from end to end, in the upper surface's dope.
- The tops of the undercarriage's front legs wore gunsteel where the rest of each leg is spruce.

Only texture coordinates, materials and paint change; no corner moves. The far models take the same. Before relief.py,
which draws the new charts' normal and specular maps from where they lie. Run again it changes nothing.
"""
import glob, hashlib, json, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage

DIRECTORY = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..',
                         'target', 'aces', 'models', 'aircraft', 'raf-se5a')
SIZE = 2048
SKIN, COWL = 'aircraft/raf-se5a/texture', 'aircraft/raf-se5a/texture_cowl'
STEEL, WOOD = ('aircraft/common/gunsteel', 'aircraft/raf-se5a/gunsteel'), 'aircraft/common/spruce'
PAD = 14                                        # texels painted past a chart's edges, for the smaller mipmaps

# The decking: x from its after edge to the nose, and its arc either side of the middle, by |z|.
DECK_DENSITY = 275.0
DECK_X = (0.48, 2.91)
SECTION = np.array(((0.0, 0.556), (0.051, 0.551), (0.099, 0.537), (0.144, 0.514), (0.183, 0.484)))
ARC = np.concatenate(([0], np.cumsum(np.hypot(*np.diff(SECTION, axis=0).T))))
DECK_AT = (1366.0, 1676.0)                      # the texel of its after edge, on the middle line

# The cut-out's edge, as the wing's outline turns about it: x, z from the left wing's side to the right's.
CUT = np.array(((0.633, 0.479), (0.835, 0.479), (0.964, 0.359), (1.043, 0.288),
                (1.043, -0.288), (0.964, -0.359), (0.835, -0.479), (0.633, -0.479)))
CUT_S = np.concatenate(([0], np.cumsum(np.hypot(*np.diff(CUT, axis=0).T))))
CUT_DENSITY = 420.0
CUT_Y = (0.955, 1.045)
CUT_AT = (1366.0, 1770.0)                       # the texel of its left end, at the top


# The decking aft, a cone from the cockpit to the tail, seen from above; z and y of its section at either end.
AFT_DENSITY = 290.0
AFT_X = (-2.711, -0.416)
AFT_FORE = np.array(((0.0, 0.509), (0.049, 0.504), (0.095, 0.493), (0.137, 0.474), (0.175, 0.450), (0.206, 0.419), (0.228, 0.385)))
AFT_TAIL = (0.0241, 0.222, 0.211)               # its half width there, and its y at the middle and the edge
AFT_AT = (1366.0, 1912.0)


def deck_rect():
    """The decking's chart, as columns and rows."""
    half = ARC[-1] * DECK_DENSITY
    return DECK_AT[0], DECK_AT[0] + (DECK_X[1] - DECK_X[0]) * DECK_DENSITY, DECK_AT[1] - half, DECK_AT[1] + half


def aft_rect():
    half = AFT_FORE[-1, 0] * AFT_DENSITY
    return AFT_AT[0], AFT_AT[0] + (AFT_X[1] - AFT_X[0]) * AFT_DENSITY, AFT_AT[1] - half, AFT_AT[1] + half


def cut_rect():
    return CUT_AT[0], CUT_AT[0] + CUT_S[-1] * CUT_DENSITY, CUT_AT[1], CUT_AT[1] + (CUT_Y[1] - CUT_Y[0]) * CUT_DENSITY


def within(rect, margin=PAD):
    """A mask of the sheet's texels in a chart's rectangle, and `margin` past it."""
    rows, columns = np.mgrid[0:SIZE, 0:SIZE]
    return ((columns >= rect[0] - margin) & (columns < rect[1] + margin)
            & (rows >= rect[2] - margin) & (rows < rect[3] + margin))


def deck_uv(p):
    arc = np.sign(p[:, 2]) * np.interp(np.abs(p[:, 2]), SECTION[:, 0], ARC)
    return DECK_AT[0] + (p[:, 0] - DECK_X[0]) * DECK_DENSITY, DECK_AT[1] + arc * DECK_DENSITY


def cut_uv(p):
    best, at = np.full(len(p), np.inf), np.zeros(len(p))
    for a, b, s in zip(CUT[:-1], CUT[1:], CUT_S):
        d = b - a
        length = np.linalg.norm(d)
        t = np.clip((p[:, [0, 2]] - a) @ d / length, 0, length)
        off = np.linalg.norm(p[:, [0, 2]] - a - t[:, None] * d / length, axis=1)
        at, best = np.where(off < best, s + t, at), np.minimum(off, best)
    return CUT_AT[0] + at * CUT_DENSITY, CUT_AT[1] + (CUT_Y[1] - p[:, 1]) * CUT_DENSITY


def chart(p, material):
    """What a face becomes: its new material and its corners' place on it, or None where it stays."""
    normal = np.cross(p[1] - p[0], p[2] - p[0])
    length = np.linalg.norm(normal)
    if length < 1e-10:
        return None
    n = normal / length
    x, y, z = p.T
    if material in (SKIN, COWL):
        if (x.min() > DECK_X[0] and x.max() < DECK_X[1] and y.min() > 0.44 and y.max() < 0.64
                and np.abs(z).max() < 0.186 and n[1] > 0.55):
            c, r = deck_uv(p)
            return material, np.stack((c / SIZE, 1 - r / SIZE), 1)
        if (x.min() > AFT_X[0] and x.max() < AFT_X[1] and y.min() > 0.20 and y.max() < 0.51
                and np.abs(z).max() < 0.23 and n[1] > 0.53):
            c, r = AFT_AT[0] + (x - AFT_X[0]) * AFT_DENSITY, AFT_AT[1] + z * AFT_DENSITY
            return material, np.stack((c / SIZE, 1 - r / SIZE), 1)
        if (x.min() > 0.62 and x.max() < 1.05 and y.min() > 0.95 and y.max() < 1.05 and np.abs(z).max() < 0.485
                and abs(n[1]) < 0.3 and (n[0] < -0.5 or n[2] * z.mean() < -0.5 * abs(z.mean()))):
            c, r = cut_uv(p)
            return SKIN, np.stack((c / SIZE, 1 - r / SIZE), 1)
    if material in STEEL and x.min() > 1.77 and x.max() < 1.91 and y.max() < -0.37 and y.min() > -0.64:
        if np.abs(z).min() > 0.21 and np.abs(z).max() < 0.345:
            # the grain runs down the leg, a metre to four widths of the wood, on from the leg below
            return WOOD, np.stack((1.59 + 4.0 * (y + 0.624) / 0.9195, 0.05 + 0.9 * (x - 1.784) / 0.117), 1)
    return None


def lay(path):
    """Lays one OBJ's faces out. Returns how many changed."""
    with open(path) as f:
        lines = f.read().split('\n')
    V = np.array([[float(a) for a in l.split()[1:4]] for l in lines if l.startswith('v ')])
    T = [[float(a) for a in l.split()[1:3]] for l in lines if l.startswith('vt ')]
    count, fresh, index, wood, material, moved = len(T), [], {}, [], None, 0
    for k, line in enumerate(lines):
        if line.startswith('usemtl '):
            material = line.split()[1]
        if not line.startswith('f '):
            continue
        corners = [c.split('/') for c in line.split()[1:]]
        found = chart(V[[int(c[0]) - 1 for c in corners]], material)
        if not found:
            continue
        to, uv = found
        if to == material and np.abs(uv - [T[int(c[1]) - 1] for c in corners]).max() < 2e-5:
            continue
        for c, t in zip(corners, uv):
            text = 'vt %.6f %.6f' % tuple(t)
            if text not in index:
                fresh.append(text)
                index[text] = count + len(fresh)
            c[1] = str(index[text])
        face = 'f ' + ' '.join('/'.join(c) for c in corners)
        if to == material:
            lines[k] = face
        else:
            lines[k] = None
            wood.append(face)
        moved += 1
    if not moved:
        return 0
    last = max(k for k, l in enumerate(lines) if l and l.startswith('vt '))
    group = next((k for k, l in enumerate(lines) if l == 'usemtl ' + WOOD), None)
    out = []
    for k, line in enumerate(lines):
        if line is not None:
            out.append(line)
        if k == last:
            out += fresh
        if k == group:
            out += wood
    if wood and group is None:
        out = [l for l in out if l] + ['usemtl ' + WOOD] + wood + ['']
    with open(path, 'w') as f:
        f.write('\n'.join(out))
    return moved


def sample(image, c, r):
    return np.stack([ndimage.map_coordinates(image[..., i], [r - 0.5, c - 0.5], order=1, mode='nearest')
                     for i in range(3)], -1)


def side(x, y, right):
    """Where the fuselage's side view shows a place, as columns and rows."""
    if right:
        u = np.interp(x, (-2.71, 0.513, 1.846, 2.908), (0.851, 0.382, 0.188, 0.105))
        v = 0.935 + (y - 0.518) * 0.1455
    else:
        u = np.interp(x, (-2.71, 0.513, 1.846, 2.908), (0.022, 0.492, 0.686, 0.769))
        v = 0.749 + (y - 0.518) * 0.1455
    return np.broadcast_arrays(u * SIZE, (1 - v) * SIZE)


def paint(image):
    """The charts' paint, from what lies beside them."""
    out = image.copy()
    smooth = np.stack([ndimage.gaussian_filter(image[..., i], 12) for i in range(3)], -1)
    grain = image - smooth

    mask = within(deck_rect())
    rows, columns = np.nonzero(mask)
    x = np.clip(DECK_X[0] + (columns + 0.5 - DECK_AT[0]) / DECK_DENSITY, DECK_X[0] + 0.035, DECK_X[1] - 0.012)
    arc = (rows + 0.5 - DECK_AT[1]) / DECK_DENSITY
    inward = np.clip(ARC[-1] - np.abs(arc), 0, None)            # from the chart's edge to the middle
    halves = []
    for right in (False, True):
        # the colour is the side's just under the edge, all along; the cloth's own unevenness is the side's lower down
        tone = np.mean([sample(image, *side(x, y, right)) for y in np.linspace(0.440, 0.478, 9)], 0)
        # down it and up again, no lower than where A8898's red ends over the exhaust
        rough = sample(grain, *side(x, 0.300 + np.abs(0.1 - inward % 0.2), right))
        reach = np.where(x > 1.7, 2.5, 7.0)[:, None]                   # the engine's panels are smooth
        rough = np.clip(rough, -reach, reach)
        near = sample(image, *side(x, 0.482 - np.minimum(inward, 0.04), right))
        w = np.clip(inward / 0.03, 0, 1)[:, None]
        halves.append(near * (1 - w) + (tone + rough) * w)
    w = np.clip(0.5 + arc / 0.06, 0, 1)[:, None]
    out[mask] = halves[0] * (1 - w) + halves[1] * w

    # the decking aft takes the side's paint at its own height, so that a band slants across it as it did
    mask = within(aft_rect())
    rows, columns = np.nonzero(mask)
    x = np.clip(AFT_X[0] + (columns + 0.5 - AFT_AT[0]) / AFT_DENSITY, AFT_X[0] + 0.01, AFT_X[1] - 0.005)
    z = (rows + 0.5 - AFT_AT[1]) / AFT_DENSITY
    t = (x - AFT_X[0]) / (AFT_X[1] - AFT_X[0])
    f = np.clip(np.abs(z) / (AFT_TAIL[0] + t * (AFT_FORE[-1, 0] - AFT_TAIL[0])), 0, 1)
    tail = AFT_TAIL[2] + (AFT_TAIL[1] - AFT_TAIL[2]) * np.sqrt(1 - f * f)
    y = tail * (1 - t) + t * np.interp(f * AFT_FORE[-1, 0], AFT_FORE[:, 0], AFT_FORE[:, 1])
    halves = [np.mean([sample(image, *side(x, y - d, right)) for d in (0.010, 0.014, 0.018)], 0) for right in (False, True)]
    w = np.clip(0.5 + z / 0.02, 0, 1)[:, None]
    rng = np.random.default_rng(5)
    uneven = ndimage.gaussian_filter(rng.standard_normal((SIZE, SIZE)), (5, 11))
    out[mask] = halves[0] * (1 - w) + halves[1] * w + 2.0 * (uneven / uneven.std())[mask][:, None]

    mask = within(cut_rect())
    rows, columns = np.nonzero(mask)
    s = np.clip((columns + 0.5 - CUT_AT[0]) / CUT_DENSITY, 0.002, CUT_S[-1] - 0.002)
    k = np.clip(np.searchsorted(CUT_S, s) - 1, 0, len(CUT) - 2)
    d = (CUT[k + 1] - CUT[k]) / np.linalg.norm(CUT[k + 1] - CUT[k], axis=1)[:, None]
    place = CUT[k] + (s - CUT_S[k])[:, None] * d
    # into the wing, off its own dark rim: the upper surface's dope
    down = 0.07 + np.clip((rows + 0.5 - CUT_AT[1]) / CUT_DENSITY, 0, 0.09)
    into = np.stack((-d[:, 1], d[:, 0]), 1)
    place = place + down[:, None] * into
    out[mask] = sample(image, (0.3312 - 0.0791 * place[:, 1]) * SIZE, (1 - (0.545 + 0.0791 * (place[:, 0] - 1.564))) * SIZE)
    return out


def digest(path):
    with open(path, 'rb') as f:
        return hashlib.sha1(f.read()).hexdigest()


def main():
    directory = sys.argv[1] if len(sys.argv) > 1 else DIRECTORY
    moved = {os.path.basename(p): lay(p) for p in sorted(glob.glob(os.path.join(directory, '*.obj')))}
    print('laid out afresh:', {k: n for k, n in moved.items() if n})

    stamp_path = os.path.join(directory, 'relief.json')
    stamp = json.load(open(stamp_path)) if os.path.exists(stamp_path) else {}
    charted = stamp.setdefault('charts', {})
    for path in sorted(glob.glob(os.path.join(directory, 'texture.jpg')) + glob.glob(os.path.join(directory, 'texture-*.jpg'))):
        skin = os.path.basename(path)[:-4]
        was = digest(path)
        if charted.get(skin) == was:
            continue
        image = np.asarray(Image.open(path).convert('RGB')).astype(np.float32)
        Image.fromarray(np.clip(paint(image) + 0.5, 0, 255).astype(np.uint8)).save(path, quality=95, subsampling=0)
        charted[skin] = digest(path)
        if stamp.get(skin) == was:
            stamp[skin] = charted[skin]             # relief.py's shade is in it still
    with open(stamp_path, 'w') as f:
        json.dump(stamp, f, indent=1, sort_keys=True)
        f.write('\n')


if __name__ == '__main__':
    main()
