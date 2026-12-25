#!/usr/bin/env python3
"""
Gives the parts of the Sopwith Triplane that are not fabric materials of their own, in the shipped OBJs. Its source
paints everything from swatches of a palette (surfaces/sopwith-triplane.py): the struts from one photograph of wood
whose grain ran across half of them, the wires from a near-white point, the cowl, fin, undercarriage and fittings
from one flat black, the tyres from a sheet of tread that read as brickwork.

- the wires and their turnbuckles: the shared gun steel;
- the struts, the cabane and the tail skid (the fuselage's wood swatch): the shared spruce, its grain along each;
- what sampled the black swatch, and the undercarriage's black: black, a paint of this aircraft's own with no relief,
  dark grey so that the cowl shows its shape;
- the tyres (the undercarriage's tread): the shared rubber;
- the Clerget (propeller-hub.obj): its grey on the shared casting, its olive on the shared engine metal, its black on
  the shared enamel.

    finishes.py

A face's part is read from the swatch that its texture coordinates sample. Run with Python's -I, before acleather.py's
block is touched (it stays last); needs numpy, scipy and Pillow. Run it again and only the textures are written.
The laying functions are the AEG G.IV's (aircraft/aeg-g4/metals.py), imported as the Fokker E.III's script does.
"""
import collections, glob, importlib.util, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [SCRIPTS, os.path.join(SCRIPTS, 'surfaces')]
import rewood
from acmaps import noise, write_material

spec = importlib.util.spec_from_file_location('aeg_metals', os.path.join(SCRIPTS, 'aircraft', 'aeg-g4', 'metals.py'))
aeg = importlib.util.module_from_spec(spec)
spec.loader.exec_module(aeg)

FOLDER = os.path.normpath(os.path.join(SCRIPTS, '..', '..', 'target', 'aces', 'models', 'aircraft',
                                       'sopwith-triplane'))
M = 'aircraft/sopwith-triplane/'
aeg.FOLDER, aeg.M = FOLDER, M
CAST, BLUED, ENAMEL = 'materials/casting', 'materials/gunsteel', 'materials/enamel'
RUBBER, IRON, SPRUCE = 'materials/rubber', 'materials/engine', 'woods/spruce'

# the swatches, in texels of 2048 from the sheet's top left: x0, y0, x1, y1
STRUTS = (1214, 470, 1756, 1676)            # the fuselage's
BLACK = (580, 966, 936, 1336)
TREAD = (32, 48, 2000, 1448)                # the undercarriage's
GREY = (1240, 0, 1430, 230)                 # the propeller's sheet: the engine's three
OLIVE = (1430, 20, 1900, 415)
# the black paint's finish: roughness, hardness, specularity
PAINT = (0.0, 1.5, 2.0)


def within(uv, rect):
    x, y = (uv[:, 0].mean() % 1) * 2048, (1 - uv[:, 1].mean() % 1) * 2048
    return rect[0] <= x < rect[2] and rect[1] <= y < rect[3]


def kind(material, uv, hub):
    """What a face is, from its material and the swatch it samples: None for what stays."""
    if material == M + 'wires':
        return 'wires'
    if material == M + 'fuselage':
        return 'struts' if within(uv, STRUTS) else 'black' if within(uv, BLACK) else None
    if material == M + 'gear':
        return 'tyres' if within(uv, TREAD) else 'black'
    if material == M + 'propeller' and hub:
        return 'grey' if within(uv, GREY) else 'olive' if within(uv, OLIVE) else 'enamel'
    return None


def lay_black(places):
    return [('black', aeg.box(p, (0.5, 0.5))) for p in places]


LAY = {
    'wires': lambda q: aeg.lay_tile(q, BLUED),
    'struts': lambda q: aeg.lay_tile(q, SPRUCE),
    'tyres': lambda q: aeg.lay_tile(q, RUBBER),
    'black': lay_black,
    'grey': lambda q: aeg.lay_tile(q, CAST),
    'olive': lambda q: aeg.lay_tile(q, IRON),
    'enamel': lambda q: aeg.lay_tile(q, ENAMEL),
}


def black():
    """Black paint, half a metre a repeat: a dark grey, far darker than it reads in the viewer's sun, with broad
    clouding and no relief at all, so that faces laid flat one by one show no seams."""
    size = 256
    broad = noise((size, size), 60, 1917)
    colour = np.array((23.0, 23.0, 24.0)) * (1 + 0.05 * broad)[..., None]
    shine = np.clip(38 * (1 + 0.05 * broad), 0, 255)
    write_material(FOLDER, M, 'black', colour, np.zeros((size, size)), np.dstack((shine,) * 3),
                   np.full((size, size), 120.0), PAINT)


def move(path):
    """Moves one file's faces to the materials that their kinds take; counts them by kind."""
    body, rest = rewood.read_obj(path)
    v = np.array([[float(a) for a in l.split()[1:4]] for l in body if l.startswith('v ')])
    vt = np.array([[float(a) for a in l.split()[1:3]] for l in body if l.startswith('vt ')])
    hub = os.path.basename(path) == 'propeller-hub.obj'
    kinds, material = collections.defaultdict(list), None
    for k, line in enumerate(body):
        if line.startswith('usemtl '):
            material = line.split()[1]
        elif line.startswith('f '):
            corners = [c.split('/') for c in line.split()[1:]]
            uv = vt[[int(c[1]) - 1 for c in corners]]
            what = kind(material, uv, hub)
            if what:
                kinds[what].append((k, corners, v[[int(c[0]) - 1 for c in corners]]))
    if not kinds:
        return {}
    fresh, groups, gone = [], collections.defaultdict(list), set()
    for what, faces in kinds.items():
        for (k, corners, _), (target, uv) in zip(faces, LAY[what]([f[2] for f in faces])):
            for c, one in zip(corners, uv):
                fresh.append('vt %.5f %.5f' % tuple(one))
                c[1] = str(len(vt) + len(fresh))
            groups[target if '/' in target else M + target].append('f ' + ' '.join('/'.join(c) for c in corners))
            gone.add(k)
    kept = [l for k, l in enumerate(body) if k not in gone]
    kept = [l for i, l in enumerate(kept)                        # no group is left empty
            if not l.startswith('usemtl ') or (i + 1 < len(kept) and kept[i + 1].startswith('f '))]
    while kept and not kept[-1]:
        kept.pop()
    rewood.write_obj(path, kept, rest, len(vt), fresh, {to: groups[to] for to in sorted(groups)})
    return {what: len(faces) for what, faces in kinds.items()}


def main():
    paths = sorted(glob.glob(os.path.join(FOLDER, '*.obj')))
    total = collections.Counter()
    for path in paths:
        total.update(move(path))
    black()
    for name in ('wires', 'gear'):                              # the sheets that nothing wears now
        if not any(M + name + '\n' in open(p).read() for p in paths):
            for file in glob.glob(os.path.join(FOLDER, name + '.*')) + glob.glob(os.path.join(FOLDER, name + '_*')):
                os.remove(file)
    print(', '.join('%d %s faces' % (n, what) for what, n in sorted(total.items())) or 'the parts have their materials')


if __name__ == '__main__':
    main()
