#!/usr/bin/env python3
"""
The painters and face-laying that several aircraft share: engine metals, gun jackets and stocks, propellers, tail skids
and wheel covers, and the functions that lay a file's faces on them. A script that uses it loads a copy of its own
with importlib, or imports it, and sets FOLDER, the aircraft's model folder, and M, its material prefix; FINISH and
PLY where it wants another. Woods and dope are the caller's: a painter
that holds one takes it as an argument. A change here reaches every caller at its next rebuild.

Started as the AEG G.IV's metals.py, which holds what is that aircraft's alone.
"""
import os, sys, zlib
import numpy as np
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from acmaps import noise, write_material
from materials import FINISH as SHARED

FOLDER = None                   # the aircraft's model folder, where its pictures are written
M = None                        # and its material prefix, aircraft/<name>/
X, UP, ACROSS = 0, 1, 2         # an OBJ's axes: toward the nose, up, toward a wing
TILE = 0.25                     # metres to one repeat of a metal of its own
GUN = 64.0                      # a gunner's gun is at 64 to the metre (acweapon.py)
TWIN = 0.05                     # a twin mount's two guns are alike to within this part of a gun's length
ALLOY = (54.0, 53.0, 52.0)      # cast aluminium, the shared casting's own colour: the engine in one finish
# The metals that the aircraft share (materials.py), which a part wears by name: a finish that Jay tunes reaches them.
# The airscrews' flanges, the small nuts and the guns' steel; the castings, pipes and fittings; the filler caps; the tyres.
BLUED, CAST, BRASS, RUBBER = 'aircraft/common/gunsteel', 'aircraft/common/casting', 'aircraft/common/brass', 'aircraft/common/rubber'
STEEL, SHINE = (20.0, 21.0, 23.0), (56.0, 58.0, 62.0)       # the jacket's steel, as dark as the D.III's Spandau
PLY = 0.02                      # a propeller's plies, in metres

# Each material's roughness and specularity.
FINISH = {
    'cylinder': (1.0, 2.0), 'crankcase': (1.25, 2.0),
    'propeller': (0.3, 3.0), 'gunjacket': (1.0, 2.0), 'gunstock': (1.0, 2.5),
    'skid': (1.0, 2.5), 'disc': (1.0, 1.25),
}
# What each one's shine is multiplied by, with the exponent that its gloss gives, to make its specularmap's reflectance.
GAIN = {'cylinder': 1.5, 'crankcase': 1.25, 'propeller': 1.25, 'gunjacket': 1.25, 'gunstock': 1.0, 'skid': 1.0, 'disc': 1.0}


def write_scaled(folder, prefix, name, colour, height, shine, gloss, finish):
    """acmaps.write_material, with the shine scaled to a reflectance by the material's gain and its gloss's exponent."""
    gloss = np.broadcast_to(gloss, height.shape).astype(np.float64)
    exponent = (1 + finish[1] * gloss / 255) ** 4
    shine = shine * (GAIN[name] * (8 / (exponent + 2)) ** (1 / 2.2))[..., None]
    write_material(folder, prefix, name, colour, height, shine, gloss, finish)


def grid(w, h):
    """Each texel's u and v."""
    return np.meshgrid((np.arange(w) + 0.5) / w, 1 - (np.arange(h) + 0.5) / h)


def bump(d):
    """A round head's height over its radius, d from 0 at its middle to 1 at its edge."""
    return np.sqrt(np.clip(1 - d ** 2, 0, 1))


def heads(u, v, places, radius, aspect, colour, height, shine, tone, rise, lustre):
    """Bolt heads at `places`, of `radius` in u; `aspect` is a texel's v to its u in metres."""
    for cu, cv in places:
        du = np.abs(u - cu)
        d = np.hypot(np.minimum(du, 1 - du), (v - cv) * aspect) / radius
        head = d < 1
        colour[(d >= 1) & (d < 1.5)] *= 0.55
        colour[head] = tone
        height[head] = height[head] + rise * (0.4 + bump(d[head]))
        shine[head] = lustre


# ---- the metals, the woods and the cloth

def cylinder():
    """A cylinder unrolled: once about it across, and up it from its flange to its head."""
    w, h = 512, 512
    u, v = grid(w, h)
    broad, streak = noise((h, w), 24, 1917), noise((h, w), (40, 2.5), 1918)
    turned = noise((h, w), (2.0, 60), 1919)             # the lathe's marks, about it
    tone = 1 + 0.10 * broad + 0.05 * streak
    colour = np.array((30.0, 31.0, 33.0)) * tone[..., None]
    shine = 58 * (1 + 0.10 * broad + 0.06 * turned)
    height = 0.25 * turned
    gloss = np.full((h, w), 185.0)
    # the barrel, bare steel turned and oiled, under the jacket
    barrel = (v > 0.07) & (v < 0.46)
    colour[barrel] = (np.array((46.0, 47.0, 48.0)) * (tone + 0.05 * turned)[..., None])[barrel]
    shine[barrel] = (74 * (1 + 0.08 * turned))[barrel]
    for at in np.arange(0.11, 0.45, 0.035):             # its cooling grooves
        d = np.abs(v - at) / 0.006
        groove = d < 1
        height[groove] -= 1.6 * bump(d[groove])
        colour[groove] *= 0.72
    # the flange and its nuts
    flange = v <= 0.07
    colour[flange] = (np.array((40.0, 41.0, 42.0)) * tone[..., None])[flange]
    height[flange] += 3
    heads(u, v, [((k + 0.5) / 8, 0.035) for k in range(8)], 0.02, 0.52 / 0.57, colour, height, shine,
          (82.0, 80.0, 74.0), 2.5, 95)
    # the water jacket, sheet steel in black enamel: a bead welded round each end, and a seam down it
    jacket = (v >= 0.46) & (v < 0.885)
    height[jacket] += 2
    for at in (0.475, 0.87):
        d = np.abs(v - at) / 0.014
        bead = d < 1
        height[bead] += 2.2 * bump(d[bead]) * (1 + 0.25 * noise((h, w), (1.5, 5), 1920)[bead])
        worn = bead & (d < 0.5) & (broad > 0.2)
        colour[worn] = (70.0, 68.0, 62.0)
        shine[worn] = 90
    d = np.abs(u - 0.25) / 0.012
    seam = jacket & (d < 1)
    height[seam] += 1.5 * bump(d[seam])
    # the pipe bosses of the jacket's two sides
    for cu in (0.0, 0.5):
        du = np.abs(u - cu)
        d = np.hypot(np.minimum(du, 1 - du) * 0.57, (v - 0.68) * 0.52) / 0.03
        boss = d < 1
        ring = (d >= 0.7) & (d < 1)
        height[boss] += 1.5
        colour[ring] = (58.0, 57.0, 54.0)
        shine[ring] = 85
    # the head: plain, its caps are laid on it
    head = v >= 0.885
    colour[head] = (np.array((34.0, 35.0, 36.0)) * (1 + 0.08 * broad)[..., None])[head]
    height[head] = 0
    write_scaled(FOLDER, M, 'cylinder', colour, height, np.dstack((shine,) * 3), gloss, FINISH['cylinder'])


def cast(shape, seed):
    """A sand casting's skin: broad clouding and a soft mottle, a few millimetres across."""
    return noise(shape, 30, seed), noise(shape, 4.0, seed + 1), noise(shape, (3, 30), seed + 2)


def crankcase():
    """A crankcase unrolled: its length across, its top in the middle row, and its underside at the top and bottom
    rows. The joint of its halves runs along each side, bolted, and a web stands under each bearing."""
    w, h = 1024, 1024
    u, v = grid(w, h)
    broad, mottle, streak = cast((h, w), 1921)
    tone = 1 + 0.08 * broad + 0.015 * mottle + 0.03 * streak
    colour = np.array(ALLOY) * tone[..., None]
    shine = 66 * (1 + 0.08 * broad + 0.03 * mottle)
    height = 0.3 * mottle
    for side in (0.25, 0.75):                           # the joint: two flanges, a line between, a row of bolts
        d = np.abs(v - side) / 0.022
        flange = d < 1
        height[flange] += 4 * np.clip((1 - d[flange]) * 4, 0, 1)
        line = np.abs(v - side) < 0.0025
        colour[line] *= 0.35
        height[line] -= 2
        heads(u, v, [(c, side + s * 0.011) for c in np.arange(0.03, 0.98, 0.05) for s in (-1, 1)], 0.0055,
              1.3 / 1.6, colour, height, shine, (44.0, 45.0, 45.0), 3.0, 80)
    lower = np.clip((np.abs(v - 0.5) - 0.27) / 0.03, 0, 1)      # the sump's webs, under the bearings
    for x in np.arange(0.045, 1.0, 0.128):
        d = np.abs(u - x) / 0.008
        web = d < 1
        height[web] += (5 * bump(d) * lower)[web]
        colour[web] *= (1 + 0.10 * lower[web] * (1 - d[web]))[..., None]
    for x in np.arange(0.109, 0.9, 0.128):              # an inspection plate on each side, between the webs
        for side in (0.335, 0.665):
            du, dv = np.abs(u - x) / 0.036, np.abs(v - side) / 0.034
            d = np.maximum(du, dv)
            plate = d < 1
            height[plate] += 2.5
            colour[(d >= 1) & (d < 1.12)] *= 0.6
            colour[plate] *= 0.93
            heads(u, v, [(x + a * 0.029, side + b * 0.027) for a in (-1, 1) for b in (-1, 1)], 0.0045, 1.3 / 1.6,
                  colour, height, shine, (44.0, 45.0, 45.0), 2.5, 80)
    oil = np.clip(1.2 * (np.abs(v - 0.5) - 0.3) / 0.2, 0, 1) * np.clip(0.5 + 0.5 * broad + 0.6 * streak, 0, 1)
    colour *= (1 - 0.45 * oil)[..., None]               # oil and dust, underneath
    write_scaled(FOLDER, M, 'crankcase', colour, height, np.dstack((shine,) * 3), 165 + 8 * broad,
                   FINISH['crankcase'])


def gunjacket():
    """The Parabellum's barrel jacket unrolled: its length across, once about it up. Blued steel, with rows of
    slots that show the dark of the barrel inside; plain at its ends."""
    w, h = 1024, 256
    u, v = grid(w, h)
    broad, streak = noise((h, w), 20, 1933), noise((h, w), (1.5, 30), 1934)
    colour = np.array(STEEL) * (1 + 0.06 * broad + 0.03 * streak)[..., None]
    shine = np.array(SHINE) * (1 + 0.05 * broad + 0.04 * streak)[..., None]
    height = 0.05 * streak
    rows, pitch = 8, 0.058
    for r in range(rows):
        for k in range(12):
            cu = 0.16 + pitch * k + (pitch / 2 if r % 2 else 0)
            if cu > 0.84:
                continue
            du, dv = np.abs(u - cu) / 0.019, np.abs(v - (r + 0.5) / rows) / 0.03
            # an oblong slot, its ends round
            d = np.hypot(np.clip(du - 0.55, 0, None) / 0.45, dv)
            slot = d < 1
            colour[slot] = (9.0, 9.0, 10.0)
            shine[slot] = 14
            height[slot] -= 3 * np.clip((1 - d[slot]) * 4, 0, 1)
            edge = (d >= 1) & (d < 1.25)
            colour[edge] = (50.0, 52.0, 56.0)           # worn bright at the edges
            shine[edge] = 90
    for at in (0.115, 0.885, 0.5):                      # its bands
        d = np.abs(u - at) / 0.008
        band = d < 1
        height[band] += 2 * bump(d[band])
    write_scaled(FOLDER, M, 'gunjacket', colour, height, shine, 186 + 3 * broad, FINISH['gunjacket'])


def gunstock(woods):
    """Oiled walnut, a tile: its grain along u. `woods` are its early and late wood's colours."""
    w = h = 256
    rings = noise((h, w), (1.6, 40), 1935)
    figure, fibres = noise((h, w), (10, 50), 1936), noise((h, w), (1.2, 14), 1937)
    late = np.clip(0.5 + 0.6 * np.sin(18 * np.pi * grid(w, h)[1] + 1.4 * rings + 2.0 * figure), 0, 1)[..., None]
    colour = (np.array(woods[0]) * (1 - late) + np.array(woods[1]) * late)
    colour *= (1 + 0.08 * figure + 0.05 * fibres)[..., None]
    write_scaled(FOLDER, M, 'gunstock', colour, 0.25 * fibres + 0.3 * late[..., 0],
                   np.dstack((44 * (1 + 0.06 * figure),) * 3), 170 + 6 * figure, FINISH['gunstock'])


def skid(woods):
    """A tail skid, a tile: ash, its grain along u showing as colour and relief. `woods` are its early and late
    wood's colours, or a paint's two tones."""
    w = h = 256
    rings, figure = noise((h, w), (2.0, 50), 1961), noise((h, w), (12, 60), 1962)
    fibres = noise((h, w), (2.5, 30), 1963)
    late = np.clip(0.5 + 0.55 * np.sin(14 * np.pi * grid(w, h)[1] + 1.5 * rings + 2.0 * figure), 0, 1)[..., None]
    colour = np.array(woods[0]) * (1 - late) + np.array(woods[1]) * late
    colour *= (1 + 0.08 * figure + 0.03 * fibres)[..., None]
    write_scaled(FOLDER, M, 'skid', colour, 0.1 * fibres + 0.25 * late[..., 0],
                   np.dstack((36 * (1 + 0.06 * figure),) * 3), 150 + 6 * figure, FINISH['skid'])


def disc(dope):
    """A wheel cover's doped fabric in the colour `dope`, a tile: clouded, a soft weave, hardly a shine."""
    w = h = 256
    broad, soft = noise((h, w), 30, 1965), noise((h, w), 2.5, 1966)
    colour = np.array(dope) * (1 + 0.10 * broad + 0.03 * soft)[..., None]
    write_scaled(FOLDER, M, 'disc', colour, 0.15 * soft, np.dstack((30 * (1 + 0.08 * broad),) * 3),
                   110 + 6 * broad, FINISH['disc'])


# ---- the propellers: a picture from where each texel is

def raster(size, uvs, places):
    """Each texel's place on the model, and its face's normal, from triangles' texture coordinates and corners;
    texels that no face covers take their nearest's."""
    pos, nrm = np.zeros((size, size, 3)), np.zeros((size, size, 3))
    got = np.zeros((size, size), bool)
    for uv, p in zip(uvs, places):
        n = np.cross(p[1] - p[0], p[2] - p[0])
        n = n / max(np.linalg.norm(n), 1e-12)
        for k in range(1, len(p) - 1):
            t = np.array([uv[0], uv[k], uv[k + 1]])
            q = np.array([p[0], p[k], p[k + 1]])
            x, y = t[:, 0] * size - 0.5, (1 - t[:, 1]) * size - 0.5
            x0, x1 = int(np.floor(x.min())), int(np.ceil(x.max()))
            y0, y1 = int(np.floor(y.min())), int(np.ceil(y.max()))
            gx, gy = np.meshgrid(np.arange(max(x0, 0), min(x1, size - 1) + 1),
                                 np.arange(max(y0, 0), min(y1, size - 1) + 1))
            det = (y[1] - y[2]) * (x[0] - x[2]) + (x[2] - x[1]) * (y[0] - y[2])
            if abs(det) < 1e-9 or not gx.size:
                continue
            a = ((y[1] - y[2]) * (gx - x[2]) + (x[2] - x[1]) * (gy - y[2])) / det
            b = ((y[2] - y[0]) * (gx - x[2]) + (x[0] - x[2]) * (gy - y[2])) / det
            c = 1 - a - b
            inside = (a >= -0.01) & (b >= -0.01) & (c >= -0.01)
            pos[gy[inside], gx[inside]] = (a[inside][:, None] * q[0] + b[inside][:, None] * q[1]
                                           + c[inside][:, None] * q[2])
            nrm[gy[inside], gx[inside]] = n
            got[gy[inside], gx[inside]] = True
    near = ndimage.distance_transform_edt(~got, return_distances=False, return_indices=True)
    return pos[near[0], near[1]], nrm[near[0], near[1]]


def faces_of(path, material, scale=1.0):
    """A file's faces of one material: each one's corners and its texture coordinates."""
    v, vt, found, current = [], [], [], None
    for line in open(path):
        if line.startswith('v '):
            v.append([float(a) for a in line.split()[1:4]])
        elif line.startswith('vt '):
            vt.append([float(a) for a in line.split()[1:3]])
        elif line.startswith('usemtl '):
            current = line.split()[1]
        elif line.startswith('f ') and current == M + material:
            corners = [c.split('/') for c in line.split()[1:]]
            found.append((np.array([v[int(c[0]) - 1] for c in corners]) / scale,
                          np.array([vt[int(c[1]) - 1] for c in corners])))
    return found


def propeller(paths, woods, glue=0.1):
    """Paints the propellers' texture: each file's faces lie about its hub, the airscrew's axis along x. `woods` are
    the two plies' colours, which the plies take by turns, and `glue` how dark the line between them is."""
    size = 2048
    faces = [f for path in paths for f in faces_of(path, 'propeller')]
    if not faces:
        return
    pos, nrm = raster(size, [uv for _, uv in faces], [p for p, _ in faces])
    flat = np.concatenate([p for p, _ in faces])[:, (UP, ACROSS)]
    blade = np.linalg.svd(flat - flat.mean(0), full_matrices=False)[2][0]      # the blades' line, in the disc
    along = pos[..., UP] * blade[0] + pos[..., ACROSS] * blade[1]
    chord = pos[..., ACROSS] * blade[0] - pos[..., UP] * blade[1]
    radius = np.hypot(pos[..., UP], pos[..., ACROSS])

    # the wood's grain along the blade, from tiles that repeat: 2 mm a texel
    tile = 1024
    fibres, rings = noise((tile, tile), (3.0, 40), 1941), noise((tile, tile), (5.0, 120), 1942)
    figure = noise((tile, tile), (25, 90), 1943)
    at = (np.round(chord / 0.0006).astype(int) % tile, np.round(along / 0.002).astype(int) % tile)
    fibres, rings, figure = fibres[at], rings[at], figure[at]
    # the plies, through the blade, each a shade from the next, and a faint glue line between
    t = pos[..., X] / PLY + 0.06 * figure
    k, f = np.floor(t), t - np.floor(t)
    edge = np.minimum(f, 1 - f)
    walnut, ash = np.array(woods[0]), np.array(woods[1])
    colour = np.where((k % 2 == 0)[..., None], walnut, ash) * (1 + 0.07 * rings + 0.03 * fibres + 0.06 * figure)[..., None]
    line = np.clip(1 - edge / 0.06, 0, 1)
    colour *= (1 - glue * line)[..., None]
    shine = 64 * (1 + 0.05 * figure)
    gloss = 205 + 6 * figure
    height = 0.05 * fibres + 0.08 * rings
    # the boss's plates, fore and aft: steel, eight bolts on a circle
    plate = (radius < 0.098) & (np.abs(nrm[..., X]) > 0.7)
    cloud = noise((size, size), 30, 1944)
    colour[plate] = (np.array((34.0, 36.0, 40.0)) * (1 + 0.07 * cloud)[..., None])[plate]
    shine[plate] = 80
    gloss[plate] = 190
    height[plate] = 0
    for i in range(8):
        a = (i + 0.5) * np.pi / 4
        d = np.hypot(pos[..., UP] - 0.068 * np.cos(a), pos[..., ACROSS] - 0.068 * np.sin(a)) / 0.011
        nut = plate & (d < 1)
        colour[plate & (d >= 1) & (d < 1.4)] *= 0.55
        colour[nut] = (64.0, 63.0, 60.0)
        height[nut] = 3 * (0.4 + bump(d[nut]))
    bore = plate & (radius < 0.028)
    colour[bore] = (24.0, 24.0, 25.0)
    shine[bore] = 40
    ring = plate & (np.abs(radius - 0.094) < 0.003)
    colour[ring] *= 0.6
    write_scaled(FOLDER, M, 'propeller', colour, height, np.dstack((shine,) * 3), gloss, FINISH['propeller'])


# ---- laying faces on the new materials

def facing(p):
    n = np.cross(p[1] - p[0], p[2] - p[0])
    return n / max(np.linalg.norm(n), 1e-12)


def pieces(places):
    """The faces, by index, as parts: those that share corners."""
    parent = list(range(len(places)))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    seen = {}
    for i, p in enumerate(places):
        for q in p:
            at = tuple(np.round(q, 4))
            if at in seen:
                parent[find(i)] = find(seen[at])
            else:
                seen[at] = i
    parts = {}
    for i in range(len(places)):
        parts.setdefault(find(i), []).append(i)
    return list(parts.values())


def tile_of(material, tile=None):
    """The metres that one repeat of a material covers, along u and v: a shared material's are its own."""
    if material.startswith('aircraft/common/'):
        return SHARED[material.split('/')[1]][1]
    return (tile or TILE,) * 2


def box(p, tile):
    """A face's texture coordinates, flat across the axis it most faces."""
    a, b = [i for i in range(3) if i != int(np.argmax(np.abs(facing(p))))]
    return [(q[a] / tile[0], q[b] / tile[1]) for q in p]


def about(q, one, two):
    """Corners' angle about an axis, in turns, running on across the seam."""
    phi = np.arctan2(q @ two, q @ one) / (2 * np.pi)
    if np.ptp(phi) > 0.5:
        phi[phi < 0] += 1
    return phi


def wrap(part, tile):
    """A long part's faces wrapped about its length on a tile: u along it, v about it, a whole number of repeats
    round; its ends flat."""
    points = np.concatenate(part)
    middle = points.mean(0)
    c = points - middle
    axes = np.linalg.svd(c, full_matrices=False)[2]
    round_ = np.hypot(c @ axes[1], c @ axes[2]).mean()
    turns = max(1, int(round(2 * np.pi * round_ / tile[1])))
    out = []
    for p in part:
        q = p - middle
        if abs(facing(p) @ axes[0]) > 0.8:
            out.append([(a / tile[0], b / tile[1]) for a, b in zip(q @ axes[1], q @ axes[2])])
        else:
            out.append(list(zip(q @ axes[0] / tile[0], about(q, axes[1], axes[2]) * turns)))
    return out


def grain(part, tile):
    """A wooden part's faces wrapped about its length at the wood's true scale, `tile` metres to a repeat: u along
    it, v about it, each part another stretch of the wood."""
    points = np.concatenate(part)
    middle = points.mean(0)
    c = points - middle
    axes = np.linalg.svd(c, full_matrices=False)[2]
    round_ = np.hypot(c @ axes[1], c @ axes[2]).mean()
    seed = zlib.crc32(np.round(middle, 2).tobytes())
    offset = np.array((seed % 97 / 97.0, seed % 89 / 89.0))
    out = []
    for p in part:
        q = p - middle
        phi = np.arctan2(q @ axes[2], q @ axes[1])
        if np.ptp(phi) > np.pi:
            phi[phi < 0] += 2 * np.pi
        out.append(np.stack([q @ axes[0], phi * round_], -1) / tile + offset)
    return out


def long(part):
    """Whether a part is over twice as long as it is across."""
    c = np.concatenate(part)
    extent = np.ptp((c - c.mean(0)) @ np.linalg.svd(c - c.mean(0), full_matrices=False)[2].T, axis=0)
    return extent[0] > 2 * extent[1]


def lay_tile(places, material, tile=None):
    """Faces laid on a tile: a long part wrapped, any other flat by each face."""
    tile = tile_of(material, tile)
    out = [None] * len(places)
    for part in pieces(places):
        some = [places[i] for i in part]
        uvs = wrap(some, tile) if long(some) else [box(p, tile) for p in some]
        for i, uv in zip(part, uvs):
            out[i] = (material, uv)
    return out


def lay_tyres(places):
    """The tyres, among a wheel file's fittings: each a ring over 70 cm across and 10 cm wide. They wore the
    fittings' skin, grimed green; rubber is black all the way round."""
    out = [None] * len(places)
    for part in pieces(places):
        size = np.ptp(np.concatenate([places[i] for i in part]), axis=0)
        if min(size[X], size[UP]) > 0.7 and size[ACROSS] > 0.1:
            for i, laid in zip(part, lay_tile([places[i] for i in part], RUBBER)):
                out[i] = laid
    return out


def lay_gun(places):
    """The Parabellum's faces: its butt, the part farthest aft, and its grip, which hangs, on walnut; its barrel's
    jacket, its longest part, unrolled; the rest on blued steel. A twin mount, as the Staaken's rear one, has two
    of each, alike to within TWIN."""
    out = [None] * len(places)
    parts = pieces(places)
    points = [np.concatenate([places[i] for i in part]) for part in parts]
    length = [np.ptp(p, axis=0).max() for p in points]
    aft = min(p[:, X].mean() for p in points)
    alike = TWIN * np.ptp(np.concatenate(points)[:, X])
    for part, p, size in zip(parts, points, length):
        some = [places[i] for i in part]
        if p[:, X].mean() - aft < alike or np.ptp(p[:, UP]) > 2 * np.ptp(p[:, X]):
            laid = lay_tile(some, 'gunstock', 0.12)
        elif size > (1 - TWIN) * max(length) and long(some):
            middle = p.mean(0)
            axes = np.linalg.svd(p - middle, full_matrices=False)[2]
            reach = (p - middle) @ axes[0]
            laid = []
            for face in some:
                q = face - middle
                if abs(facing(face) @ axes[0]) > 0.8:
                    laid.append((BLUED, box(face, tile_of(BLUED))))
                else:
                    laid.append(('gunjacket', list(zip((q @ axes[0] - reach.min()) / np.ptp(reach),
                                                       about(q, axes[1], axes[2])))))
        else:
            laid = lay_tile(some, BLUED)
        for i, one in zip(part, laid):
            out[i] = one
    return out


def move(path, source, lay, scale=1.0):
    """Moves a file's faces of one material to those that `lay` gives each, at the texture coordinates it gives; a
    face that it gives nothing stays."""
    lines = open(path).read().split('\n')
    v = np.array([[float(a) for a in l.split()[1:4]] for l in lines if l.startswith('v ')]) / scale
    vts = sum(l.startswith('vt ') for l in lines)
    mine, material = {}, None
    for k, line in enumerate(lines):
        if line.startswith('usemtl '):
            material = line.split()[1]
        elif line.startswith('f ') and material == M + source:
            mine[k] = [c.split('/') for c in line.split()[1:]]
    if not mine:
        return 0
    laid = dict(zip(mine, lay([v[[int(c[0]) - 1 for c in corners]] for corners in mine.values()])))
    mapped, groups = [], {}
    for k, corners in mine.items():
        if laid[k] is None:
            continue
        target, uv = laid[k]
        for c, at in zip(corners, uv):
            mapped.append('vt %.5f %.5f' % tuple(at))
            c[1] = str(vts + len(mapped))
        groups.setdefault(target if '/' in target else M + target, []).append('f ' + ' '.join('/'.join(c) for c in corners))
    if not groups:
        return 0
    kept = [l for k, l in enumerate(lines) if laid.get(k) is None]
    kept = [l for i, l in enumerate(kept)                        # no group is left empty
            if not l.startswith('usemtl ') or next((x for x in kept[i + 1:] if x[:2] == 'f ' or x[:7] == 'usemtl '), '')[:2] == 'f ']
    while kept and not kept[-1]:
        kept.pop()
    kept += mapped
    for target in sorted(groups):
        kept += ['usemtl ' + target] + groups[target]
    open(path, 'w').write('\n'.join(kept) + '\n')
    return sum(len(faces) for faces in groups.values())
