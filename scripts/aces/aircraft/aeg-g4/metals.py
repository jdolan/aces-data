#!/usr/bin/env python3
"""
Gives the AEG G.IV's engines, propellers and guns materials of their own, in the shipped OBJs. Its conversion gave
iron, alloy and exhaust one flat colour each, and the propellers and the Parabellums a blotched cut-out. Every texel
here is computed: nothing is drawn from another image.

The cylinders take cylinder, black steel unrolled about each: its flange and nuts, its barrel, its welded water
jacket and its head. The crankcases take crankcase, cast aluminium unrolled about each: its joint and bolts, the
webs under its bearings. The other castings and fittings take the shared casting, the same metal as a tile, and the exhaust pipes manifold, burnt
steel, each a tile laid at its scale along the part. The propellers keep their texture coordinates and take a new
picture, from where each texel is on the blade: plies of two woods, cut through by the blade's shape, the grain
along it, and a steel plate with its bolts on the boss. The radiators, which wore the fittings' skin, take radiator: a painted shell about two
cores of honeycomb; their caps take the shared brass, and the tyres the shared rubber. The tail skid takes skid, ash painted black, and its fork the gun steel; the wheels' covers take disc,
doped fabric; and the aileron horns' plates, which floated, are joined by posts through the wing. The Parabellums take gunjacket, the slotted jacket of the
barrel, the shared gun steel, and gunstock, the walnut of its butt and grip.

    metals.py

Run with Python's -I; needs numpy, scipy and Pillow. Run it after acweapon.py. Run it again and only the textures are
written, the same.
"""
import glob, os, sys, re
import numpy as np
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
from acmaps import noise, write_material
from materials import FINISH as SHARED

FOLDER = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..', 'target', 'aces', 'models', 'aircraft', 'aeg-g4'))
M = 'aircraft/aeg-g4/'
X, UP, ACROSS = 0, 1, 2         # an OBJ's axes: toward the nose, up, toward a wing
TILE = 0.25                     # metres to one repeat of a metal of its own
GUN = 64.0                      # a gunner's gun is at 64 to the metre (acweapon.py)
ALLOY = (54.0, 53.0, 52.0)      # cast aluminium, the shared casting's own colour: the engine in one finish
# The metals that the aircraft share (materials.py), which a part here wears by name: a finish that Jay tunes
# reaches them. The airscrews' flanges, the small nuts and the guns' steel; the castings, pipes and fittings; the filler caps; the tyres.
BLUED, CAST, BRASS, RUBBER = 'materials/gunsteel', 'materials/casting', 'materials/brass', 'materials/rubber'
SHEEN = '2.5'               # the fabric skins' hardness
PLYWOOD, GRAIN = (92.0, 68.0, 46.0), 0.8     # the bulkhead's stain, and how much of the pine's grain shows
BULKHEAD = "# aeg-g4/metals.py: the bulkhead behind the pilot's board"
POSTS = "# aeg-g4/metals.py: the aileron horns' posts"
STEEL, SHINE = (20.0, 21.0, 23.0), (56.0, 58.0, 62.0)       # the jacket's steel, as dark as the D.III's Spandau
# A radiator, in metres: its depth along x, its height, and its width off the centre line; its cores and the slot
# between them, each ((across, up) from its lower inner corner, half its width, half its height).
RADIATOR = ((3.18, 3.385), (0.245, 1.075), (2.19, 2.59))
CORES = [((0.10, 0.455), 0.055, 0.32), ((0.31, 0.455), 0.055, 0.32)]
SLOT = ((0.2, 0.47), 0.012, 0.15)
PLY = 0.02                      # a propeller's plies, in metres

# Each material's roughness, hardness and specularity. surfaces/aeg-g4.py holds the same.
FINISH = {
    'cylinder': (1.0, 1.5, 2.0), 'crankcase': (1.25, 1.25, 2.0), 'manifold': (1.25, 1.0, 1.5),
    'propeller': (0.3, 1.25, 3.0), 'gunjacket': (1.0, 1.25, 2.0), 'gunstock': (1.0, 1.0, 2.5),
    'radiator': (1.25, 1.25, 2.0), 'skid': (1.0, 1.0, 2.5), 'disc': (1.0, 1.0, 1.25),
}
# the conversion's materials that nothing wears after this, and those of this script's that the shared ones replaced
FLAT = ('iron', 'alloy', 'exhaust', 'parabellum', 'aluminium', 'gunsteel', 'brass', 'casting', 'glass')
SOURCES = ('iron', 'alloy', 'exhaust', 'parabellum')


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
    write_material(FOLDER, M, 'cylinder', colour, height, np.dstack((shine,) * 3), gloss, FINISH['cylinder'])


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
    write_material(FOLDER, M, 'crankcase', colour, height, np.dstack((shine,) * 3), 165 + 8 * broad,
                   FINISH['crankcase'])


def manifold():
    """An exhaust pipe's steel, a tile: burnt brown, blued and rusted in patches, scaled, its length along u."""
    w = h = 512
    broad, patch, scale = noise((h, w), 34, 1929), noise((h, w), 12, 1930), noise((h, w), 3.5, 1931)
    streak = noise((h, w), (3, 40), 1932)
    rust = np.clip(0.4 + 0.3 * patch + 0.1 * scale, 0, 1)[..., None]
    blue = np.clip(0.5 * broad - 0.1, 0, 1)[..., None]
    colour = np.array((40.0, 33.0, 29.0)) * (1 - rust) + np.array((62.0, 40.0, 27.0)) * rust
    colour = colour * (1 - 0.6 * blue) + np.array((36.0, 38.0, 46.0)) * 0.6 * blue
    colour *= (1 + 0.05 * streak + 0.03 * scale)[..., None]
    shine = 46 * (1 - 0.45 * rust[..., 0]) * (1 + 0.1 * streak)
    write_material(FOLDER, M, 'manifold', colour, 0.4 * scale + 0.2 * patch, np.dstack((shine,) * 3),
                   105 - 30 * rust[..., 0], FINISH['manifold'])


def radiator():
    """A radiator from ahead: 40 cm across and 83 cm up. A painted shell, riveted about two cores of honeycomb, a
    slot between them; its edges plain, for its sides and top."""
    w, h = 512, 1024
    (_, _), (u0, u1), (a0, a1) = RADIATOR
    u, v = grid(w, h)
    across, up = u * (a1 - a0), v * (u1 - u0)           # metres
    broad, streak = noise((h, w), 40, 1951), noise((h, w), (40, 3), 1952)
    soft = noise((h, w), 5, 1953)
    # the shell in cream paint, as the survivor's is (Ottawa, AEG_GIV_CASM_2012_4.jpg); it was a pale grey green
    colour = np.array((128.0, 122.0, 104.0)) * (1 + 0.09 * broad + 0.05 * streak + 0.015 * soft)[..., None]
    shine = 58 * (1 + 0.1 * broad + 0.06 * streak)
    height = np.full((h, w), 4.0)
    rain = np.clip(0.5 * streak + 0.4 * broad, 0, 1) * np.clip((v - 0.1) * 1.5, 0, 1)
    colour *= (1 - 0.18 * rain)[..., None]              # what has run down it
    cell = 0.0075
    row = np.round(up / (cell * 0.866))
    col = np.round(across / cell - (row % 2) * 0.5)
    r = np.hypot(across - (col + (row % 2) * 0.5) * cell, up - row * cell * 0.866) / (cell * 0.5)
    wall = np.clip((r - 0.5) / 0.4, 0, 1)
    for middle, half_across, half_up in CORES:
        da, du = np.abs(across - middle[0]), np.abs(up - middle[1])
        d = np.maximum(da - half_across, du - half_up)          # metres outside the core
        core = d < 0
        colour[core] = (np.array((6.0, 6.0, 5.0)) + wall[..., None] * np.array((46.0, 35.0, 22.0)))[core]
        colour[core] *= (1 + 0.15 * broad[core] - 0.25 * rain[core])[..., None]
        height[core] = 1.5 * wall[core]
        shine[core] = 10 + 34 * wall[core]
        lip = (d >= 0) & (d < 0.012)
        height[lip] += 2.5 * np.sin(np.pi * d[lip] / 0.012)
        colour[(d >= 0) & (d < 0.002)] *= 0.5
        rivets = [(middle[0] + sa * (half_across + 0.022), middle[1] + t)
                  for sa in (-1, 1) for t in np.arange(-half_up, half_up + 0.01, half_up / 5)]
        rivets += [(middle[0] + t, middle[1] + su * (half_up + 0.022))
                   for su in (-1, 1) for t in (-half_across, 0, half_across)]
        for ca, cu in rivets:
            d = np.hypot(across - ca, up - cu) / 0.004
            head = d < 1
            colour[(d >= 1) & (d < 1.5)] *= 0.6
            colour[head] = (70.0, 72.0, 68.0)
            height[head] += 2.5 * bump(d[head])
            shine[head] = 85
    middle, half_across, half_up = SLOT
    d = np.maximum(np.abs(across - middle[0]) - half_across, np.abs(up - middle[1]) - half_up)
    colour[d < 0] = (7.0, 7.0, 7.0)
    shine[d < 0] = 12
    height[d < 0] = 0
    lip = (d >= 0) & (d < 0.006)
    colour[lip] = (64.0, 67.0, 64.0)
    plain = (u < 0.02) | (v > 0.988)                    # its sides and top
    colour[plain] = (np.array((46.0, 50.0, 49.0)) * (1 + 0.09 * broad)[..., None])[plain]
    height[plain] = 4
    shine[plain] = 58
    write_material(FOLDER, M, 'radiator', colour, height, np.dstack((shine,) * 3), 150 + 8 * broad,
                   FINISH['radiator'])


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
    write_material(FOLDER, M, 'gunjacket', colour, height, shine, 186 + 3 * broad, FINISH['gunjacket'])


def gunstock():
    """Oiled walnut, a tile: its grain along u."""
    w = h = 256
    rings = noise((h, w), (1.6, 40), 1935)
    figure, fibres = noise((h, w), (10, 50), 1936), noise((h, w), (1.2, 14), 1937)
    late = np.clip(0.5 + 0.6 * np.sin(18 * np.pi * grid(w, h)[1] + 1.4 * rings + 2.0 * figure), 0, 1)[..., None]
    colour = (np.array((29.0, 17.0, 10.0)) * (1 - late) + np.array((18.0, 10.0, 6.0)) * late)
    colour *= (1 + 0.08 * figure + 0.05 * fibres)[..., None]
    write_material(FOLDER, M, 'gunstock', colour, 0.25 * fibres + 0.3 * late[..., 0],
                   np.dstack((44 * (1 + 0.06 * figure),) * 3), 170 + 6 * figure, FINISH['gunstock'])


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


def propeller(paths):
    """Paints the propellers' texture: each file's faces lie about its hub, the airscrew's axis along x."""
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
    # the plies, through the blade: one warm orange brown, each ply a shade from the next and a faint glue line
    # between, as the survivor's are (Ottawa, AEG_GIV_CASM_2012_4.jpg); they were bold stripes of walnut and ash
    t = pos[..., X] / PLY + 0.06 * figure
    k, f = np.floor(t), t - np.floor(t)
    edge = np.minimum(f, 1 - f)
    walnut, ash = np.array((72.0, 39.0, 15.0)), np.array((78.0, 43.0, 17.0))
    colour = np.where((k % 2 == 0)[..., None], walnut, ash) * (1 + 0.07 * rings + 0.03 * fibres + 0.06 * figure)[..., None]
    glue = np.clip(1 - edge / 0.06, 0, 1)
    colour *= (1 - 0.1 * glue)[..., None]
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
    write_material(FOLDER, M, 'propeller', colour, height, np.dstack((shine,) * 3), gloss, FINISH['propeller'])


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
    if material.startswith('materials/'):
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


def lay_iron(places):
    """The cylinders' faces, each unrolled about its own cylinder; a cap on the plain of the head."""
    points = np.concatenate(places)
    low, high = points[:, UP].min(), points[:, UP].max()
    out = [None] * len(places)
    one, two = np.eye(3)[X], np.eye(3)[ACROSS]
    for part in pieces(places):
        some = np.concatenate([places[i] for i in part])
        middle = (some.min(0) + some.max(0)) / 2
        for i in part:
            q = places[i] - middle
            if abs(facing(places[i])[UP]) > 0.7:
                out[i] = ('cylinder', [(0.5 + 1.2 * a[X], 0.94 + 0.3 * a[ACROSS]) for a in q])
            else:
                out[i] = ('cylinder', list(zip(about(q, one, two) + 0.5, (places[i][:, UP] - low) / (high - low))))
    return out


def lay_alloy(places):
    """The alloy's faces: the crankcase, the largest part, unrolled about its length; the airscrews' flanges on
    blued steel; the rest on the tile."""
    out = [None] * len(places)
    rest = []
    up, across = np.eye(3)[UP], np.eye(3)[ACROSS]
    for part in pieces(places):
        some = np.concatenate([places[i] for i in part])
        low, high = some.min(0), some.max(0)
        size = high - low
        if size[X] < 0.05 and min(size[UP], size[ACROSS]) > 0.2:        # an airscrew's flange: steel
            for i, laid in zip(part, lay_tile([places[i] for i in part], BLUED)):
                out[i] = laid
            continue
        if len(part) < 1000 or size[X] < 1.0:
            rest += part
            continue
        middle = (low + high) / 2
        for i in part:
            p = places[i]
            if abs(facing(p)[X]) > 0.8:
                rest.append(i)                          # its ends, on the plain casting
            else:
                out[i] = ('crankcase', list(zip((p[:, X] - low[X]) / (high[X] - low[X]),
                                                about(p - middle, up, across) + 0.5)))
    for i, laid in zip(rest, lay_tile([places[i] for i in rest], CAST)):
        out[i] = laid
    return out


def lay_radiator(places):
    """The radiators' faces, among the fittings: the slab that stands over each engine's nose, and the two cores on
    its front. Each is seen from ahead; its sides and top take the plain of the picture's edges."""
    (x0, x1), (u0, u1), (a0, a1) = RADIATOR
    out = [None] * len(places)
    for part in pieces(places):
        some = np.concatenate([places[i] for i in part])
        middle = (some.min(0) + some.max(0)) / 2
        if not (3.1 < middle[X] < 3.5 and u0 < middle[UP] < u1 and a0 < abs(middle[ACROSS]) < a1):
            continue
        for i in part:
            p = places[i]
            n = np.abs(facing(p))
            u = (np.abs(p[:, ACROSS]) - a0) / (a1 - a0)
            v = (p[:, UP] - u0) / (u1 - u0)
            if n[ACROSS] > 0.7:
                u = 0.004 + 0.012 * (p[:, X] - x0) / (x1 - x0)
            elif n[UP] > 0.7:
                v = 0.996 - 0.006 * (p[:, X] - x0) / (x1 - x0)
            out[i] = ('radiator', list(zip(u, v)))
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


def skid():
    """The tail skid, a tile: ash painted black, as the survivor's is (Ottawa, AEG_GIV_CASM_2012_10.jpg), its grain
    along u showing through the paint as relief and a little brown where it has worn."""
    w = h = 256
    rings, figure = noise((h, w), (2.0, 50), 1961), noise((h, w), (12, 60), 1962)
    fibres = noise((h, w), (2.5, 30), 1963)
    late = np.clip(0.5 + 0.55 * np.sin(14 * np.pi * grid(w, h)[1] + 1.5 * rings + 2.0 * figure), 0, 1)[..., None]
    colour = np.array((17.0, 16.0, 15.0)) * (1 - late) + np.array((13.0, 13.0, 13.0)) * late
    colour *= (1 + 0.08 * figure + 0.03 * fibres)[..., None]
    write_material(FOLDER, M, 'skid', colour, 0.1 * fibres + 0.25 * late[..., 0],
                   np.dstack((36 * (1 + 0.06 * figure),) * 3), 150 + 6 * figure, FINISH['skid'])


def disc():
    """A wheel cover's doped fabric, a tile: black, as dark as the tyre, as the survivor's are (Ottawa,
    AEG_GIV_CASM_2012_4.jpg): clouded, a soft weave, hardly a shine."""
    w = h = 256
    broad, soft = noise((h, w), 30, 1965), noise((h, w), 2.5, 1966)
    colour = np.array((19.0, 20.0, 21.0)) * (1 + 0.10 * broad + 0.03 * soft)[..., None]
    write_material(FOLDER, M, 'disc', colour, 0.15 * soft, np.dstack((30 * (1 + 0.08 * broad),) * 3),
                   110 + 6 * broad, FINISH['disc'])


def lay_skid(places):
    """The tail skid, among the tail's fittings: what hangs lowest. It wore one flat orange. The skid itself, a plank
    on edge, takes black-painted ash, the grain along it; the wider fork that it hangs in, blued steel."""
    out = [None] * len(places)
    for part in pieces(places):
        some = np.concatenate([places[i] for i in part])
        if (some.min(0)[UP] + some.max(0)[UP]) / 2 < -0.6:
            fork = np.ptp(some[:, ACROSS]) >= 0.1
            for i in part:
                out[i] = (BLUED, box(places[i], tile_of(BLUED))) if fork else ('skid', box(places[i], (0.4, 0.4)))
    return out


def lay_discs(places):
    """The wheels' covers, among a wheel file's fittings: discs of half a metre and more, a few centimetres through.
    They wore the struts' paint; doped fabric, flat across each."""
    out = [None] * len(places)
    for part in pieces(places):
        size = np.ptp(np.concatenate([places[i] for i in part]), axis=0)
        if min(size[X], size[UP]) > 0.4 and size[ACROSS] < 0.08:
            for i in part:
                out[i] = ('disc', [(q[X] / 0.5, q[UP] / 0.5) for q in places[i]])
    return out


def bulkhead_wood():
    """The bulkhead's own picture: the shared pine's grain, desaturated and darkened to a stained plywood near
    (92, 68, 46), where the pine itself is a loud orange (163, 93, 35). Its relief and shine are the pine's; its
    finish is the instrument board's (the fittings'). Written as bulkhead.jpg, _norm.jpg, _spec.png and .mat."""
    from PIL import Image
    pine = os.path.join(os.path.dirname(FOLDER), '..', 'woods')
    luma = np.asarray(Image.open(os.path.join(pine, 'pine.jpg')).convert('RGB'), float) @ (0.30, 0.59, 0.11)
    grain = 1 + GRAIN * (luma / luma.mean() - 1)
    colour = np.clip(np.array(PLYWOOD) * grain[..., None], 0, 255).round().astype(np.uint8)
    Image.fromarray(colour).save(os.path.join(FOLDER, 'bulkhead.jpg'), quality=92)
    for name in ('pine_norm.jpg', 'pine_spec.png'):
        Image.open(os.path.join(pine, name)).save(os.path.join(FOLDER, name.replace('pine', 'bulkhead')), quality=92)
    open(os.path.join(FOLDER, 'bulkhead.mat'), 'w').write(
        '{\n\tdiffusemap aircraft/aeg-g4/bulkhead\n\troughness 2\n\thardness 1\n\tspecularity 2.5\n'
        '\tnormalmap aircraft/aeg-g4/bulkhead_norm\n\tspecularmap aircraft/aeg-g4/bulkhead_spec\n}\n')


def unglazed(path):
    """Takes the pilot's windscreen away: the source stands a loose pane on his coaming, and the survivor has none
    (Ottawa, AEG_GIV_CASM_2012_8.jpg). The faces moved."""
    lines, kept, glass, n = open(path).read().split('\n'), [], False, 0
    for line in lines:
        if line.startswith('usemtl '):
            glass = line.split()[1] == M + 'glass'
            if glass:
                continue
        if glass and line.startswith('f '):
            n += 1
            continue
        kept.append(line)
    if n:
        open(path, 'w').write('\n'.join(kept))
    return n


def bulkhead(path):
    """Stands a bulkhead across the cockpits' tub behind the pilot's instrument board, which hung free in it: the
    source's tub is one trough from the nose gunner to the pilot, who saw the gunner's legs under his board. The
    bulkhead is the fuselage's section there, in stained plywood of its own (bulkhead_wood), drawn from both sides. A file that has it is
    left."""
    text = open(path).read()
    if BULKHEAD in text:
        return 0
    lines = text.split('\n')
    v = np.array([[float(a) for a in l.split()[1:4]] for l in lines if l.startswith('v ')])
    normals = sum(l.startswith('vn ') for l in lines)
    faces, material = [], None
    for l in lines:
        if l.startswith('usemtl '):
            material = l.split()[1]
        elif l.startswith('f ') and material in (M + 'fittings', M + 'dials', M + 'fuselage'):
            corners = [[int(a) for a in c.split('/')] for c in l.split()[1:]]
            faces.append((material, corners))
    places = [v[[c[0] - 1 for c in corners]] for _, corners in faces]
    skin = [i for i, (material, _) in enumerate(faces) if material == M + 'fuselage']
    inner = [i for i in range(len(faces)) if faces[i][0] != M + 'fuselage']
    tub = board = None
    for part in pieces([places[i] for i in inner]):
        part = [inner[i] for i in part]
        some = np.concatenate([places[i] for i in part])
        size = np.ptp(some, axis=0)
        if faces[part[0]][0] == M + 'dials':
            board = some if board is None else np.concatenate([board, some])
        elif size[X] > 3 and (tub is None or len(part) > len(tub)):
            tub = part
    if tub is None or board is None:
        sys.exit('metals.py: found no tub or no dials for the bulkhead in ' + path)
    x = board[:, X].max() + 0.035                       # a board's thickness ahead of the dials
    # the fuselage's section there (the tub is only a floor between the cockpits): where its skin's edges cross
    # the plane, their hull, a little inside it
    cut = []
    for i in skin:
        p = places[i]
        for a, b in ((0, 1), (1, 2), (2, 0)):
            if (p[a][X] - x) * (p[b][X] - x) < 0:
                t = (x - p[a][X]) / (p[b][X] - p[a][X])
                cut.append((p[a] + t * (p[b] - p[a]))[[ACROSS, UP]])
    cut = np.array(cut)
    middle = cut.mean(0)
    from scipy.spatial import ConvexHull
    hull = cut[ConvexHull(cut).vertices]
    hull = middle + 0.985 * (hull - middle)
    grain = sum(l.startswith('vt ') for l in lines)       # the pine's own, drawn across the plane at 0.8 m a repeat
    out = [BULKHEAD]
    base = len(v)
    out += ['v %.5f %.5f %.5f 0.70 0.70 0.70' % (x, q[1], q[0]) for q in hull]        # x, up, across
    out += ['vt %.4f %.4f' % (q[0] / 0.8, q[1] / 0.8) for q in hull]
    out += ['vn -1 0 0', 'vn 1 0 0', 'usemtl ' + M + 'bulkhead']
    aft, fore = normals + 1, normals + 2
    for k in range(1, len(hull) - 1):
        a, b, c = base + 1, base + k + 1, base + k + 2
        ta, tb, tc = grain + 1, grain + k + 1, grain + k + 2
        out.append('f %d/%d/%d %d/%d/%d %d/%d/%d' % (a, ta, aft, b, tb, aft, c, tc, aft))
        out.append('f %d/%d/%d %d/%d/%d %d/%d/%d' % (a, ta, fore, c, tc, fore, b, tb, fore))
    while lines and not lines[-1]:
        lines.pop()
    open(path, 'w').write('\n'.join(lines + out) + '\n')
    return len(hull) - 2


def posts(path):
    """Joins each aileron horn's two plates, which float a hand above and below the upper wing, with a post through
    it: a square rod of cast metal. A file that has its posts is left."""
    text = open(path).read()
    if POSTS in text:
        return 0
    lines = text.split('\n')
    v = np.array([[float(a) for a in l.split()[1:4]] for l in lines if l.startswith('v ')])
    vn = np.array([[float(a) for a in l.split()[1:4]] for l in lines if l.startswith('vn ')])
    vts = sum(l.startswith('vt ') for l in lines)
    faces, material, sign = [], None, 0.0
    for l in lines:
        if l.startswith('usemtl '):
            material = l.split()[1]
        elif l.startswith('f '):
            corners = [[int(a) for a in c.split('/')] for c in l.split()[1:]]
            if not sign and len(corners[0]) == 3:       # which way a face winds, against its normal
                p = v[[c[0] - 1 for c in corners]]
                sign = np.sign(np.cross(p[1] - p[0], p[2] - p[0]) @ vn[corners[0][2] - 1])
            if material == CAST:
                faces.append(v[[c[0] - 1 for c in corners]])
    plates = []
    for part in pieces(faces):
        some = np.concatenate([faces[i] for i in part])
        low, high = some.min(0), some.max(0)
        if abs(high[ACROSS] + low[ACROSS]) / 2 > 6 and (high - low)[ACROSS] < 0.02 and (high - low).max() < 0.1:
            plates.append((low, high))
    plates.sort(key=lambda p: (round(p[0][ACROSS], 1), p[0][UP]))
    out, sides, n = [POSTS], [], 0
    for lower, upper in zip(plates[::2], plates[1::2]):
        x, a = (lower[0][X] + lower[1][X]) / 2, (lower[0][ACROSS] + lower[1][ACROSS]) / 2
        y0, y1, r = lower[1][UP], upper[0][UP], 0.006
        base = len(v) + 8 * n
        corners = [(x + sx * r, y, a + sa * r) for y in (y0, y1) for sx, sa in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        out += ['v %.5f %.5f %.5f 0.70 0.70 0.70' % c for c in corners]
        for k, normal in enumerate(((0, 0, -1), (1, 0, 0), (0, 0, 1), (-1, 0, 0))):
            out.append('vn %d %d %d' % normal)
            quad = [k, (k + 1) % 4, 4 + (k + 1) % 4, 4 + k]
            p = np.array([corners[i] for i in quad])
            if np.sign(np.cross(p[1] - p[0], p[2] - p[0]) @ np.array(normal)) != sign:
                quad = quad[::-1]
            vt = []
            for i in quad:
                out.append('vt %.5f %.5f' % (corners[i][UP] / 0.25, (corners[i][X] + corners[i][ACROSS]) / 0.25))
                vts += 1
                vt.append(vts)
            index = len(vn) + 4 * n + k + 1
            corner = ['%d/%d/%d' % (base + i + 1, t, index) for i, t in zip(quad, vt)]
            sides += ['f ' + ' '.join(corner[:3]), 'f ' + ' '.join((corner[0], corner[2], corner[3]))]
        n += 1
    while lines and not lines[-1]:
        lines.pop()
    open(path, 'w').write('\n'.join(lines + out + ['usemtl ' + CAST] + sides) + '\n')
    return n


def lay_exhaust(places):
    """The exhaust's faces: the pipes on burnt steel; the hubs' small nuts, of its colour, on blued steel; the
    radiators' caps on brass."""
    out = [None] * len(places)
    for part in pieces(places):
        some = [places[i] for i in part]
        points = np.concatenate(some)
        size = np.ptp(points, axis=0).max()
        cap = size < 0.1 and points[:, UP].mean() > 0.9         # the radiator's filler cap
        laid = lay_tile(some, BRASS if cap else BLUED if size < 0.03 else 'manifold', TILE / 2)
        for i, one in zip(part, laid):
            out[i] = one
    return out


def lay_gun(places):
    """The Parabellum's faces: its butt, the part farthest aft, and its grip, which hangs, on walnut; its barrel's
    jacket, its longest part, unrolled; the rest on blued steel."""
    out = [None] * len(places)
    parts = pieces(places)
    points = [np.concatenate([places[i] for i in part]) for part in parts]
    length = [np.ptp(p, axis=0).max() for p in points]
    aft = min(p[:, X].mean() for p in points)
    for part, p, size in zip(parts, points, length):
        some = [places[i] for i in part]
        if p[:, X].mean() == aft or np.ptp(p[:, UP]) > 2 * np.ptp(p[:, X]):
            laid = lay_tile(some, 'gunstock', 0.12)
        elif size == max(length) and long(some):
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
            if not l.startswith('usemtl ') or (i + 1 < len(kept) and kept[i + 1].startswith('f '))]
    while kept and not kept[-1]:
        kept.pop()
    kept += mapped
    for target in sorted(groups):
        kept += ['usemtl ' + target] + groups[target]
    open(path, 'w').write('\n'.join(kept) + '\n')
    return sum(len(faces) for faces in groups.values())


def main():
    paths = sorted(glob.glob(os.path.join(FOLDER, '*.obj')))
    for paint in (cylinder, crankcase, manifold, radiator, gunjacket, gunstock, skid, disc, bulkhead_wood):
        paint()
    propeller([p for p in paths if os.path.basename(p).startswith('propeller')])
    total = dict.fromkeys(SOURCES + ('fittings', 'posts', 'glass', 'bulkhead'), 0)
    for path in paths:
        scale = GUN if os.path.basename(path).endswith('-gun.obj') else 1.0
        total['iron'] += move(path, 'iron', lay_iron)
        total['alloy'] += move(path, 'alloy', lay_alloy)
        total['exhaust'] += move(path, 'exhaust', lay_exhaust)
        total['parabellum'] += move(path, 'parabellum', lay_gun, scale)
        total['fittings'] += move(path, 'fittings', lay_radiator)
        if os.path.basename(path) == 'tail.obj':
            total['fittings'] += move(path, 'fittings', lay_skid)
        if os.path.basename(path).startswith('wheels'):
            total['fittings'] += move(path, 'fittings', lay_tyres)
            total['fittings'] += move(path, 'fittings', lay_discs)
        if os.path.basename(path).startswith('wing-'):
            total['posts'] += posts(path)
        if os.path.basename(path) == 'aeg-g4.obj':
            total['glass'] += unglazed(path)
            total['bulkhead'] += bulkhead(path)
    # the night finish's sheen: the tops of the fuselage and tailplane turn pale where they catch the light (Ottawa,
    # AEG_GIV_CASM_2012_3.jpg). acdetail.py writes these skins' materials with hardness 1; a broad, stronger shine
    for name in ('fuselage', 'wings', 'tail'):
        file = os.path.join(FOLDER, name + '.mat')
        text = open(file).read()
        shiny = re.sub(r'(?m)^(\s*hardness)\s+\S+', r'\1 %s' % SHEEN, text)
        if shiny != text:
            open(file, 'w').write(shiny)
    for name in FLAT:
        for file in glob.glob(os.path.join(FOLDER, name + '.*')) + glob.glob(os.path.join(FOLDER, name + '_*')):
            os.remove(file)
    print(', '.join('%d %s faces' % (n, name) for name, n in total.items()) if any(total.values())
          else 'the metals have their textures')


if __name__ == '__main__':
    main()
