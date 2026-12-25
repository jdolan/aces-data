#!/usr/bin/env python3
"""
Sharpens the Fokker E.III's iron crosses. Its skin, a sheet 2048 square, drew each on so few texels that the viewer
showed ragged edges, the fuselage's most. The skin and its maps are enlarged to 4096, and each cross is drawn anew over
its old place, in the shape measured from the old one, its edges smooth; its field and its ink keep their grime.
Run after a conversion and the weathering.

Then two things that the photographs show and the source's skin lacks (surfaces/fokker-e3.py names them):
- a cross under each wing, on its white field: the upper one's, copied to the lower surface's own place on the sheet;
- a faint line along each rib of the wings and the elevator, where the fabric lies on it, in the colour alone: from
  above the relief hardly shows them. The ribs stand where the recipe's rib sets put them.

    crosses.py

Run with Python's -I; needs numpy, scipy and Pillow. It marks the texture.jpg that it writes, and leaves one so marked
alone: a weathering run again writes one without the mark.
"""
import glob, os
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..', 'target', 'aces',
                      'models', 'aircraft', 'fokker-e3')
SIZE = 4096
# the square of the old sheet that holds each cross and nothing else dark: the wings', the fuselage's, the rudder's
BOXES = ((196, 909, 466, 1180), (1193, 909, 1463, 1180), (868, 272, 1008, 414), (1185, 682, 1325, 824),
         (890, 1612, 1170, 1920), (1292, 1612, 1572, 1920))
SS = 4                          # supersampled, then averaged down
MARK = b'crosses drawn anew'       # the comment of the JPEG that this wrote


def shape(dark):
    """A cross pattee's centre, its half-width at its waist and at its arms' ends, and its arms' length, measured from
    the texels of its ink."""
    ys, xs = np.nonzero(dark)
    cx, cy = (xs.min() + xs.max() + 1) / 2, (ys.min() + ys.max() + 1) / 2
    length = ((xs.max() + 1 - xs.min()) + (ys.max() + 1 - ys.min())) / 4
    y, x = np.mgrid[0:dark.shape[0], 0:dark.shape[1]] + 0.5

    def half(at):
        """The half-width of the arms at a share of their length from the centre."""
        widths = []
        for along, across in ((x - cx, y - cy), (y - cy, x - cx)):
            for sign in (1, -1):
                line = dark & (np.abs(sign * along - at * length) < 1.0)
                if not line.any():
                    continue
                run = np.unique(np.floor(across[line]))             # this arm's: the unbroken run about its axis
                mine = run[np.argmin(np.abs(run))]
                breaks = np.flatnonzero(np.diff(run) > 2)
                low = run[max([b + 1 for b in breaks if run[b + 1] <= mine], default=0)]
                high = run[min([b for b in breaks if run[b] >= mine], default=len(run) - 1)]
                widths.append((high - low + 1) / 2)
        return float(np.median(widths))

    waist, far = half(0.3), half(0.92)
    end = waist + (far - waist) * ((1 - 0.3) / (0.92 - 0.3)) ** 2
    return cx, cy, waist, max(end, waist), length


def outline(waist, end, length):
    """A cross pattee about the origin: arms that flare in a curve from a square waist."""
    d = np.linspace(waist, length, 32)
    w = waist + (end - waist) * ((d - waist) / (length - waist)) ** 2
    arm = list(zip(d, -w)) + list(zip(d[::-1], w[::-1]))       # each arm ends where the next begins
    points = []
    for c, s in ((1, 0), (0, 1), (-1, 0), (0, -1)):
        points += [(c * x - s * y, s * x + c * y) for x, y in arm]
    return points


def spread(image, known):
    """An image with each texel that is not known taken from the nearest that is."""
    _, at = ndimage.distance_transform_edt(~known, return_indices=True)
    return image[at[0], at[1]]


def redraw(sheet, box):
    """Draws the cross in a box of the 4096 sheet anew."""
    x0, y0, x1, y1 = (c * SIZE // 2048 for c in box)
    area = sheet[y0:y1, x0:x1].astype(float)
    light = area.mean(2)
    mid = (np.percentile(light, 5) + np.percentile(light, 75)) / 2
    lab, n = ndimage.label(light < mid)
    dark = lab == 1 + int(np.argmax(ndimage.sum(light < mid, lab, range(1, n + 1))))     # the cross, not the grime
    cx, cy, waist, end, length = shape(dark)
    over = Image.new('L', ((x1 - x0) * SS, (y1 - y0) * SS), 0)
    ImageDraw.Draw(over).polygon([((cx + x) * SS, (cy + y) * SS) for x, y in outline(waist, end, length)], fill=255)
    cover = np.asarray(over.resize((x1 - x0, y1 - y0), Image.BOX), float)[..., None] / 255
    grown = ndimage.binary_dilation(dark, iterations=16)        # with the soft edge the enlargement left about it
    # what lay under the old cross: the nearest of the field, softened, with the weave's own strength of grain
    soft = ndimage.gaussian_filter(spread(area, ~grown), (9, 9, 0))
    weave = (area - ndimage.gaussian_filter(area, (3, 3, 0))).mean(2)[~grown].std()
    grain = ndimage.gaussian_filter(np.random.default_rng(1915).standard_normal(grown.shape), 0.8)
    field = np.where(grown[..., None], soft + (grain / grain.std() * weave)[..., None], area)
    core = ndimage.binary_erosion(dark, iterations=5)
    cloud = ndimage.gaussian_filter(np.random.default_rng(1916).standard_normal(grown.shape), 9)
    ink = np.median(area[core], axis=0) * (1 + 0.1 * cloud / cloud.std())[..., None]
    # only where the old cross or the new one lies: the field's own weave is left as it is
    touched = (grown | (cover[..., 0] > 0))[..., None]
    sheet[y0:y1, x0:x1] = np.clip(np.where(touched, field * (1 - cover) + ink * cover, area), 0, 255).round()
    return int(round(2 * length))


# the lower surfaces' islands lie this far below the upper ones' on the old sheet, laid out alike
UNDER = 346
RIBS = (('wing', 0.30, 0.37), ('elevator', 0.22, 0.0))     # spacing and offset, in metres: the recipe's rib sets
# the fuselage frame's uprights, which show faintly through the cloth: their spacing, the first one's place along the
# fuselage, a shadow's half-width, where the metal panels begin (all in metres), and how dark the shadow is
FRAME = (0.48, -2.88, 0.02, 1.3, 0.93)
TAPE, SHADE = 0.007, 0.87                                   # a line's half-width in metres, and how dark it is


def under(sheet):
    """Copies each wing's cross and field to the same place under the wing."""
    for box in BOXES[:2]:
        x0, y0, x1, y1 = (c * SIZE // 2048 for c in box)
        m, d = 14 * SIZE // 2048, UNDER * SIZE // 2048      # the field reaches a little past the box
        sheet[y0 - m + d:y1 + m + d, x0 - m:x1 + m] = sheet[y0 - m:y1 + m, x0 - m:x1 + m]


def tapes(sheet):
    """Darkens the skin a little along each rib: each face of a wing's or the elevator's upper and lower surfaces
    gives its texels their place along the span. Counts the texels lined."""
    shade = np.ones(sheet.shape[:2])
    for path in sorted(glob.glob(os.path.join(FOLDER, '*.obj'))):
        v, vt, material = [], [], None
        for line in open(path):
            if line.startswith('v '):
                v.append([float(a) for a in line.split()[1:4]])
            elif line.startswith('vt '):
                vt.append([float(a) for a in line.split()[1:3]])
            elif line.startswith('usemtl '):
                material = line.split()[1]
            elif line.startswith('f ') and material == 'aircraft/fokker-e3/texture':
                corners = [c.split('/') for c in line.split()[1:4]]
                p = np.array([v[int(c[0]) - 1] for c in corners])
                uv = np.array([vt[int(c[1]) - 1] for c in corners])
                n = np.cross(p[1] - p[0], p[2] - p[0])
                frame = os.path.basename(path) == 'fokker-e3.obj'      # the fuselage: its frame's uprights
                if not frame and (abs(p[:, 2]).min() < 0.05 or abs(n[1]) < 0.7 * np.linalg.norm(n)):
                    continue                                    # the rudder; edges
                spacing, offset = RIBS[1][1:] if p[:, 0].mean() < -2.0 else RIBS[0][1:]
                xy = np.stack([uv[:, 0] % 1 * SIZE, (1 - uv[:, 1] % 1) * SIZE], 1)
                x0, y0 = np.floor(xy.min(0)).astype(int)
                x1, y1 = np.ceil(xy.max(0)).astype(int) + 1
                e = np.array([xy[1] - xy[0], xy[2] - xy[0]]).T
                if abs(np.linalg.det(e)) < 1e-9 or x1 - x0 > SIZE // 2:
                    continue
                ys, xs = np.mgrid[y0:y1, x0:x1]
                w = np.linalg.solve(e, np.stack([xs.ravel() + 0.5 - xy[0, 0], ys.ravel() + 0.5 - xy[0, 1]]))
                inside = (w[0] >= -0.01) & (w[1] >= -0.01) & (w[0] + w[1] <= 1.01)
                at = (ys.ravel() % SIZE, xs.ravel() % SIZE)
                if frame:
                    x = p[0, 0] + w[0] * (p[1, 0] - p[0, 0]) + w[1] * (p[2, 0] - p[0, 0])
                    away = np.abs((x - FRAME[1] + FRAME[0] / 2) % FRAME[0] - FRAME[0] / 2)
                    line = np.clip(1 - away / FRAME[2], 0, 1) ** 2 * (x > FRAME[1] - 0.01) * (x < FRAME[3]) * inside
                    shade[at] = np.minimum(shade[at], 1 - (1 - FRAME[4]) * line)
                    continue
                z = np.abs(p[0, 2] + w[0] * (p[1, 2] - p[0, 2]) + w[1] * (p[2, 2] - p[0, 2]))
                away = np.abs((z - offset + spacing / 2) % spacing - spacing / 2)
                line = np.clip(1.5 - away / TAPE, 0, 1) * (z > offset - TAPE) * inside
                shade[at] = np.minimum(shade[at], 1 - (1 - SHADE) * line)
    sheet[:] = np.clip(sheet * shade[..., None], 0, 255).round()
    return int((shade < 1).sum())


def main():
    path = os.path.join(FOLDER, 'texture.jpg')
    if Image.open(path).info.get('comment') == MARK:
        print('the skin is sharp already')
        return
    sheet = np.array(Image.open(path).convert('RGB').resize((SIZE, SIZE), Image.LANCZOS))
    print('crosses %s texels across' % ', '.join(str(redraw(sheet, box)) for box in BOXES))
    under(sheet)
    print('ribs lined over %d texels' % tapes(sheet))
    Image.fromarray(sheet).save(path, quality=90, comment=MARK)
    for name, extra in (('texture_norm.jpg', dict(quality=90)), ('texture_spec.png', dict(optimize=True))):
        p = os.path.join(FOLDER, name)
        Image.open(p).resize((SIZE, SIZE), Image.LANCZOS).save(p, **extra)


if __name__ == '__main__':
    main()
