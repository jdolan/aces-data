#!/usr/bin/env python3
"""
Lays the Gotha G.V's two Mercedes D.IVa engines out on a sheet of their own (engine.jpg), and paints it.

The model gave the engines seven swatches of flat colour, each one part (cylinder heads, crankcase, barrels, camshaft
housing, blocks, pipes and rods, rocker gear and stubs), and every face of a part sat somewhere on its swatch, so no
detail could go where it belongs. Now each part has texels of its own from each of three sides: a face is laid flat
from the side, the top or the front, whichever it faces most, at one scale for the whole engine. The two engines are
one engine moved across, so they share their texels, as do a part's faces on its two sides.

Painted as the photographs show: black enamel on the cylinders' jackets and heads, on the camshaft housing and the
pipes; cast aluminium on the crankcase; browned steel on the rocker gear. On that: oil run down the barrels and the
crankcase's sides and gathered low, dust on what faces up, the jackets' welded seams, the crankcase's flange and its
bolts, and each cylinder's four nuts and two valve caps on its head.

    engine.py

The first run reads the parts from the old swatches and writes engine-layout.json beside this script; later runs read
the parts from that layout, and change nothing. Run it after acsurfaces.py and acdetail.py, which would paint the
sheet over. Run with Python's -I; needs numpy, scipy and Pillow.
"""
import json, os, sys
import numpy as np
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
from acmaps import noise, write_material

FOLDER = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..', 'target', 'aces', 'models', 'aircraft', 'gotha-g5'))
MODELS = ('wing-left.obj', 'wing-right.obj')
LAYOUT = os.path.join(HERE, 'engine-layout.json')
MARK = '# engine.py: the engine laid out by engine-layout.json'
M = 'aircraft/gotha-g5/'
NAME = 'engine'
SIZE = 2048
PAD = 6                         # texels about each piece of the layout
FINISH = (3.0, 3.0)        # roughness and specularity, as engine.mat had them
SIDES = 'xyz'                   # a piece is seen along x (from the front), y (from above) or z (from the side)

# A part: its name, the old swatch it was found by (left, top, right, bottom as fractions of the sheet; the later lie
# over the earlier), its colour, specular colour and gloss, its grain, and whether oil runs down it.
PARTS = (
    ('heads', (0.0, 0.7305, 1.0, 1.0), (40, 40, 41), 42, 120, 0.015, True),
    ('crankcase', (0.0, 0.0, 0.5, 0.2441), (128, 124, 110), 44, 85, 0.035, True),
    ('barrels', (0.0, 0.2441, 0.5, 0.4746), (40, 40, 41), 42, 120, 0.015, True),
    ('camshaft', (0.0, 0.4746, 0.5, 0.7305), (30, 30, 32), 52, 100, 0.02, False),
    ('blocks', (0.5, 0.0, 1.0, 0.4746), (38, 38, 39), 34, 95, 0.02, True),
    ('pipes', (0.5, 0.4746, 1.0, 0.605), (40, 39, 38), 54, 110, 0.02, False),
    ('rocker', (0.5, 0.605, 1.0, 0.855), (86, 78, 68), 64, 125, 0.02, False),
)
STEEL = (92.0, 84.0, 72.0)      # nuts, caps and bolts
DUST = (104.0, 98.0, 86.0)
OIL = (18.0, 15.0, 12.0)
CYLINDERS = 6


# --- the model ----------------------------------------------------------------------------------------------------------

class Model:
    """An OBJ by its lines; texture coordinates are rewritten in place, and new ones go on the end."""

    def __init__(self, path):
        self.path = path
        self.lines = open(path).read().split('\n')
        while self.lines and not self.lines[-1]:
            self.lines.pop()
        self.vt_line = [i for i, l in enumerate(self.lines) if l.startswith('vt ')]
        self.p = np.array([tuple(map(float, l.split()[1:4])) for l in self.lines if l.startswith('v ')])
        self.read_uv()
        self.faces, self.others = [], set()     # engine faces: (line, corners); coordinates anything else uses
        material = None
        for i, l in enumerate(self.lines):
            if l.startswith('usemtl '):
                material = l.split()[1]
            elif l.startswith('f '):
                corners = [[int(x) if x else 0 for x in (c.split('/') + ['', ''])[:3]] for c in l.split()[1:]]
                if material in (M + NAME, M + NAME + '-metal'):     # metal.py's crankcase is the engine's too
                    self.faces.append((i, corners))
                else:
                    self.others.update(c[1] for c in corners if c[1])
        lo = self.p[[c[0] - 1 for _, cs in self.faces for c in cs]].min(0)
        self.local = self.p - lo                # from the engine's own corner: the two engines are one, moved

    def read_uv(self):
        self.uv = np.array([tuple(map(float, self.lines[i].split()[1:3])) for i in self.vt_line])

    def side(self, corners):
        """The side a face is seen from most: 0 from the front, 1 from above, 2 from the side."""
        p = self.local[[c[0] - 1 for c in corners]]
        n = sum(np.cross(p[k] - p[0], p[k + 1] - p[0]) for k in range(1, len(p) - 1))
        return int(np.argmax(np.abs(n)))

    def write(self):
        open(self.path, 'w').write('\n'.join(self.lines) + '\n')


def across(side):
    """The two axes that a side's picture shows: across the sheet, and up it."""
    return {0: (2, 1), 1: (0, 2), 2: (0, 1)}[side]


def old_part(uv):
    x, y = uv[0], 1 - uv[1]
    found = None
    for k, (_, (l, t, r, b), *_) in enumerate(PARTS):
        if l <= x <= r and t <= y <= b:
            found = k
    return found


def layout(models):
    """The parts' pieces, packed in rows onto the sheet, at the largest scale that fits."""
    boxes = {}
    for model in models:
        for _, corners in model.faces:
            k = old_part(model.uv[[c[1] - 1 for c in corners]].mean(0))
            a = model.side(corners)
            p = model.local[[c[0] - 1 for c in corners]]
            lo, hi = boxes.get((k, a), (np.full(3, 1e9), np.full(3, -1e9)))
            boxes[(k, a)] = (np.minimum(lo, p.min(0)), np.maximum(hi, p.max(0)))
    order = sorted(boxes, key=lambda key: (-np.ptp(np.array(boxes[key])[:, across(key[1])[1]]), key))
    scale = 1200.0
    while True:
        pieces, x, y, row = [], 0, 0, 0
        for key in order:
            lo, hi = boxes[key]
            i, j = across(key[1])
            w, h = int(np.ceil((hi[i] - lo[i]) * scale)) + 2 * PAD, int(np.ceil((hi[j] - lo[j]) * scale)) + 2 * PAD
            if x + w > SIZE:
                x, y, row = 0, y + row, 0
            pieces.append(dict(part=PARTS[key[0]][0], side=SIDES[key[1]], rect=[x, y, x + w, y + h],
                               low=[round(float(lo[i]), 4), round(float(lo[j]), 4)],
                               high=[round(float(hi[i]), 4), round(float(hi[j]), 4)]))
            x, row = x + w, max(row, h)
        if y + row <= SIZE and all(p['rect'][2] <= SIZE for p in pieces):
            return dict(scale=round(scale, 2), pieces=pieces)
        scale *= 0.97


def piece_of(pieces, uv):
    u, v = uv[0] * SIZE, (1 - uv[1]) * SIZE
    for n, piece in enumerate(pieces):
        l, t, r, b = piece['rect']
        if l <= u < r and t <= v < b:
            return n
    raise ValueError('an engine face off its layout, at %r' % (uv,))


def lay(model, plan, laid):
    """Each engine face onto its piece: its corners' coordinates written over those that only engine faces used, and
    any more added on the end. Returns how many faces moved."""
    pieces, scale = plan['pieces'], plan['scale']
    index = {(p['part'], p['side']): n for n, p in enumerate(pieces)}
    wanted = []
    for line, corners in model.faces:
        uv = model.uv[[c[1] - 1 for c in corners]].mean(0)
        n = piece_of(pieces, uv) if laid else index[(PARTS[old_part(uv)][0], SIDES[model.side(corners)])]
        piece = pieces[n]
        i, j = across(SIDES.index(piece['side']))
        l, t = piece['rect'][:2]
        out = []
        for c in corners:
            p = model.local[c[0] - 1]
            u = (l + PAD + (p[i] - piece['low'][0]) * scale) / SIZE
            v = 1 - (t + PAD + (piece['high'][1] - p[j]) * scale) / SIZE
            out.append('vt %.5f %.5f' % (u, v))
        wanted.append((line, corners, out))
    if all(model.lines[model.vt_line[c[1] - 1]] == w for _, cs, out in wanted for c, w in zip(cs, out)):
        return 0
    free = sorted(set(c[1] for _, cs in model.faces for c in cs) - model.others)
    slots, moved = {}, 0
    for line, corners, out in wanted:
        changed = False
        for c, w in zip(corners, out):
            if w not in slots:
                if free:
                    slots[w] = free.pop(0)
                    model.lines[model.vt_line[slots[w] - 1]] = w
                else:
                    model.lines.append(w)
                    model.vt_line.append(len(model.lines) - 1)
                    slots[w] = len(model.vt_line)
            changed |= c[1] != slots[w]
            c[1] = slots[w]
        model.lines[line] = 'f ' + ' '.join('/'.join(str(x) if x else '' for x in c).rstrip('/') for c in corners)
        moved += changed
    for n in free:                              # coordinates that no face uses now: kept, so that no index moves
        model.lines[model.vt_line[n - 1]] = 'vt 0 0'
    if MARK not in model.lines:
        model.lines.append(MARK)
    return moved


def facts(model, plan):
    """Where the engine's features lie, in its own metres: the cylinders' middles along it and across it, the barrels'
    height, the height of the crankcase's flange, where it is widest, and the engine's top."""
    part = lambda corners: plan['pieces'][piece_of(plan['pieces'], model.uv[[c[1] - 1 for c in corners]].mean(0))]['part']
    of = lambda name: model.local[[c[0] - 1 for _, cs in model.faces if part(cs) == name for c in cs]]
    barrels, crank = of('barrels'), of('crankcase')
    lo, hi = barrels.min(0), barrels.max(0)
    pitch = (hi[0] - lo[0]) / CYLINDERS
    bins = np.round(crank[:, 1] / 0.02).astype(int)
    width = {b: round(float(np.ptp(crank[bins == b, 2])), 3) for b in set(bins.tolist())}
    flange = 0.02 * max(width, key=lambda b: (width[b], b))
    top = model.local[[c[0] - 1 for _, cs in model.faces for c in cs], 1].max()
    return dict(cylinders=[lo[0] + pitch * (n + 0.5) for n in range(CYLINDERS)], middle=(lo[2] + hi[2]) / 2,
                barrels=(lo[1], hi[1]), flange=flange, top=top)


# --- the sheet ----------------------------------------------------------------------------------------------------------

def paint(plan, where):
    h = w = SIZE
    cloud = noise((h, w), 70, 1917).astype(np.float32)          # broad and faint: dust and handling
    stain = np.clip(noise((h, w), 28, 1918), 0.6, None).astype(np.float32) - 0.6     # a few soft darker stains
    fine = noise((h, w), 2.5, 1919).astype(np.float32)          # the casting's grain, the paint's dust
    runs = noise((h, w), (60, 2.5), 1920).astype(np.float32)    # oil run down, in thin streaks
    colour = np.zeros((h, w, 3), np.float32)
    shine, gloss, height = (np.zeros((h, w), np.float32) for _ in range(3))
    scale, top = plan['scale'], where['top']
    parts = {p[0]: p for p in PARTS}
    for piece in plan['pieces']:
        _, _, rgb, s, g, grain, oily = parts[piece['part']]
        l, t, r, b = piece['rect']
        area = (slice(t, b), slice(l, r))
        rows, cols = np.mgrid[t:b, l:r].astype(np.float32)
        along = piece['low'][0] + (cols - l - PAD) / scale           # metres across the piece
        up = piece['high'][1] - (rows - t - PAD) / scale              # metres up it (from above: across the engine)
        side = piece['side']
        tone = 1 + 0.015 * cloud[area] + grain * fine[area] - 0.05 * stain[area]
        c = np.array(rgb, np.float32)[None, None] * tone[..., None]
        sh = s * (1 + 0.04 * cloud[area] + 0.10 * stain[area])
        gl = np.full(tone.shape, g, np.float32)
        hi = grain * 2 * fine[area]
        if side == 'y':                                              # what faces up holds the dust
            d = np.clip(0.10 + 0.06 * cloud[area], 0, 0.2)[..., None]
            c = c * (1 - d) + np.array(DUST) * d
        else:                                                        # grime gathers low, and oil runs down
            low = np.clip(1 - up / top, 0, 1)
            c *= (1 - 0.18 * low ** 1.5)[..., None]
            if oily:
                o = np.clip((runs[area] - 1.6) * 0.5 * (0.3 + 0.7 * low), 0, 0.3)[..., None]
                c = c * (1 - o) + np.array(OIL) * o
                sh = sh * (1 + 0.8 * o[..., 0])
                gl = gl + 40 * o[..., 0]
        if piece['part'] in ('barrels', 'heads') and side != 'y':    # the jackets' welded seams, at top and foot
            for y0 in (where['barrels'][0] + 0.03, where['barrels'][1] - 0.025):
                seam = np.exp(-((up - y0) / 0.004) ** 2)
                c = c * (1 + 0.5 * seam)[..., None]
                hi = hi + 0.6 * seam
        if piece['part'] == 'crankcase' and side != 'y':             # the flange, and its bolts seen from the side
            line = np.exp(-((up - where['flange']) / 0.004) ** 2)
            c = c * (1 - 0.45 * line)[..., None]
            hi = hi - 0.5 * line
            if side == 'z':
                bolt = np.hypot((along - 0.03) % 0.065 - 0.0325, up - where['flange'] - 0.012) < 0.006
                bolt = ndimage.gaussian_filter(bolt.astype(np.float32), 0.8)
                c = c * (1 - bolt[..., None]) + np.array(STEEL) * bolt[..., None]
                hi, sh = hi + 1.2 * bolt, sh + 40 * bolt
        if piece['part'] == 'heads' and side == 'y':                 # each cylinder's four nuts and two valve caps
            mark = np.zeros(tone.shape, bool)
            for x0 in where['cylinders']:
                for k in range(4):
                    a = np.pi / 4 + k * np.pi / 2
                    mark |= np.hypot(along - x0 - 0.062 * np.cos(a), up - where['middle'] - 0.062 * np.sin(a)) < 0.009
                for dz in (-0.03, 0.03):
                    mark |= np.hypot(along - x0, up - where['middle'] - dz) < 0.017
            mark = ndimage.gaussian_filter(mark.astype(np.float32), 0.8)
            c = c * (1 - mark[..., None]) + np.array(STEEL) * mark[..., None]
            hi, sh, gl = hi + 1.5 * mark, sh + 30 * mark, gl + 10 * mark
        colour[area], shine[area], gloss[area], height[area] = c, sh, gl, hi
    stale = os.path.join(FOLDER, NAME + '_spec.jpg')
    if os.path.exists(stale):
        os.remove(stale)
    # the shine is a reflectance
    write_material(FOLDER, M, NAME, colour, height, (np.dstack((np.round(shine / 2) * 2,) * 3)) *
                       np.expand_dims((8 / ((1 + 3 * gloss / 255) ** 4 + 2)) ** (1 / 2.2), -1),
                   gloss, FINISH)
    with open(os.path.join(FOLDER, NAME + '.mat'), 'w') as f:
        f.write('{\n\tdiffusemap %s%s\n\troughness %g\n\tspecularity %g\n\tnormalmap %s%s_norm\n'
                '\tspecularmap %s%s_spec\n}\n' % ((M, NAME) + FINISH + (M, NAME, M, NAME)))


def main():
    if len(sys.argv) > 1:
        sys.exit('engine.py takes no argument')
    models = [Model(os.path.join(FOLDER, name)) for name in MODELS]
    laid = [MARK in m.lines for m in models]
    if all(laid) and os.path.exists(LAYOUT):
        plan = json.load(open(LAYOUT))
    elif not any(laid):
        plan = layout(models)
        open(LAYOUT, 'w').write(json.dumps(plan, indent=1) + '\n')
    else:
        sys.exit('engine.py: one wing is laid out and the other is not; check them out of git again')
    for name, model, done in zip(MODELS, models, laid):
        moved = lay(model, plan, done)
        if moved:
            model.write()
            model.read_uv()
        print('%s: %d engine faces laid out' % (name, moved))
    paint(plan, facts(models[0], plan))
    print('the engines are painted, at %.0f texels a metre' % plan['scale'])


if __name__ == '__main__':
    main()
