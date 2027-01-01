#!/usr/bin/env python3
"""
The Zeppelin L 30's relief and gloss: the normal and specular maps of its hull's cloth, its fins and its cars, drawn
from the same measures that convert.py lays its paint by. It runs last in rebuild.sh, and changes no colour.

What the cloth does, and how much. The hull's cover is cotton doped taut over rings and longitudinal girders: flat
facets between the girders, and the rings as lines (L 49 at Bourbonne, L 30 on the field). The model has the facets,
and hollows each of them by 0.2 to 0.6 % of the radius between two main frames, 10 m apart: 2.4 to 7 cm in a panel
3.13 m wide, which is some five times what the cloth did, as the fleet's ribs are drawn. But it is deepest at 5 m,
where the intermediate ring holds the cloth up. So the map lifts the cloth to that ring again, and leaves two
hollows of 5 m to a panel: by 3.3 cm at most, slopes of 2 degrees (the whole of the model's 4.8 cm read as dents
in a low sun). Over each girder the cloth turns on a crest of
4 mm, and at each main frame lies the doped strip over the lacing, 1.5 mm, which the paint has too. The lacing
itself is a cord of a few millimetres, under a texel: it is not drawn, and no photograph shows it from the air.

A texel of the hull's atlas is 9.8 mm along the ship by 12.2 mm round it, since sixteen panels of 10 m by 3.13 m
are laid over the whole hull by turns; of the markings' sheet 14.6 by 9.2 mm; of the fins' 18.1 by 12.7 mm; of the
cars' 6.7 mm. Nothing here is narrower than three texels.

Every panel of the atlas is worn by some thirty panels of the hull, turned either way and narrower toward the bow
and the stern: the relief is the same from either edge, and is a matter of the panel's own two measures, so that it
is true of all of them.

The fins are thin planes of cloth over ribs 1.5 m apart, where the paint has them: the cloth sags 2 cm between
two ribs (slopes of 3 degrees: an upright plane shows a rib far more than a wing does), under a tape on each, and
turns down into the open gap at the hinge, which stays open.

The cars are aluminium sheet, painted: the beads pressed along the upper side, 7 cm apart, stand 5 mm, each 3 cm wide; a joint
across at every metre; the roof's cloth sags between its hoops. The rivets are 1.3 texels across in the paint, and
have no relief.

The reflectances are those of the maps as they stood (31 December, when hardness went): the cloth's 0.060, the
black dope's 0.044, black paint's 0.014, the cars' sheet 0.198 and their roof 0.047. convert.py's own figures are
older, and its maps are replaced here. The gloss is what the specularity of each .mat allows; but the cars keep the
exponent that they had, 4.7: at 10, on a sheet that mirrors the sky, the beads came out as broad uneven stripes from
40 m, where a bead is four pixels wide.

Usage: python3 -I relief.py [directory]
"""
import math, os, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
import convert as cv  # noqa: E402
import acskinbake as ab  # noqa: E402

NAME = 'zeppelin-l30'
BAY, WIDE = 10.0, 3.13                  # a panel of the hull: between two main frames, and between two girders
LIFT = 0.7 * 0.004 * cv.R               # of what the model hollows a panel by at the intermediate ring, over its frames'
CREST = 0.004                           # the cloth's turn over a girder
STRIP = 0.0015                          # the doped strip over the lacing at a main frame
RIBS, RIB_SAG, TAPE = 1.5, 0.020, 0.001  # the fins' ribs, the cloth's sag between two and the tape on one
HINGE = 0.004                           # how far the cloth turns down into the hinge's gap
BEAD, JOINT, HOOP_SAG = 0.005, 0.0008, 0.010

# reflectances, linear: the maps' 69, 59, 31, 123 and 61 of 255
COTTON, BLACK, INK, CAR, ROOF = 0.0595, 0.0437, 0.0137, 0.198, 0.0467
GLOSS = {'cotton': 5.5, 'black': 4.0, 'paint': 4.7, 'roof': 4.0}   # Blinn exponents
# what a material keeps that convert.py does not write
KEEP = {'cars': ['surface "metal"']}


def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def near(d, width):
    return np.exp(-np.square(d / width))


def grid(w, h):
    return np.meshgrid((np.arange(w, dtype=np.float64) + 0.5) / w, (np.arange(h, dtype=np.float64) + 0.5) / h)


def panel(U, S):
    """A panel of the hull's cloth, U along it between two main frames and S across it between two girders: its
    height in metres over the model's own, the strip, the crest and the hollow, each 0 to 1."""
    xm, ym = U * BAY, S * WIDE
    ex, ey = np.minimum(xm, BAY - xm), np.minimum(ym, WIDE - ym)
    soft = lambda a: np.sqrt(a * a + 0.05 ** 2) - 0.05              # the cloth turns over a ring, not an edge
    two = soft(np.sin(2 * math.pi * U)) / soft(1.0)
    one = np.sin(math.pi * U)
    h = LIFT * np.sin(math.pi * S) * (one - two)
    hollow = np.sin(math.pi * S) * two
    strip = smooth(0.09, 0.06, ex)
    crest = near(ey, 0.035)
    return h + CREST * crest + STRIP * strip, strip, crest, hollow


def cloth(strip, crest, hollow, base, tone=1.0):
    """Doped cloth's gloss: the strip has a coat more, the crest is rubbed, and dust lies in the hollow."""
    return base * tone * (1 + 0.35 * strip) * (1 + 0.20 * crest) * (1 - 0.25 * hollow)


def sagging(d, bay, rim):
    """The cloth between two ribs `bay` apart, `d` from the nearer: 0 on the rib to 1 in the middle, and none at
    the piece's rim."""
    t = d / (bay / 2)
    t = np.sqrt(t * t + 0.18 ** 2) - 0.18
    return (1 - (1 - np.clip(t, 0, 1)) ** 2) * rim


def slopes(h, su, sv):
    """A height's slopes along a picture's columns and rows, su and sv metres a texel."""
    gy, gx = np.gradient(h)
    return gx / su, gy / sv


def save_normals(sx, sy, path, dither=True):
    """A PNG, green rising with the height up the picture, as acmaps' maps have it. The cloth's slopes are a degree
    or two over metres, and one step of 8 bits is 0.45 degrees: rounded, they come out as contour lines across every
    panel. So each texel is rounded up or down by chance, in the share that its value has of the step. Under a
    gloss as dull as doped cotton's (an exponent of 10 at most) a texel half a degree off is a hundredth of its
    brightness, which no eye finds; under varnish it would sparkle, and albatros.save_normals forbids it there."""
    n = np.stack([-sx, sy, np.ones_like(sx)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    if dither:
        chance = np.random.default_rng(1916).random(n.shape)
        out = np.floor(n * 127.5 + 127.5 + chance)
    else:                                                 # painted sheet: flat between its beads, every value odd
        out = np.clip(2 * np.round((n * 127.5 + 127.5 - 1) / 2) + 1, 1, 255)
    Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), 'RGB').save(path, optimize=True)


def save_specular(refl, exponent, specularity, path):
    """The reflectance and the gloss, every value even (albatros.save_specular)."""
    a = np.stack([ab.reflectance(refl)] * 3 + [ab.gloss_alpha(exponent, specularity)], -1)
    Image.fromarray(np.clip(2 * np.round(a * 255 / 2), 0, 254).astype(np.uint8), 'RGBA').save(path, optimize=True)


def atlas():
    """The sixteen panels of the hull's atlas: slopes, and the cloth's gloss with each panel's own tone."""
    W, H = cv.PW * cv.COLS, cv.PH * cv.ROWS
    U, S = grid(cv.PW, cv.PH)
    h, strip, crest, hollow = panel(U, S)
    sx, sy = slopes(h, BAY / cv.PW, WIDE / cv.PH)
    gloss = np.zeros((H, W))
    for idx in range(cv.COLS * cv.ROWS):
        x0, y0 = (idx % cv.COLS) * cv.PW, (cv.ROWS - 1 - idx // cv.COLS) * cv.PH
        tone = 1 + 0.10 * math.sin(2.4 * idx + 1.0)                 # each was doped apart
        gloss[y0:y0 + cv.PH, x0:x0 + cv.PW] = cloth(strip, crest, hollow, 1.0, tone)
    return np.tile(sx, (cv.ROWS, cv.COLS)), np.tile(sy, (cv.ROWS, cv.COLS)), gloss


def markings():
    """The three bays by three on either side under the cross and the number: the same panels, and the paint's
    masks as convert.markings_skin lays them (the cross, the number)."""
    W = H = 2048
    col, row = grid(W, H)
    v = 1.0 - row
    side = (v >= 0.5).astype(int)
    U3, V3 = col * 3, (v * 2 - side) * 3
    h, strip, crest, hollow = panel(U3 % 1.0, V3 % 1.0)
    sx, sy = slopes(h, 30.0 / W, 3 * WIDE / (H / 2))
    x = cv.MARK_X + col * 30.0
    r = cv.radius(x)
    cross, number = np.zeros((H, W)), np.zeros((H, W))
    mask = cv.lettering('L 30', (900, 300))
    for sd in (0, 1):
        k0 = cv.MARK_K[sd]
        dv = ((k0 + V3) - (k0 + 1.5)) * 2 * math.pi / cv.GIRDERS * r
        cross += cv.cross(x - 56.0, dv, 3.6, 30.0 / W)[1] * (side == sd)
        up = 1 if sd == 0 else -1
        tu = (78.0 - x) / 10.0 if sd == 0 else (x - 68.0) / 10.0
        tv = 0.5 - (dv * up + 2.9) / 3.4
        inside = (side == sd) & (tu >= 0) & (tu < 1) & (tv >= 0) & (tv < 1)
        number[inside] = mask[(tv[inside] * 299).astype(int), (tu[inside] * 899).astype(int)]
    return sx, sy, cloth(strip, crest, hollow, 1.0), cross, number


def fins():
    """The fins and the control surfaces, which all wear one chart, both faces alike."""
    W, H = 2048, 1024
    col, row = grid(W, H)
    x, s = -97.0 + col * 37.0, (1.0 - row) * 13.0
    inner, outer = cv.radius(x) - 0.3, cv.fin_outer(x)
    gap0, gap1 = cv.HINGE - 0.15, cv.HINGE                           # the control surface ends, and the fin begins
    ends = np.minimum.reduce([np.abs(x + 96.6), np.abs(x - gap0), np.abs(x - gap1), np.abs(x + 60.0)])
    rim = smooth(0.0, 0.35, np.minimum.reduce([s - inner, outer - s, ends]))
    d = np.abs(((x + 97.0) / RIBS + 0.5) % 1 - 0.5) * RIBS
    sag = sagging(d, RIBS, rim)
    tape = smooth(0.045, 0.015, d) * rim
    turn = near(np.minimum(np.abs(x - gap0), np.abs(x - gap1)), 0.06)
    h = -RIB_SAG * sag + TAPE * tape - HINGE * turn
    sx, sy = slopes(h, 37.0 / W, 13.0 / H)
    cross = cv.cross(x + 77.5, s - 9.0, 2.6, 37.0 / W)[1]
    gloss = (1 + 0.35 * tape) * (1 - 0.25 * sag) * (1 - 0.5 * turn)
    return sx, sy, gloss, cross


def cars():
    """The cars' sheet: painted aluminium below, its beads and joints, and the roof's cloth on its hoops."""
    W = H = cv.SHEET
    sx, sy = np.zeros((H, W)), np.zeros((H, W))
    gloss = np.full((H, W), GLOSS['paint'])
    refl = np.full((H, W), CAR)
    for name, (x0, y0, w, h, length, girth, windows) in cv.CHARTS.items():
        col, row = grid(w, h)
        xm, up = col * length, 1.0 - row
        zm = up * girth
        side, top = smooth(0.44, 0.46, up) * smooth(0.80, 0.78, up), smooth(0.80, 0.82, up)
        bead = near(np.abs((zm / 0.07 + 0.5) % 1 - 0.5) * 0.07, 0.014) * side * smooth(0.02, 0.06, col) * smooth(0.98, 0.94, col)
        seam = np.abs((xm + 0.5) % 1.0 - 0.5)
        joint = smooth(0.03, 0.01, seam) * (1 - top)
        hoop = np.abs((xm / 0.5 + 0.5) % 1 - 0.5) * 0.5
        sag = sagging(hoop, 0.5, 1.0) * top
        high = BEAD * bead - JOINT * joint - HOOP_SAG * sag
        if name == 'forward':                             # the radio room's two portholes, in their rims
            for px0 in (0.20, 0.31):
                far = np.hypot((col - px0) * length, (up - 0.62) * girth)
                high += 0.002 * near(far - 0.155, 0.02) - 0.003 * smooth(0.15, 0.12, far)
        gx, gy = slopes(high, length / w, girth / h)
        sx[y0:y0 + h, x0:x0 + w], sy[y0:y0 + h, x0:x0 + w] = gx, gy
        soot = 0.4 * np.clip(1 - col / 0.3, 0, 1)
        g = GLOSS['paint'] * (1 - 0.3 * joint) * (1 - soot)
        gloss[y0:y0 + h, x0:x0 + w] = g * (1 - top) + GLOSS['roof'] * (1 - 0.25 * sag) * top
        refl[y0:y0 + h, x0:x0 + w] = CAR + (ROOF - CAR) * top
    return sx, sy, gloss, refl


def material(directory, name, normal, specular):
    """The .mat: its own values, but a roughness of 1, and its two maps by name."""
    path = os.path.join(directory, name + '.mat')
    lines = [l.strip() for l in open(path).read().splitlines()]
    lines = [l for l in lines if l and l not in '{}' and l.split()[0] not in ('normalmap', 'specularmap', 'roughness')]
    lines = lines[:1] + ['roughness 1'] + lines[1:] + ['normalmap aircraft/%s/%s' % (NAME, normal),
                                                       'specularmap aircraft/%s/%s' % (NAME, specular)]
    lines = [l for l in lines if l not in KEEP.get(name, ())] + list(KEEP.get(name, ()))
    with open(path, 'w') as f:
        f.write('{\n' + ''.join('\t%s\n' % l for l in lines) + '}\n')
    return float([l for l in lines if l.startswith('specularity')][0].split()[1])


def main():
    directory = sys.argv[1] if len(sys.argv) > 1 else cv.OUT
    path = lambda file: os.path.join(directory, file)
    limit = lambda specularity, gloss: np.clip(gloss, 1.5, (1 + specularity) ** 4)

    def drop(*files):                                     # convert.py's own maps, as JPEGs, and the copies
        for file in files:
            if os.path.exists(path(file)):
                os.remove(path(file))

    # the hull: one relief for the cotton and the black dope, which is duller
    sx, sy, gloss = atlas()
    save_normals(sx, sy, path('hull_norm.png'))
    drop('hull_norm.jpg', 'hull_lower_norm.jpg', 'hull_lower_spec.png', 'hull_black_norm.jpg')
    for name, spec, refl, base in (('hull', 'hull_spec', COTTON, 'cotton'), ('hull_lower', 'hull_spec', COTTON, 'cotton'),
                                   ('hull_black', 'hull_black_spec', BLACK, 'black')):
        specularity = material(directory, name, 'hull_norm', spec)
        if name != 'hull_lower':
            save_specular(np.full(gloss.shape, refl), limit(specularity, GLOSS[base] * gloss), specularity, path(spec + '.png'))

    # the markings: black paint on bright cloth does not take its shine; on the black, the pale field is the cloth's
    sx, sy, gloss, cross, number = markings()
    save_normals(sx, sy, path('markings_norm.png'))
    drop('markings_norm.jpg', 'markings-black_norm.jpg')
    for name, refl, base, inked in (('markings', COTTON, 'cotton', cross + number), ('markings-black', BLACK, 'black', cross)):
        specularity = material(directory, name, 'markings_norm', name + '_spec')
        save_specular(refl + (INK - refl) * np.clip(inked, 0, 1), limit(specularity, GLOSS[base] * gloss), specularity,
                      path(name + '_spec.png'))

    sx, sy, gloss, cross = fins()
    save_normals(sx, sy, path('fins_norm.png'))
    drop('fins_norm.jpg', 'fins-black_norm.jpg')
    for name, refl, base in (('fins', COTTON, 'cotton'), ('fins-black', BLACK, 'black')):
        specularity = material(directory, name, 'fins_norm', name + '_spec')
        save_specular(refl + (INK - refl) * cross, limit(specularity, GLOSS[base] * gloss), specularity, path(name + '_spec.png'))

    sx, sy, gloss, refl = cars()
    save_normals(sx, sy, path('cars_norm.png'), dither=False)
    drop('cars_norm.jpg')
    specularity = material(directory, 'cars', 'cars_norm', 'cars_spec')
    save_specular(refl, limit(specularity, gloss), specularity, path('cars_spec.png'))


if __name__ == '__main__':
    main()
