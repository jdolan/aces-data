"""The B.E.12's cloth as cloth: the normal and specular maps of its wings, its tail and its rudder, drawn from where each
texel lies on the aircraft, and the uprights just showing through its rear fuselage's cloth.

    python3 -I -B scripts/aces/aircraft/raf-be12/relief.py [directory]
    python3 -I -B scripts/aces/aircraft/raf-be12/relief.py --check

The wings' ribs were thin ridges held under 16 degrees (RIB_LIMIT, for a roughness of 2). The fleet's measure is the
Pfalz D.III's, 2.2 mm of sag in a bay of 0.28 m, scaled to each surface's own bay
(aces-sources/plans/relief-brief.md); bristol-scout/relief.py has the way of it, and its functions are used here.

- wings, both, and their four ailerons (`be12_wings`): ribs 0.3285 m apart from 0.32 m, and one on the middle: where
  the old map had them. 2.6 mm of sag; taut at the edges and the tips; the ailerons' hinges open.
  The sheet's charts lie on one another (a stretch of wing on the next, the elevator's top on the tailplane's): worn.py
  keeps every wearer, and a rim is drawn only where all of them have one.
- tailplane and elevator: ribs 0.33 m apart from the middle, as the old map had them; 2.6 mm.
- rudder: ribs 0.207 m apart by the height, near the old map's, which were uneven; 1.6 mm.
- fin: left as it was, plain (NOTES.md).
- rear fuselage (`be12_fuse`): cloth over a braced box behind the cockpits. Half a millimetre of sag between
  uprights on the sides and underneath, behind x = -1.1. No drawing was at hand: the uprights are 0.45 m apart,
  by eye. Forward of that, and the decking, are as they were.
- `cowl` and `panels` are paint: no `surface "metal"`, and a paint's reflectance in their specular maps.
- everything else on the two sheets keeps the old maps' relief, its slopes doubled for `roughness 1`, and its gloss.

The colour takes the hollows' shade once, and no pale tape; a shade moves no hue. relief.json is the stamp of what is
done: a second run changes nothing. `--check` changes nothing: it says, for every chart of every flying surface, how
many of its texels lie in small islands that face the other way from the chart about them.
"""
import importlib.util, json, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('bristol_relief', os.path.join(HERE, '..', 'bristol-scout', 'relief.py'))
br = importlib.util.module_from_spec(spec)
spec.loader.exec_module(br)
ab, al, smoothstep = br.ab, br.al, br.smoothstep
sys.path[:0] = [os.path.join(HERE, '..')]
import worn

ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..'))
DIRECTORY = os.path.join(ROOT, 'target', 'aces', 'models', 'aircraft', 'raf-be12')
FILES = ['raf-be12.obj', 'tail.obj', 'elevator.obj', 'rudder.obj', 'wing-left.obj', 'wing-right.obj',
         'aileron-left.obj', 'aileron-right.obj', 'aileron-left-2.obj', 'aileron-right-2.obj']
BODY, TAIL, ELEVATOR, RUDDER, WING_L, WING_R, AIL_L, AIL_R, AIL_L2, AIL_R2 = range(10)
SIZE = 2048

RIBS = (0.0, ) + tuple(0.32 + 0.3285 * k for k in range(18))     # both wings', by the span
PLANE = tuple(0.33 * k for k in range(8))                         # the tailplane's and the elevator's
RUDDER_RIBS = tuple(-0.66 + 0.207 * k for k in range(9))          # the rudder's, by the height
FRAMES = tuple(-3.35 + 0.45 * k for k in range(6))                # the rear fuselage's uprights, to x = -1.1
FRAME_SAG = 0.0005
WINGS = 2.75                            # be12_wings' specularity: (1 + 2.75)^4 = 198
WAS = 1.25                              # the specularity that the old be12_wings_spec was made for

MAT = """{
	diffusemap aircraft/raf-be12/%s
	normalmap aircraft/raf-be12/%s_norm
	specularmap aircraft/raf-be12/%s_spec
	roughness 1
	specularity %g
}
"""


SURFACES = [('upper wing', (2, 0)), ('lower wing', (2, 0)), ('upper aileron, left', (2, 0)),
            ('upper aileron, right', (2, 0)), ('lower aileron, left', (2, 0)), ('lower aileron, right', (2, 0)),
            ('tailplane', (2, 0)), ('elevator', (2, 0)), ('rudder', (0, 1))]
SPAN = lambda P: np.abs(P[..., 2])
ALONG = [SPAN] * 8 + [lambda P: P[..., 1]]
STATIONS = [RIBS] * 6 + [PLANE] * 2 + [RUDDER_RIBS]


def group(part, p, n):
    """A face's surface in SURFACES, or -1: the cloth is what lies level, and the rudder's two sides."""
    x, y = p[:, 0].mean(), p[:, 1].mean()
    if part == RUDDER:
        return 8 if abs(n[2]) > 0.5 else -1
    if abs(n[1]) <= 0.5:
        return -1
    if part in (BODY, WING_L, WING_R):
        return (0 if y > 0.9 else 1) if x > 0.3 else -1
    return {AIL_L: 2, AIL_R: 3, AIL_L2: 4, AIL_R2: 5, TAIL: 6, ELEVATOR: 7}[part]


def worn_wings(directory):
    return worn.wear(directory, FILES, ('be12_wings', ), SIZE, group, SURFACES)


def wings_sheet(directory, fl, stamp):
    norm, spec = os.path.join(directory, 'be12_wings_norm.jpg'), os.path.join(directory, 'be12_wings_spec.png')
    if stamp.get('be12_wings_norm') == br.digest(norm) and stamp.get('be12_wings_spec') == br.digest(spec):
        print('be12_wings: as it was made, by the stamp')
        return
    w = worn_wings(directory)
    b = w.bake
    zero = np.zeros(b.inside.shape, np.float32)
    parts, cloth = [zero, zero, zero, zero], w.surface >= 0
    for g, (name, axes) in enumerate(SURFACES):
        mask = w.surface == g
        mine = br.cloth(b, mask, ALONG[g](b.P), STATIONS[g], w.rim, br.depth(STATIONS[g]))
        parts = [np.where(mask, m, p) for m, p in zip(mine, parts)]
        print('be12_wings: %-22s %7d texels, %.2f mm of sag' % (name, mask.sum(), br.depth(STATIONS[g]) * 1000))
    sx, sy, refl, alpha, shade = br.finish(b, fl, cloth, b.N[..., 1] < -0.5, parts, WINGS)
    ox, oy = br.doubled(norm)
    sx, sy = np.where(cloth, sx, ox), np.where(cloth, sy, oy)
    rgba = np.asarray(Image.open(spec).convert('RGBA')).astype(np.float32) / 255.0
    exponent = (1.0 + WAS * rgba[..., 3]) ** 4
    alpha = np.where(cloth, alpha, ab.gloss_alpha(exponent, WINGS))
    linear = np.where(rgba[..., :3] <= 0.04045, rgba[..., :3] / 12.92, ((rgba[..., :3] + 0.055) / 1.055) ** 2.4)
    refl3 = np.where(cloth[..., None], refl[..., None], linear)
    ab.save_normals(ab.encode_normals(sx, sy), norm)
    ab.save_specular(refl3.astype(np.float32), alpha.astype(np.float32), spec)
    stamp['be12_wings_norm'], stamp['be12_wings_spec'] = br.digest(norm), br.digest(spec)
    al.shaded(directory, stamp, 'be12_wings', np.where(cloth, shade, 1.0))
    with open(os.path.join(directory, 'be12_wings.mat'), 'w') as f:
        f.write(MAT % ('be12_wings', 'be12_wings', 'be12_wings', WINGS))


def fuse_sheet(directory, stamp):
    norm = os.path.join(directory, 'be12_fuse_norm.jpg')
    if stamp.get('be12_fuse_norm') == br.digest(norm):
        print('be12_fuse: as it was made, by the stamp')
        return
    hull = [('left side', (0, 1)), ('right side', (0, 1)), ('underneath', (0, 2))]

    def box(part, p, n):
        if p[:, 0].min() > FRAMES[-1]:
            return -1
        return 0 if n[2] > 0.7 else 1 if n[2] < -0.7 else 2 if n[1] < -0.7 else -1

    w = worn.wear(directory, FILES, ('be12_fuse', ), SIZE, box, hull)
    b = w.bake
    x = b.P[..., 0]
    keep = (w.surface >= 0) & (x < FRAMES[-1]) & (x > FRAMES[0])
    sides, under = keep & (w.surface < 2), keep & (w.surface == 2)
    d, bay = al.nearest(x, FRAMES)
    t = np.clip(d / (bay / 2), 0, 1)
    frames = np.where(keep, -FRAME_SAG * (1 - (1 - t) ** 2) * smoothstep(0.0, 0.06, w.rim), 0.0).astype(np.float32)
    fx, fy = al.slopes(frames, br.only(b, keep))
    ox, oy = br.doubled(norm)
    ab.save_normals(ab.encode_normals(ox + np.where(keep, fx, 0.0), oy + np.where(keep, fy, 0.0)), norm)
    stamp['be12_fuse_norm'] = br.digest(norm)
    path = os.path.join(directory, 'be12_fuse.mat')
    text = open(path).read()
    assert 'roughness 2' in text or 'roughness 1' in text, path
    with open(path, 'w') as f:
        f.write(text.replace('roughness 2', 'roughness 1'))
    print('be12_fuse: cloth over uprights: sides %d texels, underneath %d' % (sides.sum(), under.sum()))


def painted(directory):
    """`cowl` and `panels` are blue-grey paint (NOTES.md), not bare metal: the flag that made them mirror the sky
    goes, and their specular maps reflect as paint does, 4 in 100, with the rivets' and joints' light and dark kept.
    The gloss, the roughness and the specularity are as they were."""
    for name in ('cowl', 'panels'):
        path = os.path.join(directory, name + '.mat')
        text = open(path).read()
        if 'surface "metal"' in text:
            with open(path, 'w') as f:
                f.write(''.join(line for line in text.splitlines(True) if 'surface "metal"' not in line))
        path = os.path.join(directory, name + '_spec.png')
        rgba = np.asarray(Image.open(path).convert('RGBA')).astype(np.float32) / 255.0
        linear = np.where(rgba[..., :3] <= 0.04045, rgba[..., :3] / 12.92, ((rgba[..., :3] + 0.055) / 1.055) ** 2.4)
        middle = float(np.median(linear))
        if middle > 0.06:
            ab.save_specular((linear * 0.04 / middle).astype(np.float32), rgba[..., 3], path)
            print('%s: paint, its reflectance %.3f to 0.040' % (name, middle))


def check(directory):
    """What the texels' sharing does to each surface (worn.report), and each surface's texels by the way they face:
    the texels in small islands that face against the chart about them."""
    w = worn_wings(directory)
    worn.report(w, SURFACES, ALONG, STATIONS)
    b = w.bake
    for g, (name, axes) in enumerate(SURFACES):
        mask = w.surface == g
        axis = 2 if name == 'rudder' else 1
        line = []
        for facing, side in (('one way', mask & (b.N[..., axis] > 0)), ('the other', mask & (b.N[..., axis] <= 0))):
            lab, n = ndimage.label(side)
            size = np.bincount(lab.ravel())[1:]
            line.append('%s %d charts, %d texels in islands under 2000' % (facing, (size >= 2000).sum(), size[size < 2000].sum()))
        print('%-22s %7d texels: %s' % (name, mask.sum(), '; '.join(line)))


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    directory = args[0] if args else DIRECTORY
    if '--check' in sys.argv:
        return check(directory)
    fl = al.fields()
    path = os.path.join(directory, 'relief.json')
    stamp = json.load(open(path)) if os.path.exists(path) else {}
    wings_sheet(directory, fl, stamp)
    fuse_sheet(directory, stamp)
    painted(directory)
    with open(path, 'w') as f:
        json.dump(stamp, f, indent=1, sort_keys=True)
        f.write('\n')


if __name__ == '__main__':
    main()
