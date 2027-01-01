"""The B.E.12's cloth as cloth: the normal and specular maps of its wings, its tail and its rudder, drawn from where each
texel lies on the aircraft, and the uprights just showing through its rear fuselage's cloth.

    python3 -I -B scripts/aces/aircraft/raf-be12/relief.py [directory]
    python3 -I -B scripts/aces/aircraft/raf-be12/relief.py --check

The wings' ribs were thin ridges held under 16 degrees (RIB_LIMIT, for a roughness of 2). The fleet's measure is the
Pfalz D.III's, 2.2 mm of sag in a bay of 0.28 m, scaled to each surface's own bay
(aces-sources/plans/relief-brief.md); bristol-scout/relief.py has the way of it, and its functions are used here.

- wings, both, and their four ailerons (`be12_wings`): ribs 0.3285 m apart from 0.32 m, and one on the middle: where
  the old map had them. 2.6 mm of sag; taut at the edges and the tips; the ailerons' hinges open.
- tailplane and elevator: ribs 0.33 m apart from the middle, as the old map had them; 2.6 mm.
- rudder: ribs 0.207 m apart by the height, near the old map's, which were uneven; 1.6 mm.
- fin: left as it was, plain (NOTES.md).
- rear fuselage (`be12_fuse`): cloth over a braced box behind the cockpits. Half a millimetre of sag between
  uprights on the sides and underneath, behind x = -1.1. No drawing was at hand: the uprights are 0.45 m apart,
  by eye. Forward of that, and the decking, are as they were.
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


def surfaces(b):
    """be12_wings' cloth: name, texels, ribs, and the two axes of its outline and the one its ribs are counted along."""
    x, y, z = b.P[..., 0], b.P[..., 1], b.P[..., 2]
    span = np.abs(z)
    level = b.inside & (np.abs(b.N[..., 1]) > 0.5)
    wings = level & np.isin(b.part, (BODY, WING_L, WING_R)) & (x > 0.3)
    rudder = b.inside & (b.part == RUDDER) & (np.abs(b.N[..., 2]) > 0.5)
    return [('upper wing', wings & (y > 0.9), RIBS, (z, x), span),
            ('lower wing', wings & (y < 0.5), RIBS, (z, x), span),
            ('upper ailerons', level & np.isin(b.part, (AIL_L, AIL_R)), RIBS, (z, x), span),
            ('lower ailerons', level & np.isin(b.part, (AIL_L2, AIL_R2)), RIBS, (z, x), span),
            ('tailplane', level & (b.part == TAIL), PLANE, (z, x), span),
            ('elevator', level & (b.part == ELEVATOR), PLANE, (z, x), span),
            ('rudder', rudder, RUDDER_RIBS, (x, y), y)]


def wings_sheet(directory, fl, stamp):
    norm, spec = os.path.join(directory, 'be12_wings_norm.jpg'), os.path.join(directory, 'be12_wings_spec.png')
    if stamp.get('be12_wings_norm') == br.digest(norm) and stamp.get('be12_wings_spec') == br.digest(spec):
        print('be12_wings: as it was made, by the stamp')
        return
    b = ab.bake(directory, FILES, ('be12_wings', ), SIZE)
    zero = np.zeros(b.inside.shape, np.float32)
    parts, cloth = [zero, zero, zero, zero], b.inside & False
    for name, mask, ribs, (u, v), along in surfaces(b):
        mine = br.cloth(b, mask, along, ribs, br.rim_of(mask, u, v), br.depth(ribs))
        parts = [np.where(mask, m, p) for m, p in zip(mine, parts)]
        cloth = cloth | mask
        print('be12_wings: %-14s %7d texels, %.2f mm of sag' % (name, mask.sum(), br.depth(ribs) * 1000))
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
    b = ab.bake(directory, FILES, ('be12_fuse', ), SIZE)
    x, y, z = b.P[..., 0], b.P[..., 1], b.P[..., 2]
    hull = b.inside & (x < FRAMES[-1]) & (x > FRAMES[0])
    sides, under = hull & (np.abs(b.N[..., 2]) > 0.7), hull & (b.N[..., 1] < -0.7)
    frames = np.zeros(x.shape, np.float32)
    for mask, rim in ((sides & (z > 0), br.rim_of(sides & (z > 0), x, y)), (sides & (z <= 0), br.rim_of(sides & (z <= 0), x, y)),
                      (under, br.rim_of(under, x, z))):
        d, bay = al.nearest(x, FRAMES)
        t = np.clip(d / (bay / 2), 0, 1)
        frames = np.where(mask, -FRAME_SAG * (1 - (1 - t) ** 2) * smoothstep(0.0, 0.06, rim), frames)
    keep = sides | under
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


def check(directory):
    """Each flying surface's texels by the way they face. Two charts that touch in the picture are one piece there, so
    the pieces are counted a facing at a time: a fault is an island of one facing, small, within the other."""
    b = ab.bake(directory, FILES, ('be12_wings', ), SIZE)
    for name, mask, ribs, axes, along in surfaces(b):
        axis = 2 if name == 'rudder' else 1
        line = []
        for facing, side in (('one way', mask & (b.N[..., axis] > 0)), ('the other', mask & (b.N[..., axis] <= 0))):
            lab, n = ndimage.label(side)
            size = np.bincount(lab.ravel())[1:]
            line.append('%s %d charts, %d texels in islands under 2000' % (facing, (size >= 2000).sum(), size[size < 2000].sum()))
        print('%-14s %7d texels: %s' % (name, mask.sum(), '; '.join(line)))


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
    with open(path, 'w') as f:
        json.dump(stamp, f, indent=1, sort_keys=True)
        f.write('\n')


if __name__ == '__main__':
    main()
