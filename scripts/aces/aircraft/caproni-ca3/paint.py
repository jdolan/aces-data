"""Paints the Caproni Ca.3's own skins, in metres, on the charts that layout.py gives: clear-doped linen over the ribs
of the wings and tail, the nacelle and the booms, the tricolour on the rudders and under the lower wing, the wheels'
covers, the tanks and the propellers. finishes.py calls it."""
import os
import numpy as np

from acmaps import noise, write_material
from wartime import ridge
import finishes as o400
from layout import *

# Colours, as the texture holds them. The viewer's sun is strong: a mid grey reads near white.
LINEN = np.array((156.0, 144.0, 106.0), np.float32)           # clear-doped linen, a warm cream
PLY = np.array((150.0, 139.0, 104.0), np.float32)             # the nacelle, painted as the linen is doped
GREEN, WHITE, RED = (38, 98, 44), (204, 202, 192), (150, 30, 28)
FINISH = (1.5, 1.0, 3.25)                                     # roughness, hardness, specularity: the old skin's last two

COVER = 0.66                                                  # a wheel's cover reaches this far out, of its radius
COVER_RADIUS = 0.27                                           # the cover's picture, in metres
UNDER_FROM = 4.9                                              # the lower wing's underside is coloured outboard of this
RIBS = 0.38                                                   # the wings' rib spacing; the tail's is 0.3
RIB = 2.2                                                     # a rib's height in texels at the wings' scale


def material(folder, prefix, name, colour, height, shine, gloss, finish=FINISH):
    write_material(folder, prefix, name, colour, height, np.dstack((np.round(shine / 2) * 2,) * 3), gloss, finish)
    with open(os.path.join(folder, name + '.mat'), 'w') as f:
        f.write('{\n\tdiffusemap %s%s\n\troughness %g\n\thardness %g\n\tspecularity %g\n\tnormalmap %s%s_norm\n'
                '\tspecularmap %s%s_spec\n}\n' % ((prefix, name) + finish + (prefix, name, prefix, name)))


def over(c, rgb, cover, cloud, mottle):
    """Paint over the linen: a little worn, and never brighter than the linen's own clouding lets it be."""
    worn = (0.94 + 0.04 * cloud + 0.02 * mottle)[..., None]
    return c * (1 - cover[..., None]) + np.array(rgb, np.float32) * worn * cover[..., None]


def base(seed):
    cloud = noise((SIZE, SIZE), 80, seed).astype(np.float32)
    mottle = noise((SIZE, SIZE), 18, seed + 1).astype(np.float32)
    weave = noise((SIZE, SIZE), 0.7, seed + 2).astype(np.float32)
    tone = 1 + 0.035 * cloud + 0.02 * mottle + 0.012 * weave
    return cloud, mottle, LINEN[None, None] * tone[..., None]


def wings(folder, prefix):
    cloud, mottle, colour = base(1915)
    height = np.zeros((SIZE, SIZE), np.float32)
    shine = 25 + 2.5 * cloud
    gloss = np.full((SIZE, SIZE), 72, np.float32)
    for name, top in WING_TOP.items():
        area = (slice(top - G // 2, top + CHORD + G // 2), slice(0, SIZE))
        ys, xs = np.mgrid[area[0], area[1]]
        out = ((xs - G + 0.5) / SCALE).astype(np.float32)
        along = (STATION + (top + CHORD - ys - 0.5) / SCALE).astype(np.float32)
        d = np.abs((out + RIBS / 2) % RIBS - RIBS / 2)
        nose = np.clip((2.6 - along) / 0.3, 0.3, 1)            # the leading edge is plywood: the ribs fade into it
        z = RIB * ridge(d, 0.021) * nose
        for spar in (2.15, 1.1):
            z += 0.5 * ridge(along - spar, 0.03)
        tape = ridge(d, 0.017) * nose
        under = 'under' in name
        # through clear dope a rib shows darker, and from below, against the light, darker still
        lines = 1 - (0.09 if under else 0.045) * tape
        c = colour[area] * lines[..., None]
        if under:                                              # in the shade any clouding reads as blotches
            c = 0.94 * (0.85 * LINEN[None, None] * lines[..., None] + 0.15 * c)
        if name.startswith('lower-under'):
            cover = np.clip((out - UNDER_FROM) * SCALE / 1.5, 0, 1)
            c = over(c, GREEN if name.endswith('left') else RED, cover, 0.2 * cloud[area], 0.2 * mottle[area])
            c = c * (1 - 0.05 * tape * cover)[..., None]       # the ribs show through the paint too
            gloss[area] = np.where(cover > 0.5, 80, gloss[area])
        colour[area], height[area] = c, z
    material(folder, prefix, 'wings', colour, height, shine, gloss)


def hull(folder, prefix):
    cloud, mottle, colour = base(1917)
    height = np.zeros((SIZE, SIZE), np.float32)
    shine = 25 + 2.5 * cloud
    gloss = np.full((SIZE, SIZE), 72, np.float32)
    for name, (x0, y0, w, h) in CHARTS.items():
        area = (slice(max(0, y0 - G // 2), y0 + h + G // 2), slice(max(0, x0 - G // 2), min(SIZE, x0 + w + G // 2)))
        ys, xs = np.mgrid[area[0], area[1]]
        px, py = (xs - x0 + 0.5) / HS, (ys - y0 + 0.5) / HS
        c, z = colour[area], np.zeros(px.shape, np.float32)
        if name.startswith('tail'):
            d = np.abs((px + 0.15) % 0.3 - 0.15)
            along = TAIL + (h / HS - py)
            nose = np.clip((-3.62 - along) / 0.2, 0.3, 1)
            z = RIB * HS / SCALE * ridge(d, 0.019) * nose + 0.5 * ridge(along + 4.62, 0.03)
            under = name.endswith('under')
            lines = 1 - (0.09 if under else 0.045) * ridge(d, 0.016) * nose
            c = c * lines[..., None]
            if under:
                c = 0.94 * (0.85 * LINEN[None, None] * lines[..., None] + 0.15 * c)
        elif name == 'rudder':
            along, up = RUDDER[0] + px, RUDDER[1] + (h / HS - py)
            d = np.abs((up - 0.14 + 0.125) % 0.25 - 0.125)
            z = 0.3 * ridge(d, 0.019)                           # upright in the sun, a rib shows far more than a wing's
            c = c * (1 - 0.02 * ridge(d, 0.016))[..., None]
            third = (RUDDER[0] + 0.01, RUDDER[0] + 0.77, RUDDER[0] + 1.53, RUDDER[0] + 2.31)
            for a, b, rgb in ((third[2], third[3], GREEN), (third[1], third[2], WHITE), (third[0], third[1], RED)):
                cover = np.clip(np.minimum(along - a, b - along) * HS / 1.5 + 0.5, 0, 1).astype(np.float32)
                c = over(c, rgb, cover, cloud[area], mottle[area])
            gloss[area] = 80
        elif name == 'cover':
            r = np.hypot(px - w / HS / 2, py - h / HS / 2)
            z = 1.2 * ridge(r - 0.045, 0.012)                   # the hub's cap under the cloth
            c = c * (1 - 0.05 * ridge(r - 0.045, 0.01))[..., None]
        elif name.startswith('nacelle'):
            c = PLY[None, None] * (c / LINEN[None, None])
            if name == 'nacelle-side':
                along = NACELLE[0] + px
                for station in (0.75, 1.75, 2.75, 3.75):        # the panels' joints
                    z = z - 0.5 * ridge(along - station, 0.004)
                    c = c * (1 - 0.10 * ridge(along - station, 0.004))[..., None]
            gloss[area] = 84
        else:                                                   # a boom: linen over a wooden girder, a frame each 0.55 m
            if name != 'boom-end':
                along = BOOM[0] + px
                d = np.abs((along + 0.275) % 0.55 - 0.275)
                z = 0.4 * ridge(d, 0.016)
                c = c * (1 - 0.025 * ridge(d, 0.014))[..., None]
            if name == 'boom-under':
                c = 0.94 * c
        colour[area], height[area] = c, z
    material(folder, prefix, 'hull', colour, height, shine, gloss)


def tank(folder, prefix):
    """The tanks behind the pilots: sheet metal, painted grey, dull. No grain: its faces lie each their own way."""
    n = 256
    cloud = noise((n, n), 40, 1918).astype(np.float32)
    fine = noise((n, n), 3, 1919).astype(np.float32)
    colour = np.array((84.0, 86.0, 84.0), np.float32)[None, None] * (1 + 0.04 * cloud + 0.015 * fine)[..., None]
    material(folder, prefix, 'tank', colour, np.zeros((n, n), np.float32), 40 + 3 * cloud, 90, (1.0, 1.5, 2.0))


def propeller(folder, prefix):
    """Laminated walnut, varnished: seven plies across a blade, straight, close in colour, the grain long and fine
    along it. By the boss, where the two blades' charts meet, the wood is plain."""
    h, w = 512, 2048
    grain = noise((h, w), (1.2, 260), 2301).astype(np.float32)
    broad = noise((h, w), (40, 300), 2302).astype(np.float32)
    across = ((np.arange(h) + 0.5) / h * BLADE[1])[:, None] * np.ones((1, w), np.float32)
    along = ((np.arange(w) + 0.5) / w * BLADE[0])[None, :] * np.ones((h, 1), np.float32)
    ply = BLADE[1] / 7
    root = np.clip((along - 0.10) / 0.15, 0, 1)
    shade = 1 - root * np.where(np.floor(across / ply) % 2 == 0, 0.0, 0.10)
    glue = root * ridge(across % ply, 0.001)
    tone = shade * (1 + 0.05 * grain * root + 0.03 * broad) * (1 - 0.25 * glue)
    colour = np.array((82.0, 52.0, 31.0), np.float32)[None, None] * tone[..., None]
    material(folder, prefix, 'propeller', colour, 0.1 * grain * root - 0.2 * glue, 28 * (1 + 0.04 * grain), 110,
             (1.0, 1.5, 2.0))
