#!/usr/bin/env python3
"""
Repaints the Sopwith Snipe's clean skins from the maker's silver dope, which is the RAF Museum's E6655's, to the
paint of a Snipe in France in 1918: PC10, a drab olive, on top and on the sides, and clear-doped cream linen
underneath; the nose's metal stays grey. The maker's markings stay where they are: the yellow fin turns olive, the
black letters on the fuselage's sides white, the roundels on olive get a thin white ring, and the outline letter
under a lower wing goes (photographs: E6938 at Ottawa and the flying F2367, photos/sopwith-snipe/).

    livery.py

Run it after cowl.py and before acwheels.py, while the converted OBJs still hold every face. A skin that is
painted already is left alone. Run with Python's -I; needs numpy, scipy and Pillow.
"""
import glob, os, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'scripts', 'aces'))
import acmaterials as am
import acpainters as painters

CLEAN = os.path.join(ROOT, 'src', 'aces', 'aircraft', 'sopwith-snipe')
SHIPPED = os.path.join(ROOT, 'target', 'aces', 'models', 'aircraft', 'sopwith-snipe')
painters.M = 'aircraft/sopwith-snipe/'
X, UP, ACROSS = 0, 1, 2

PC10 = np.array((79.5, 80.0, 64.5))         # the Camel's, which Jay chose
CREAM = np.array((212.0, 202.0, 178.0))     # its clear-doped undersides
# the maker's palette, as mgg8.py painted its markings
MARKS = dict(blue=(31, 41, 93), red=(176, 38, 46), white=(232, 235, 232), yellow=(217, 147, 34), black=(24, 28, 29))
WHITE = np.array(MARKS['white'], float)
LINES = dict(wings=0.7, tail=0.7, fuselage=1.0)     # how much of the maker's drawn ribs and seams is kept
RING = dict(wings=0.040, fuselage=0.026)            # the white ring's width about a roundel, in metres
LETTER = ((0.95, -0.30, -2.18), (1.77, -0.08, -1.50))       # where the maker's outline letter is
BAYS = 230                                                  # four of the wings' rib bays, in texels
UNDERSIDE = dict(wings=-0.35, tail=-0.35, fuselage=-0.6)    # a face whose normal points further down than this


def inside(pos, box):
    """The texels whose place lies in a box of the model's: (x, up, left) at its two corners."""
    return np.all((pos >= box[0]) & (pos <= box[1]), axis=-1)


def covered(size, faces):
    """The texels that the faces cover: raster() gives the rest their nearest's place."""
    image = Image.new('1', (size, size), 0)
    draw = ImageDraw.Draw(image)
    for _, uv in faces:
        draw.polygon([(u * size - 0.5, (1 - v) * size - 0.5) for u, v in uv], fill=1, outline=1)
    return np.array(image)


def smooth_normals(path, material):
    """The vertex normals of a file's faces of one material, face by face, in faces_of()'s order."""
    vn, found, current = [], [], None
    for line in open(path):
        if line.startswith('vn '):
            vn.append([float(a) for a in line.split()[1:4]])
        elif line.startswith('usemtl '):
            current = line.split()[1]
        elif line.startswith('f ') and current == painters.M + material:
            found.append([int(c.split('/')[2]) - 1 for c in line.split()[1:]])
    return [np.array([vn[i] for i in face]) for face in found]


def paint(name, image, objs, metal):
    """One skin repainted: `image` its texels, `metal` the rows of it that are the nose's metal."""
    size = image.shape[0]
    faces = [f for path in objs for f in painters.faces_of(path, name)]
    uvs = [uv for _, uv in faces]
    pos, nrm = painters.raster(size, uvs, [p for p, _ in faces])
    # which way the skin faces, smoothed across its triangles, so that the linen's edge isn't saw-toothed
    soft = painters.raster(size, uvs, [n for path in objs for n in smooth_normals(path, name)])[0]
    used = covered(size, faces)
    # the margins about each chart take their nearest texel's place, so that they're painted as it is
    near = ndimage.distance_transform_edt(~used, return_distances=False, return_indices=True)
    pos, nrm, soft = (a[near[0], near[1]] for a in (pos, nrm, soft))
    soft /= np.maximum(np.linalg.norm(soft, axis=-1, keepdims=True), 1e-9)

    far = {m: np.linalg.norm(image - np.array(c, float), axis=-1) for m, c in MARKS.items()}
    mark = {m: d < 34 for m, d in far.items()}
    marked = np.logical_or.reduce(list(mark.values()))
    light = image.mean(-1)
    silver = ~marked & (np.ptp(image, axis=-1) < 22) & (light > 92) & (light < 215)
    if np.median(light[silver]) < 120:
        return None

    under = soft[..., UP] < UNDERSIDE[name]
    bare = np.zeros_like(used)
    if metal:
        bare[metal[0]:metal[1]] = True

    # the maker's lines, and nothing broader: each texel's light over its surroundings' own, of the silver alone
    spread = lambda a: ndimage.gaussian_filter(a, 9)
    mean = spread(np.where(silver, light, 0.0)) / np.maximum(spread(silver.astype(float)), 1e-6)
    detail = np.where(silver & (mean > 1), light / np.maximum(mean, 1), 1.0)
    detail = 1 + LINES[name] * (np.clip(detail, 0.8, 1.14) - 1)

    fabric = np.where(under[..., None], CREAM, PC10) * detail[..., None]

    # what each marking is painted now
    new = {m: np.array(c, float) * np.ones(image.shape) for m, c in MARKS.items()}
    new['yellow'] = fabric
    if name == 'fuselage':
        new['black'] = np.where(bare[..., None], new['black'], WHITE)       # the letters; the nose's dark stays
    elif name == 'wings':
        new['black'] = fabric                                               # the outline letter underneath
    else:
        # the tail's skin begins ahead of the serial's last digits, on the fuselage's sides: the rudder's stay black
        aft = (np.abs(pos[..., ACROSS]) > 0.1) & (pos[..., X] > -1.75)
        new['black'] = np.where(aft[..., None], WHITE, new['black'])

    out = fabric.copy()
    for m in MARKS:
        out[mark[m]] = (new[m] * (image / np.maximum(np.array(MARKS[m], float), 24)).mean(-1, keepdims=True)
                        .clip(0.92, 1.08))[mark[m]]
    # anything else that is neither silver nor a marking: the edges that the JPEG left between them, mixed again;
    # and the maker's deeper lines and slots, which keep their darkness over the new paint
    rest = ~marked & ~silver
    nearest = np.argmin(np.stack([far[m] for m in MARKS]), axis=0)
    beside = ndimage.binary_dilation(marked, iterations=3) & rest
    for k, m in enumerate(MARKS):
        here = beside & (nearest == k)
        grey = np.repeat(np.clip(mean[here], 92, 215)[:, None], 3, axis=1)
        to = np.array(MARKS[m], float) - grey
        a = np.clip(((image[here] - grey) * to).sum(1) / (to ** 2).sum(1), 0, 1)[:, None]
        out[here] = a * new[m][here] + (1 - a) * fabric[here]
    lone = rest & ~beside
    out[lone] = fabric[lone] * np.clip(light[lone] / 150.0, 0.55, 1.1)[:, None]
    if name == 'wings':
        out[lone & under] = fabric[lone & under]
    out[bare & ~mark['yellow']] = image[bare & ~mark['yellow']]
    if name == 'wings':
        # The outline letter under a lower wing, whose thin strokes' edges match any dark colour: all of it goes,
        # under the linen from four rib bays along, its ribs with it.
        dark = under & (light < 100) & inside(pos, LETTER)
        rows, columns = np.nonzero(ndimage.binary_dilation(dark, iterations=5) & under)
        out[rows, columns] = out[rows, columns - BAYS]

    if name in RING:
        ring(name, out, pos, nrm, mark['blue'], used)
    return out


def ring(name, out, pos, nrm, blue, used):
    """A thin white ring about each roundel that lies on olive: the top wing's and the fuselage's."""
    for side in (1.0, -1.0):
        if name == 'wings':
            on = (nrm[..., UP] > 0.3) & (pos[..., ACROSS] * side > 1.0)
            on &= np.abs(pos[..., UP] - np.median(pos[blue & used & on, UP])) < 0.2     # not the lower wing under it
            plane = (X, ACROSS)
        else:
            on = (pos[..., ACROSS] * side > 0.15) & (pos[..., X] > -0.8) & (pos[..., X] < 0.4)
            plane = (X, UP)
        here = pos[blue & used & on][:, plane]
        lo, hi = np.percentile(here, 0.2, axis=0), np.percentile(here, 99.8, axis=0)
        middle, radius = (lo + hi) / 2, (hi - lo).max() / 2
        d = np.hypot(pos[..., plane[0]] - middle[0], pos[..., plane[1]] - middle[1])
        a = (np.clip((d - radius) / 0.004 + 0.5, 0, 1) * np.clip((radius + RING[name] - d) / 0.004 + 0.5, 0, 1))
        a = np.where(on & ~blue, a, 0)[..., None]
        out[:] = a * WHITE + (1 - a) * out


def main():
    atlas = am.json.load(open(os.path.join(CLEAN, 'atlas.json')))
    y0, y1 = atlas['fuselage']['metal'][1], atlas['fuselage']['metal'][3]
    objs = sorted(glob.glob(os.path.join(SHIPPED, '*.obj')))
    for name in ('wings', 'tail', 'fuselage'):
        image = np.array(Image.open(os.path.join(CLEAN, name + '.jpg')).convert('RGB')).astype(float)
        out = paint(name, image, objs, (y0, y1) if name == 'fuselage' else None)
        if out is None:
            print('%s is painted already' % name)
            continue
        picture = Image.fromarray(np.clip(out, 0, 255).round().astype(np.uint8))
        for folder in (CLEAN, SHIPPED):
            am.save_jpeg(picture, os.path.join(folder, name + '.jpg'))
        print('%s painted' % name)


if __name__ == '__main__':
    main()
