#!/usr/bin/env python3
"""Gives an aces aircraft's cockpit rims leather of their own, as the Camel's padding has.

    acleather.py RECIPE [--maps-only]

The Camel's coaming is a padded roll of its own, in a tiling leather texture laid along it at about
5 cm a tile, with a normal map of its grain: up close it reads as leather, from afar as a dark ring.
Most other models have the roll, or a flat strip, but sample their livery's or their interior's
atlas for it: a patch of flat colour, red, copper or black, stretched around the roll. This moves the
rim's faces to a material of their own, `coaming`, gives them texture coordinates along the rim and
around it, and writes its leather: a generated grain (`leather`), not a photograph, the same for every
aircraft but for its colour.

The recipe (scripts/aces/surfaces/<aircraft>.py) holds RIMS, one per cockpit:

    RIMS = [dict(name='cockpit', material='interior', box=((x0, y0, z0), (x1, y1, z1)))]

A rim is every connected piece of the material's faces whose bounds lie within `box` (metres, in the
OBJ's own axes: x toward the nose, y up, z toward the left wing), give or take a centimetre, and span
at least half its length and breadth. Where the rim is joined to the walls about it, a FlightGear
model's source names it instead: `skin` and `objects` (a pattern of the AC3D objects, as the surfaces
recipe's rules match them) take the faces of the material that sample only that object's texels, and
no other object's. `colour`
(sRGB) on the recipe's LEATHER gives the aircraft its own leather; dark brown by default.

The texture coordinates run along the rim's centre line (u, its arc length) and around its cross-section
(v, the arc length of the section's outline, taken about its middle), in metres over TILE, so the grain
is the same size everywhere and continuous across the roll's faces. Each OBJ it rewrites keeps the
moved faces in a block at its end, after MARK, with the material each came from: a second run takes
them back and lays them out again, so a change here needs no fresh conversion. Run it after the model's
conversion and splits (acparts.py, acbreak.py, acsurfaces.py split), which append texture coordinates
after an OBJ's last; then acsurfaces.py build, whose MATERIALS take the coaming's values from COAMING.
"""
import argparse, glob, os, re, sys
import numpy as np
from PIL import Image
from scipy import ndimage
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import acmaterials as am
import acsurfaces

MARK = '# acleather.py: the cockpit rims, moved to their leather. Each rim\'s faces follow its "from" line.'
MATERIAL = 'coaming'
SIZE = 1024             # the leather textures' size
TILE = 0.10             # metres a tile spans: 0.1 mm a texel; the Camel's leather is 0.11
COLOUR = (50, 36, 29)   # dark brown, sRGB
TOLERANCE = 0.01


def fail(msg):
    sys.exit('acleather: ' + msg)

# ---------------------------------------------------------------------------------------------
# Leather


def worley(size, cells, seed, stretch=1.0, warp=0.0):
    """Cellular noise over a square that wraps, its cells `stretch` times longer along x than across
    and their edges wavering by about `warp` texels: at each texel, the distance in texels to its cell's
    point (F1, in the stretched measure), and to the edge it shares with the next cell, the bisector of
    the two points, as it lies in the texture."""
    rng = np.random.default_rng(seed)
    box = np.array([size / stretch, size])
    pts = rng.random((cells, 2)) * box
    tree = cKDTree(pts, boxsize=box)
    y, x = np.mgrid[0:size, 0:size].astype(np.float64) + 0.5
    if warp:
        # Wavering cracks: the texels' places pushed about by a smooth noise that tiles.
        x = x + wrapped_noise(size, 14, seed + 10) * warp
        y = y + wrapped_noise(size, 14, seed + 11) * warp * 0.6
    q = np.stack([x.ravel() / stretch, y.ravel()], 1) % box
    d, i = tree.query(q, k=5)
    p1 = pts[i[:, 0]]
    p1 = p1 - box * np.round((p1 - q) / box)
    edge = np.full(len(q), np.inf)
    # The nearest edge is the bisector with one of the next few points, not always the second's.
    for j in range(1, 5):
        p2 = pts[i[:, j]]
        p2 = p2 - box * np.round((p2 - q) / box)
        n = p2 - p1
        n /= np.linalg.norm(n, axis=1, keepdims=True)
        ds = (((p1 + p2) / 2 - q) * n).sum(1)
        edge = np.minimum(edge, ds / np.hypot(n[:, 0] / stretch, n[:, 1]))
    return d[:, 0].reshape(size, size), edge.reshape(size, size)


# The leather's specularmap is its shine times this, a reflectance: 1.5 * (8 / (p + 2)) ** (1 / 2.2), p = (1 + 1.5) ** 4
REFLECTANCE = 0.7132


def wrapped_noise(size, sigma, seed, aspect=1.0):
    """Gaussian-smoothed white noise that tiles, of unit spread; `aspect` stretches it along x."""
    rng = np.random.default_rng(seed)
    n = ndimage.gaussian_filter(rng.normal(size=(size, size)), (sigma, sigma * aspect), mode='wrap')
    return (n - n.mean()) / n.std()


def leather(colour=COLOUR, size=SIZE, seed=7):
    """Generated leather that tiles: (diffuse RGB, slopes x and y, specular), all floats.

    The Camel's is old, dark hide whose finish has crazed: a net of fine, pale cracks about 1.5 mm
    apart across the roll and 3 mm along it, over slightly domed cells. This is the same, drawn: Worley
    cells 11 texels across (1.1 mm at 0.1 mm a texel), twice as long along u (along the rim), parted by
    cracks a texel or two wide, some faint, some broken; and a broad mottle of the hide. The cracks are
    pale and dull, grooves in the relief; the cells' crowns a little shinier."""
    cell = 11.0
    stretch = 3.0
    f1, edge = worley(size, int(size * size / (cell * cell * stretch)), seed, stretch, warp=5.0)
    crack = 1 - np.clip(edge / 1.3, 0, 1)
    crack = crack * crack * (3 - 2 * crack)
    crack = ndimage.gaussian_filter(crack, 0.5, mode='wrap')
    # Some cracks are faint or broken: the finish has crazed unevenly.
    crack *= np.clip(0.55 + 0.6 * wrapped_noise(size, 5, seed + 3), 0, 1)
    dome = np.clip(edge / (0.3 * cell), 0, 1)
    dome = dome * dome * (3 - 2 * dome)
    mottle = wrapped_noise(size, 70, seed + 2)
    fine = wrapped_noise(size, 1.2, seed + 4)
    # Height in units of a crack's depth: slope per texel, which TILE turns into slope per metre.
    hgt = 0.35 * dome - 1.0 * crack + 0.08 * fine
    hgt = ndimage.gaussian_filter(hgt, 0.7, mode='wrap')
    gx = (np.roll(hgt, -1, 1) - np.roll(hgt, 1, 1)) * 0.5
    gy = (np.roll(hgt, -1, 0) - np.roll(hgt, 1, 0)) * 0.5
    # A crack about 0.065 mm deep: a mean tilt near the Camel's leather's 4 degrees.
    depth = 0.065e-3 / (TILE / size)
    sx, sy = gx * depth, gy * depth
    base = (np.asarray(colour, np.float64) / 255) ** 2.2
    pale = (np.array([150, 132, 118]) / 255) ** 2.2   # the crazed finish's cracks, as the Camel's
    shade = 0.90 + 0.06 * dome + 0.10 * mottle + 0.04 * fine
    rgb = base[None, None, :] * shade[..., None]
    k = (0.55 * crack)[..., None]
    rgb = rgb * (1 - k) + pale[None, None, :] * k * (0.8 + 0.2 * shade[..., None])
    rgb = np.clip(rgb, 0, 1) ** (1 / 2.2)
    spec = np.clip(0.30 + 0.12 * dome - 0.18 * crack + 0.03 * mottle, 0, 1) * REFLECTANCE
    return rgb, sx, sy, spec


def write_maps(directory, colour, layered=None):
    """The leather's maps; for a layered aircraft, its clean skin and relief beside its other clean
    skins, which acdetail.py dirties and gives a specular map with its gloss."""
    rgb, sx, sy, spec = leather(colour)
    out = layered or directory
    am.save_jpeg(Image.fromarray(np.round(rgb * 255).astype(np.uint8), 'RGB'), os.path.join(out, MATERIAL + '.jpg'))
    acsurfaces.write_normal(sx.astype(np.float32), sy.astype(np.float32), os.path.join(out, MATERIAL + '_norm.jpg'))
    if not layered:
        acsurfaces.write_spec(spec.astype(np.float32), os.path.join(directory, MATERIAL + '_spec.jpg'))
    t = np.degrees(np.arctan(np.hypot(sx, sy)))
    print('%s: %dx%d leather, %s, tilt mean %.2f p95 %.2f, spec mean %.2f' % (
        MATERIAL, SIZE, SIZE, colour, t.mean(), np.percentile(t, 95), spec.mean()))


def write_mat(directory, aircraft):
    path = os.path.join(directory, MATERIAL + '.mat')
    name = 'aircraft/%s/%s' % (aircraft, MATERIAL)
    text = ('{\n\tdiffusemap %s\n\tnormalmap %s_norm\n\tspecularmap %s_spec\n\troughness 1\n'
            '\tspecularity 1.5\n}\n' % (name, name, name))
    if not os.path.exists(path):
        open(path, 'w').write(text)

# ---------------------------------------------------------------------------------------------
# OBJs


class Obj:
    """An OBJ as lines, with its positions, and each face's line, material and corners (position,
    texture, normal index strings). The block after MARK, if any, is taken back first: each moved face
    returns, as it was, to the material its "from" line names, so that a run always starts from the
    converted model."""

    def __init__(self, path):
        self.path = path
        lines = open(path).read().split('\n')
        if MARK in lines:
            k = lines.index(MARK)
            body, block = lines[:k], lines[k + 1:]
        else:
            body, block = lines, []
        while body and body[-1] == '':
            body.pop()
        frm = None
        for l in block:
            m = re.match(r'# rim .+ from (\S+)$', l)
            if m:
                frm = m.group(1)
                body.append('usemtl ' + frm)
            elif l.startswith('#was f '):
                body.append(l[5:])
        self.v = [list(map(float, l.split()[1:4])) for l in body if l.startswith('v ')]
        self.vt = [list(map(float, l.split()[1:3])) for l in body if l.startswith('vt ')]
        self.nvt = len(self.vt)
        self.body = body
        self.taken = bool(block)
        self.faces = []                     # (line index in body, material, corners)
        cur = None
        for i, l in enumerate(body):
            if l.startswith('usemtl '):
                cur = l.split()[1]
            elif l.startswith('f '):
                self.faces.append((i, cur, [c.split('/') for c in l.split()[1:]]))

    def positions(self, corners):
        return np.array([[self.v[int(c[0]) - 1] for c in face] for face in corners])

    def write(self, rims):
        """The body less the faces moved, then the block: the rims' texture coordinates, and each rim's
        faces, each after its line as it was. `rims` is [(name, material, [(line, corners, uvs)])]."""
        gone = {i for _, _, faces in rims for i, _, _ in faces}
        out = [l for i, l in enumerate(self.body) if i not in gone]
        # A material switch with no face after it, where moved faces were taken back from.
        while out and out[-1].startswith('usemtl '):
            out.pop()
        if any(faces for _, _, faces in rims):
            out.append(MARK)
            first = {}
            n = self.nvt
            for name, mat, faces in rims:
                for i, corners, uvs in faces:
                    first[i] = n + 1
                    n += len(uvs)
                    for u, v in uvs:
                        out.append('vt %.5f %.5f' % (u, v))
            for name, mat, faces in rims:
                out.append('# rim %s from %s' % (name, mat))
                out.append('usemtl ' + mat.rsplit('/', 1)[0] + '/' + MATERIAL)
                for i, corners, uvs in faces:
                    out.append('#was ' + self.body[i])
                    out.append('f ' + ' '.join('/'.join([c[0], str(first[i] + j)] + c[2:])
                                               for j, c in enumerate(corners)))
        open(self.path, 'w').write('\n'.join(out) + '\n')


def pieces_of(P):
    """Each face's piece: faces joined through shared corners."""
    keys, inv = np.unique(np.round(P.reshape(-1, 3), 4), axis=0, return_inverse=True)
    nf = len(P)
    rows = np.repeat(np.arange(nf), 3)
    g = coo_matrix((np.ones(3 * nf), (rows, nf + inv.reshape(-1))), shape=(nf + len(keys),) * 2)
    return connected_components(g, directed=False)[1][:nf]


def select(obj, material, box):
    """The faces of `material` (indices of obj.faces) whose pieces lie within `box` and ring it: span
    at least half its length and its breadth, so that the fittings on a rim (the D.Va's knobs on its
    rear) stay as they are."""
    idx = [k for k, (i, m, c) in enumerate(obj.faces) if m == material and len(c) == 3]
    if not idx:
        return []
    P = obj.positions([obj.faces[k][2] for k in idx])
    lab = pieces_of(P)
    lo, hi = np.asarray(box[0]) - TOLERANCE, np.asarray(box[1]) + TOLERANCE
    out = []
    for L in np.unique(lab):
        k = lab == L
        a, b = P[k].min((0, 1)), P[k].max((0, 1))
        if (a >= lo).all() and (b <= hi).all() and ((b - a)[[0, 2]] >= 0.5 * (hi - lo)[[0, 2]]).all():
            out.extend(np.asarray(idx)[k].tolist())
    return out

def select_objects(obj, material, own):
    """The faces of `material` (indices of obj.faces) that sample only the texels of `own`, a mask of
    the skin: those whose corners and middle all fall in it, grown by a texel for their edges."""
    h, w = own.shape
    grown = ndimage.binary_dilation(own, iterations=1)
    out = []
    for k, (i, m, c) in enumerate(obj.faces):
        if m != material or len(c) != 3 or any(len(x) < 2 or not x[1] for x in c):
            continue
        T = np.array([obj.vt[int(x[1]) - 1] for x in c])
        T = T - np.floor(T.min(axis=0))
        T = np.vstack([T, T.mean(0)])
        px = np.clip((T[:, 0] * w).astype(int), 0, w - 1)
        py = np.clip(((1 - T[:, 1]) * h).astype(int), 0, h - 1)
        if grown[py % h, px % w].all():
            out.append(k)
    return out


def object_texels(recipe, rim, directory):
    """The texels of the skin `rim['skin']` that the source objects `rim['objects']` use and no other
    object does (acsurfaces.Skin)."""
    spec = recipe.SKINS[rim['skin']]
    w, h = Image.open(am.find_image(directory, rim['skin'])).size
    skin = acsurfaces.Skin(recipe, rim['skin'], w, h, acsurfaces.load_faces(directory), rims=True)
    target = skin.objects(rim['objects'])
    others = np.zeros_like(target)
    for p, m in skin.masks.items():
        if not re.search(rim['objects'], p):
            others |= m
    own = target & ~others
    print('%s: %d texels of %s, %d of them its own' % (rim['name'], target.sum(), rim['objects'], own.sum()))
    return own

# ---------------------------------------------------------------------------------------------
# Texture coordinates


def periodic_fill(values, have):
    """Fill the empty bins of a periodic table by interpolation between the full ones."""
    n = len(values)
    x = np.nonzero(have)[0]
    if len(x) == 0:
        return values
    xs = np.concatenate([x - n, x, x + n])
    return np.interp(np.arange(n), xs, np.tile(values[x], 3))


def lay_out(P):
    """Texture coordinates for a rim's faces P (n, 3, 3): u along its centre line, v around its
    section, in metres. Returns (n, 3, 2)."""
    V = P.reshape(-1, 3)
    cx, cz = (V[:, 0].min() + V[:, 0].max()) / 2, (V[:, 2].min() + V[:, 2].max()) / 2
    # Angles about the rim's middle, as if it were round: its extents make it so.
    ax, az = max(np.ptp(V[:, 0]) / 2, 1e-3), max(np.ptp(V[:, 2]) / 2, 1e-3)
    theta = np.arctan2((V[:, 2] - cz) / az, (V[:, 0] - cx) / ax)
    bins = 180
    b = ((theta + np.pi) / (2 * np.pi) * bins).astype(int) % bins
    r = np.hypot(V[:, 0] - cx, V[:, 2] - cz)
    cnt = np.bincount(b, minlength=bins)
    have = cnt > 0
    rc = periodic_fill(np.bincount(b, r, bins) / np.maximum(cnt, 1), have)
    yc = periodic_fill(np.bincount(b, V[:, 1], bins) / np.maximum(cnt, 1), have)
    rc = ndimage.uniform_filter1d(rc, 5, mode='wrap')
    yc = ndimage.uniform_filter1d(yc, 5, mode='wrap')
    # The centre line, and its arc length at each bin's edge.
    t = (np.arange(bins + 1) / bins) * 2 * np.pi - np.pi
    rce, yce = np.append(rc, rc[0]), np.append(yc, yc[0])
    tt = np.arctan2(np.sin(t) * az, np.cos(t) * ax)     # the bins' edges, in true angle
    C = np.stack([cx + rce * np.cos(tt), yce, cz + rce * np.sin(tt)], 1)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))])
    # Each corner's place along it, and its offset across it: out from the middle, and up.
    f = (theta + np.pi) / (2 * np.pi) * bins
    k = np.floor(f).astype(int) % bins
    w = f - np.floor(f)
    u = s[k] + (s[k + 1] - s[k]) * w
    rcv = rc[k] + (np.roll(rc, -1)[k] - rc[k]) * w
    ycv = yc[k] + (np.roll(yc, -1)[k] - yc[k]) * w
    a, h = r - rcv, V[:, 1] - ycv
    phi = np.arctan2(h, a)
    # The section's outline, the same all round: its distance from the middle at each angle, and the
    # arc length along it.
    pb = 72
    q = ((phi + np.pi) / (2 * np.pi) * pb).astype(int) % pb
    rho = np.hypot(a, h)
    mx = np.zeros(pb)
    np.maximum.at(mx, q, rho)
    rho_t = periodic_fill(mx, np.bincount(q, minlength=pb) > 0)
    pt = (np.arange(pb + 1) / pb) * 2 * np.pi - np.pi + np.pi / pb
    rr = np.append(rho_t, rho_t[0])
    O = np.stack([rr * np.cos(pt), rr * np.sin(pt)], 1)
    sv = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(O, axis=0), axis=1))])
    g = (phi + np.pi) / (2 * np.pi) * pb - 0.5
    j = np.floor(g).astype(int)
    wv = g - j
    jm = j % pb
    perim = sv[-1]
    v = sv[jm] + (sv[jm + 1] - sv[jm]) * wv + np.floor_divide(j, pb) * perim
    U = u.reshape(-1, 3)
    Vv = v.reshape(-1, 3)
    # A face across the seam of either takes its corners' values from the same turn.
    total = s[-1]
    for A, period in ((U, total), (Vv, perim)):
        ref = A[:, :1]
        A -= np.round((A - ref) / period) * period
    return np.stack([U / TILE, -Vv / TILE], -1)


def run(recipe, maps_only):
    directory = os.path.abspath(acsurfaces.aircraft_dir(recipe))
    colour = getattr(recipe, 'LEATHER', {}).get('colour', COLOUR)
    write_maps(directory, colour, acsurfaces.layered_dir(recipe.AIRCRAFT))
    write_mat(directory, recipe.AIRCRAFT)
    if maps_only:
        return
    rims = recipe.RIMS
    # The cockpits are the airframe's: the parts split from it (wings, tail, wheels) keep their faces.
    objs = [os.path.join(directory, recipe.AIRCRAFT + '.obj')]
    found = {r['name']: 0 for r in rims}
    own = {r['name']: object_texels(recipe, r, directory) for r in rims if 'objects' in r}
    for path in objs:
        obj = Obj(path)
        out = []
        for rim in rims:
            material = 'aircraft/%s/%s' % (recipe.AIRCRAFT, rim['material'])
            if 'objects' in rim:
                lines = select_objects(obj, material, own[rim['name']])
            else:
                lines = select(obj, material, rim['box'])
            if not lines:
                continue
            corners = [obj.faces[k][2] for k in lines]
            P = obj.positions(corners)
            # Each piece, a cockpit's rim where one object rims two, is laid out about its own middle.
            T = np.zeros(P.shape[:2] + (2,))
            lab = pieces_of(P)
            for L in np.unique(lab):
                T[lab == L] = lay_out(P[lab == L])
            out.append((rim['name'], material, [(obj.faces[k][0], c, T[n]) for n, (k, c) in
                                                enumerate(zip(lines, corners))]))
            found[rim['name']] += len(lines)
            e = P.reshape(-1, 3)
            print('%s: %s, %d faces of %s, %.2f by %.2f by %.2f m; %.1f by %.1f tiles' % (
                os.path.basename(path), rim['name'], len(lines), rim['material'], np.ptp(e[:, 0]),
                np.ptp(e[:, 1]), np.ptp(e[:, 2]), np.ptp(T[..., 0]), np.ptp(T[..., 1])))
        if out or obj.taken:
            obj.write(out)
    for name, n in found.items():
        if not n:
            fail('rim %s: no faces in its box' % name)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('recipe')
    ap.add_argument('--maps-only', action='store_true', help='write the leather maps alone')
    args = ap.parse_args()
    recipe = acsurfaces.load_recipe(args.recipe)
    if not getattr(recipe, 'RIMS', None):
        fail('%s has no RIMS' % args.recipe)
    run(recipe, args.maps_only)


if __name__ == '__main__':
    main()
