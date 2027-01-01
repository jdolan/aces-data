"""Paints the Caproni Ca.3's own skins, in metres, on the charts that layout.py gives: clear-doped linen over the ribs
of the wings and tail, the nacelle and the booms, the tricolour on the rudders and under the lower wing, the wheels'
covers, the tanks and the propellers. finishes.py calls it."""
import os
import numpy as np

from acmaps import noise, write_material
from wartime import ridge
import finishes as o400
from layout import *

# Colours, by the Ca.36 at Dayton, serial 11504 (photos/caproni-ca3/dayton-*.jpg), which Jay chose as the default on
# 24 December 2026, over the one at Vigna di Valle, which is now the livery `vigna` (LIVERIES, below): clear-doped
# linen gone to honey, every rib plain through it; the nacelle varnished plywood; the lower wing's underside dark red
# outboard to port and green to starboard; the rudders green at the hinge.
LINEN = np.array((176.0, 152.0, 100.0), np.float32)           # clear-doped linen
PLY = np.array((176.0, 152.0, 100.0), np.float32)             # the nacelle, where a livery paints it
GREEN, WHITE, RED = (38, 98, 44), (204, 202, 192), (150, 30, 28)
# What a livery changes (livery(), below): the name its materials take, how plain the ribs' tapes are, the nacelle's
# woods where it is varnished plywood and not paint (its nose section's, and the rest's), the propellers' and the tanks'.
SUFFIX = ''
SERIAL = ('Ca.', ('3',), ' 11504')                            # a part in a tuple is small and raised
SIDES = ('nacelle-side', 'nacelle-starboard')
# the serial's letters: this repository's own, so that a rebuild needs no font of the machine's. The photograph's are a bold
# roman with serifs: Stardos, a slab roman, drawn as a stencil, whose bridges the drawing closes (see hull(), `k`).
FONT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..', 'target', 'aces',
                                     'ui', 'fonts', 'StardosStencil-Bold.ttf'))
TAPES = 1.8
WOODS = (np.array((168.0, 138.0, 84.0), np.float32), np.array((128.0, 68.0, 30.0), np.float32))
PROP = np.array((96.0, 48.0, 26.0), np.float32)
TANK = np.array((92.0, 96.0, 98.0), np.float32)
FINISH = (1.5, 3.25)                                     # roughness and specularity: the old skin's last two

COVER = 0.66                                                  # a wheel's cover reaches this far out, of its radius
COVER_RADIUS = 0.27                                           # the cover's picture, in metres
UNDER_FROM = 4.9                                              # the lower wing's underside is coloured outboard of this
RIBS = 0.38                                                   # the wings' rib spacing; the tail's is 0.3
RIB = 2.2                                                     # a rib's height in texels at the wings' scale


def material(folder, prefix, name, colour, height, shine, gloss, finish=FINISH, gain=1.0):
    """`gain` is what the shine is multiplied by, with the exponent that the gloss gives, to make the specularmap's
    reflectance."""
    name += SUFFIX
    shine = np.round(shine / 2) * 2 * gain * (8 / ((1 + finish[1] * gloss / 255) ** 4 + 2)) ** (1 / 2.2)
    write_material(folder, prefix, name, colour, height, np.dstack((shine,) * 3), gloss, finish)
    with open(os.path.join(folder, name + '.mat'), 'w') as f:
        f.write('{\n\tdiffusemap %s%s\n\troughness %g\n\tspecularity %g\n\tnormalmap %s%s_norm\n'
                '\tspecularmap %s%s_spec\n}\n' % ((prefix, name) + finish + (prefix, name, prefix, name)))


def over(c, rgb, cover, cloud, mottle):
    """Paint over the linen: a little worn, and never brighter than the linen's own clouding lets it be."""
    worn = (0.94 + 0.04 * cloud + 0.02 * mottle)[..., None]
    return c * (1 - cover[..., None]) + np.array(rgb, np.float32) * worn * cover[..., None]


def base(seed):
    cloud = noise((SIZE, SIZE), 80, seed).astype(np.float32)
    mottle = noise((SIZE, SIZE), 18, seed + 1).astype(np.float32)
    weave = noise((SIZE, SIZE), 0.7, seed + 2).astype(np.float32)
    tone = 1 + 0.02 * cloud + 0.012 * mottle + 0.01 * weave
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
        lines = 1 - TAPES * (0.09 if under else 0.045) * tape
        c = colour[area] * lines[..., None]
        if under:                                              # in the shade any clouding reads as blotches
            c = 0.94 * (0.85 * LINEN[None, None] * lines[..., None] + 0.15 * c)
        if name.startswith('lower-under'):
            cover = np.clip((out - UNDER_FROM) * SCALE / 1.5, 0, 1)
            c = over(c, RED if name.endswith('left') else GREEN, cover, 0.2 * cloud[area], 0.2 * mottle[area])
            c = c * (1 - 0.05 * tape * cover)[..., None]       # the ribs show through the paint too
            gloss[area] = np.where(cover > 0.5, 80, gloss[area])
        colour[area], height[area] = c, z
    material(folder, prefix, 'wings', colour, height, shine, gloss)


def hull(folder, prefix):
    cloud, mottle, colour = base(1917)
    height = np.zeros((SIZE, SIZE), np.float32)
    shine = 25 + 2.5 * cloud
    gloss = np.full((SIZE, SIZE), 72, np.float32)
    if WOODS is not None:
        grain = noise((SIZE, SIZE), (0.8, 160), 1931).astype(np.float32)
        broad = noise((SIZE, SIZE), (60, 400), 1932).astype(np.float32)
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
            lines = 1 - TAPES * (0.09 if under else 0.045) * ridge(d, 0.016) * nose
            c = c * lines[..., None]
            if under:
                c = 0.94 * (0.85 * LINEN[None, None] * lines[..., None] + 0.15 * c)
        elif name == 'rudder':
            along, up = RUDDER[0] + px, RUDDER[1] + (h / HS - py)
            d = np.abs((up - 0.14 + 0.125) % 0.25 - 0.125)
            z = 0.15 * ridge(d, 0.019)                          # upright in the sun, a rib shows far more than a wing's
            c = c * (1 - 0.012 * ridge(d, 0.016))[..., None]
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
            along = NACELLE[0] + px
            if WOODS is not None:                               # varnished plywood, its grain along the nacelle
                fore = np.clip((along - 3.75) * HS / 10 + 0.5, 0, 1) if name in SIDES + ('nacelle-top', 'nacelle-under') \
                    else np.full(px.shape, 1.0 if name == 'nacelle-front' else 0.0)
                wood = WOODS[1][None, None] * (1 - fore[..., None]) + WOODS[0][None, None] * fore[..., None]
                c = wood * (1 + 0.04 * grain[area] + 0.025 * broad[area] + 0.02 * cloud[area])[..., None]
                z = 0.08 * grain[area]
                shine[area] = 30
            if SERIAL and name in SIDES:                        # in black on the nose section, behind its join
                from PIL import Image, ImageDraw, ImageFilter, ImageFont
                high = int(0.18 * HS)
                font = ImageFont.truetype(FONT, high)
                mask = Image.new('L', (px.shape[1], px.shape[0]), 0)
                at = ((3.81 - NACELLE[0]) * HS + (x0 - area[1].start), (y0 - area[0].start) + h - (-0.02 - NACELLE[1]) * HS)
                pen, x = ImageDraw.Draw(mask), at[0]
                for part in SERIAL:                             # a part in a tuple is small and raised, as "Ca.3"'s 3
                    raised = isinstance(part, tuple)
                    f = ImageFont.truetype(FONT, int(high * 0.55)) if raised else font
                    pen.text((x, at[1]), part[0] if raised else part, fill=255, font=f)
                    x += pen.textlength(part[0] if raised else part, font=f)
                k = int(high * 0.06) // 2 * 2 + 1               # the stencil's bridges closed: a bold roman, with serifs
                mask = mask.filter(ImageFilter.MaxFilter(k)).filter(ImageFilter.MinFilter(k))
                ink = np.asarray(mask, np.float32) / 255
                if name == 'nacelle-side':                      # the port side is seen from its other face
                    cols = np.nonzero(ink.max(0) > 0)[0]
                    ink[:, cols[0]:cols[-1] + 1] = ink[:, cols[0]:cols[-1] + 1][:, ::-1].copy()
                c = c * (1 - 0.9 * ink)[..., None] + 0.9 * ink[..., None] * np.array((22.0, 20.0, 19.0), np.float32)
            if name in SIDES:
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
    """The tanks behind the pilots: sheet metal, painted drab, dull. No grain: its faces lie each their own way."""
    n = 256
    cloud = noise((n, n), 40, 1918).astype(np.float32)
    fine = noise((n, n), 3, 1919).astype(np.float32)
    colour = TANK[None, None] * (1 + 0.04 * cloud + 0.015 * fine)[..., None]
    material(folder, prefix, 'tank', colour, np.zeros((n, n), np.float32), 40 + 3 * cloud, 90, (1.0, 2.0), gain=1.5)


def propeller(folder, prefix):
    """Laminated ash, varnished pale: seven plies across a blade, straight, close in colour, the grain long and fine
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
    colour = PROP[None, None] * tone[..., None]
    material(folder, prefix, 'propeller', colour, 0.1 * grain * root - 0.2 * glue, 28 * (1 + 0.04 * grain), 110,
             (1.0, 2.0), gain=1.5)


def tyre(folder, prefix):
    """Black rubber, plain and smooth: the shared rubber's relief read as lumps on the nose wheels, in the sun."""
    n = 64
    cloud = noise((n, n), 12, 1920).astype(np.float32)
    colour = np.array((27.0, 27.0, 28.0), np.float32)[None, None] * (1 + 0.03 * cloud)[..., None]
    material(folder, prefix, 'tyre', colour, np.zeros((n, n), np.float32), 16 + 0 * cloud, 60, (1.0, 1.0))


def trim(folder, prefix):
    """The cockpits' rims: dark varnished walnut, a fine grain along u, a metre to the tile."""
    n = 512
    grain = noise((n, n), (1.0, 90), 1921).astype(np.float32)
    broad = noise((n, n), (20, 120), 1922).astype(np.float32)
    colour = np.array((76.0, 47.0, 28.0), np.float32)[None, None] * (1 + 0.06 * grain + 0.04 * broad)[..., None]
    material(folder, prefix, 'trim', colour, 0.1 * grain, 30 * (1 + 0.04 * grain), 105, (1.0, 2.0), gain=1.5)


def boss(folder, prefix):
    """A propeller's boss, 512 by 256: on the left its face, a steel plate with eight bolts about the shaft's nut,
    over the plies' end grain; on the right its side, the plies as bands round it."""
    h, w = 256, 512
    ys, xs = np.mgrid[0:h, 0:w]
    fine = noise((h, w), 2, 1923).astype(np.float32)
    wood = np.array((118.0, 82.0, 46.0), np.float32)
    steel = np.array((40.0, 41.0, 43.0), np.float32)
    # the side: seven plies along v
    band = np.where(np.floor(ys / (h / 7.0)) % 2 == 0, 1.0, 0.9) * (1 - 0.25 * ridge((ys % (h / 7.0)) - 0.5, 1.0))
    colour = wood[None, None] * (band * (1 + 0.03 * fine))[..., None]
    height = np.zeros((h, w), np.float32)
    shine = np.full((h, w), 28.0, np.float32)
    gloss = np.full((h, w), 105.0, np.float32)
    # the face: r is 1 at the boss's edge
    r = np.hypot(xs - 128, ys - 128) / 118.0
    angle = np.arctan2(ys - 128, xs - 128)
    face = xs < 256
    plate = face & (r < 0.86)
    colour[face] = (wood[None, None] * (0.92 + 0.03 * fine)[..., None])[face]
    colour[plate] = (steel[None, None] * (1 + 0.04 * fine)[..., None])[plate]
    shine[plate], gloss[plate] = 50, 120
    edge = np.clip((0.86 - r) * 118 / 3.0, 0, 1)
    height += np.where(face, 1.5 * edge, 0)
    bolts = np.zeros((h, w), np.float32)
    for k in range(8):
        a = k * np.pi / 4 + np.pi / 8
        bolts = np.maximum(bolts, np.clip((0.085 - np.hypot(r * np.cos(angle) - 0.62 * np.cos(a),
                                                         r * np.sin(angle) - 0.62 * np.sin(a))) * 118 / 2.0, 0, 1))
    nut = np.clip((0.26 - r) * 118 / 2.5, 0, 1)
    raised = np.where(face, np.maximum(bolts, nut), 0)
    height += 2.5 * raised
    colour = colour * (1 + 0.25 * raised)[..., None]
    material(folder, prefix, 'boss', colour, height, shine, gloss, (1.0, 2.0), gain=1.5)


def ply(folder, prefix):
    """The cockpits' walls and floor: varnished plywood, a fine grain along u, a metre to the tile."""
    n = 512
    grain = noise((n, n), (1.0, 90), 1924).astype(np.float32)
    broad = noise((n, n), (20, 120), 1925).astype(np.float32)
    colour = np.array((112.0, 80.0, 48.0), np.float32)[None, None] * (1 + 0.05 * grain + 0.04 * broad)[..., None]
    material(folder, prefix, 'ply', colour, 0.08 * grain, 22 * (1 + 0.04 * grain), 90, (1.0, 2.0))


def lining(folder, prefix):
    """The cloth seen from inside a cockpit: the linen, unpainted on this face, dull, half a metre to the tile."""
    n = 256
    weave = noise((n, n), 1, 1926).astype(np.float32)
    colour = 0.86 * LINEN[None, None] * (1 + 0.012 * weave)[..., None]
    material(folder, prefix, 'lining', colour, 0.05 * weave, 12 + 0 * weave, 50, (1.0, 1.0))


# Each livery: what its .skin says of it, and what it sets above.
LIVERIES = {
    # the Ca.36 at Vigna di Valle, 23174 (photos/caproni-ca3/vigna-*.jpg)
    'vigna': ("A Ca.3 as the one at Vigna di Valle wears it: linen and nacelle one ivory paint, nearly white, the ribs "
              "faint, pale ash propellers and drab tanks.",
              dict(LINEN=(178, 171, 146), PLY=(176, 169, 145), TAPES=1.0, WOODS=None, PROP=(128, 90, 50),
                   TANK=(92, 86, 66), SERIAL=())),
}
SWAPPED = ('wings', 'hull', 'tank', 'propeller')


def liveries(folder, prefix):
    """Paints each livery's wings, hull, tanks and propellers beside the default's, and writes its .skin."""
    kept = {k: globals()[k] for k in ('SUFFIX', 'LINEN', 'PLY', 'TAPES', 'WOODS', 'PROP', 'TANK', 'SERIAL')}
    for name, (about, sets) in LIVERIES.items():
        for k, v in sets.items():
            globals()[k] = v if k in ('TAPES', 'SERIAL') or v is None else (tuple(np.array(w, np.float32) for w in v) if k == 'WOODS'
                                                   else np.array(v, np.float32))
        globals()['SUFFIX'] = '-' + name
        wings(folder, prefix)
        hull(folder, prefix)
        tank(folder, prefix)
        propeller(folder, prefix)
        globals().update(kept)
        with open(os.path.join(folder, name + '.skin'), 'w') as f:
            f.write('# %s\n' % about + ''.join('%s%s,%s%s-%s\n' % (prefix, m, prefix, m, name) for m in SWAPPED))


def strut(folder, prefix):
    """The wings' struts: spruce under an orange varnish, bound with dark cord each 55 cm, as both museums' machines
    have them. A tile of 1.1 m, its grain and the strut's length along u."""
    n = 512
    grain = noise((n, n), (1.0, 90), 1941).astype(np.float32)
    broad = noise((n, n), (20, 120), 1942).astype(np.float32)
    along = (np.arange(n) + 0.5) / n * 1.1
    band = ridge(np.abs((along + 0.275) % 0.55 - 0.275), 0.016)[None, :] * np.ones((n, 1), np.float32)
    colour = np.array((142.0, 86.0, 38.0), np.float32)[None, None] * (1 + 0.06 * grain + 0.04 * broad)[..., None]
    colour = colour * (1 - band[..., None]) + np.array((30.0, 24.0, 20.0), np.float32) * band[..., None]
    material(folder, prefix, 'strut', colour, 0.1 * grain + 0.6 * band, 28 * (1 - 0.6 * band), 100 - 40 * band, (1.0, 2.0), gain=1.5)
