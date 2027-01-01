"""The Halberstadt D.III's cloth as cloth: the normal and specular maps of its wings, its elevator and its rudder, drawn
from where each texel lies on the aircraft, and its fuselage's maps brought to `roughness 1`.

    python3 -I -B scripts/aces/aircraft/halberstadt-d3/relief.py [directory]

Its wings had ribs a quarter of a millimetre high (RIBS = 0.25, for a roughness of 2) under a weave: the light showed
lines, not cloth over ribs. Its elevator and rudder were flat. The fleet's measure is the Pfalz D.III's: 2.2 mm of sag
in a bay (aces-sources/plans/relief-brief.md).

The sheets here are an atlas: charts turned every way, the crosses' plates cut out as charts of their own. So
nothing is laid out in the picture. Each texel's place on the model says what it is: its distance to the nearest
rib by its place along the span, and its distance to the surface's rim in the surface's own outline, which is drawn
from the texels' places, seen from above (`outline`). A cross's plate lies on the wing and takes the wing's relief.

- wings, upper (`wings`) and lower (`lower`): ribs 0.30 m apart, where the old map had them; the cloth sags between
  them and is taut at the leading and the trailing edge, at the tips and along the ailerons' hinge, which is open:
  an aileron is a frame of its own.
- elevator and rudder (on `fuselage`): steel tube under cloth. Neither had ribs drawn and no photograph at hand
  shows them from near: 0.22 m apart, by eye.
- fuselage (`fuselage`, `fuselage-althaus`): its relief is surfaces/halberstadt-d3.py's, drawn by place (hatches,
  nails, the laced seam, longerons and frames under the cloth aft). It was made for a roughness of 2: its slopes are
  doubled for a roughness of 1, and its gloss, which a specularity of 1 held under an exponent of 16, is carried to
  paint's (CLOTH). Nothing of it is drawn again.

The colour takes the hollows' shade once (relief.json is the stamp; a second run changes nothing), and no pale tape.
A shade moves no hue. The fuselage's maps are changed once too, by the same stamp.
"""
import copy, hashlib, json, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, '..', '..'), os.path.join(HERE, '..')]
import acskinbake as ab
from acskinbake import smoothstep
import albatros as al

ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..'))
DIRECTORY = os.path.join(ROOT, 'target', 'aces', 'models', 'aircraft', 'halberstadt-d3')
FILES = ['halberstadt-d3.obj', 'tail.obj', 'elevator.obj', 'rudder.obj', 'wing-left.obj', 'wing-right.obj',
         'aileron-left.obj', 'aileron-right.obj']
BODY, TAIL, ELEVATOR, RUDDER, WING_L, WING_R, AIL_L, AIL_R = range(8)
SIZE = 2048

DEPTH = 0.0022                          # the cloth's sag in a bay: the Pfalz D.III's, and the Albatros D.Va's
RIBS = tuple(0.30 * k for k in range(17))           # the wings', by the span
TAIL_RIBS = tuple(0.22 * k for k in range(8))       # the elevator's, by the span
RUDDER_RIBS = tuple(0.05 + 0.22 * k for k in range(8))   # the rudder's, by the height
TAUT = 0.08                             # the cloth reaches its sag this far from a rim
WINGS, FUSELAGE = 2.75, 2.5             # specularity: (1 + 2.75)^4 = 198, (1 + 2.5)^4 = 150
CLOTH = 34.0                            # the fuselage's paint on cloth and plywood, an exponent, at its old map's median


def digest(path):
    with open(path, 'rb') as f:
        return hashlib.sha1(f.read()).hexdigest()


def only(b, mask):
    c = copy.copy(b)
    c.inside = b.inside & mask
    return c


def outline(u, v, cell=0.004):
    """Each point's distance in metres to the rim of the outline that the points (u, v) fill, seen square on."""
    lo_u, lo_v = u.min() - 0.1, v.min() - 0.1
    iu, iv = ((u - lo_u) / cell).astype(int), ((v - lo_v) / cell).astype(int)
    grid = np.zeros((iu.max() + 26, iv.max() + 26), bool)
    grid[iu, iv] = True
    grid = ndimage.binary_closing(grid, iterations=3)                 # a texel is up to 8 mm: no holes between them
    grid = ndimage.binary_fill_holes(grid)
    return ndimage.distance_transform_edt(grid)[iu, iv] * cell


def cloth(b, mask, along, ribs, rim):
    """Cloth over ribs on the texels `mask`: the place `along` the surface says which rib is nearest, `rim` how far the
    surface's rim is. Returns the height, the tape, the crest and the hollow, the picture's size."""
    d, bay = al.nearest(along, ribs)
    return al.cloth(d, bay, b.P[..., 0], smoothstep(0.0, TAUT, rim) * mask, DEPTH, tape=0.03)


def finish(b, fl, mask, under, parts, specularity):
    """The maps of the cloth on `mask`: `parts` are (height, tape, crest, hollow)."""
    h, tape, crest, hollow = parts
    zero = np.zeros(mask.shape, np.float32)
    K = dict(ply=zero > 1, metal=zero > 1, plain=zero > 1, fabric=mask, under=mask & under, upright=zero > 1,
             joint=zero, pins=zero, studs=zero, edges=zero, tape=0.3 * tape, hollow=hollow, crest=0.3 * crest, gap=zero,
             handled=zero, grimy=zero, tone=zero)
    c = only(b, mask)
    gloss, refl, shade = al.finish(c, fl, K, (1 + specularity) ** 4)
    (sx, sy), refl, alpha, shade = al.maps(c, h, gloss, refl, shade, specularity)
    return sx, sy, refl, alpha, np.minimum(shade, 1.0)                # no pale tape


def surface(b, mask):
    """A level surface's rim distance, the picture's size: its outline seen from above."""
    rim = np.zeros(mask.shape, np.float32)
    rim[mask] = outline(b.P[..., 2][mask], b.P[..., 0][mask])
    return rim


def wing_sheet(directory, fl, stamp, name):
    """A wing's sheet: `wings` the upper, with its ailerons, `lower` the lower."""
    b = ab.bake(directory, FILES, (name, ), SIZE)
    level = np.abs(b.N[..., 1]) > 0.5
    ailerons = b.inside & level & np.isin(b.part, (AIL_L, AIL_R))
    wing = b.inside & level & ~ailerons
    rim = surface(b, wing) + surface(b, ailerons) if ailerons.any() else surface(b, wing)
    mask = wing | ailerons
    parts = cloth(b, mask, np.abs(b.P[..., 2]), RIBS, rim)
    sx, sy, refl, alpha, shade = finish(b, fl, mask, b.N[..., 1] < 0, parts, WINGS)
    bad = ~(np.isfinite(sx) & np.isfinite(sy) & np.isfinite(alpha) & np.isfinite(refl) & np.isfinite(shade))
    sx, sy, shade = np.where(bad, 0.0, sx), np.where(bad, 0.0, sy), np.where(bad, 1.0, shade)
    alpha, refl = np.where(bad, 0.4, alpha), np.where(bad, 0.04, refl)
    ab.save_normals(ab.encode_normals(sx, sy), os.path.join(directory, name + '_norm.jpg'))
    ab.save_specular(refl, alpha, os.path.join(directory, name + '_spec.png'))
    al.shaded(directory, stamp, name, shade)
    write_mat(directory, name, name, WINGS)
    print('%s: %d texels of cloth, %d of them the ailerons\', %d without a place, left flat'
          % (name, mask.sum(), ailerons.sum(), (bad & mask).sum()))


def fuselage_sheet(directory, fl, stamp):
    norm, spec = os.path.join(directory, 'fuselage_norm.jpg'), os.path.join(directory, 'fuselage_spec.png')
    if stamp.get('fuselage_norm') == digest(norm) and stamp.get('fuselage_spec') == digest(spec):
        print('fuselage: as it was made, by the stamp')
        return
    b = ab.bake(directory, FILES, ('fuselage', ), SIZE)
    elevator = b.inside & (b.part == ELEVATOR) & (np.abs(b.N[..., 1]) > 0.5)
    rudder = b.inside & (b.part == RUDDER) & (np.abs(b.N[..., 2]) > 0.5)
    rim = surface(b, elevator)
    rim[rudder] = outline(b.P[..., 0][rudder], b.P[..., 1][rudder])
    he = cloth(b, elevator, np.abs(b.P[..., 2]), TAIL_RIBS, rim)
    hr = cloth(b, rudder, b.P[..., 1], RUDDER_RIBS, rim)
    tail = elevator | rudder
    parts = tuple(np.where(rudder, r, e) for e, r in zip(he, hr))
    sx, sy, refl, alpha, shade = finish(b, fl, tail, b.N[..., 1] < -0.5, parts, FUSELAGE)
    # the rest: the old map's slopes doubled, its gloss carried from under 16 to paint's
    old = np.asarray(Image.open(norm).convert('RGB')).astype(np.float32) / 127.5 - 1.0
    nz = np.maximum(old[..., 2], 0.2)
    ox, oy = np.clip(-old[..., 0] / nz * 2.0, -1.2, 1.2), np.clip(-old[..., 1] / nz * 2.0, -1.2, 1.2)
    sx, sy = np.where(tail, sx, ox), np.where(tail, sy, oy)
    rgba = np.asarray(Image.open(spec).convert('RGBA')).astype(np.float32) / 255.0
    exponent = (1.0 + rgba[..., 3]) ** 4                              # the old specularity was 1
    rest = b.inside & ~tail
    exponent = np.clip(CLOTH * exponent / np.median(exponent[rest]), 6.0, (1 + FUSELAGE) ** 4)
    alpha = np.where(tail, alpha, ab.gloss_alpha(exponent, FUSELAGE))
    linear = np.where(rgba[..., :3] <= 0.04045, rgba[..., :3] / 12.92, ((rgba[..., :3] + 0.055) / 1.055) ** 2.4)
    refl3 = np.where(tail[..., None], refl[..., None], linear)
    ab.save_normals(ab.encode_normals(sx, sy), norm)
    ab.save_specular(refl3.astype(np.float32), alpha.astype(np.float32), spec)
    stamp['fuselage_norm'], stamp['fuselage_spec'] = digest(norm), digest(spec)
    shade = np.where(tail, shade, 1.0)
    for name in ('fuselage', 'fuselage-althaus'):
        al.shaded(directory, stamp, name, shade)
        write_mat(directory, name, 'fuselage', FUSELAGE)
    print('fuselage: %d texels of the elevator, %d of the rudder, %d of the rest' % (elevator.sum(), rudder.sum(), rest.sum()))


MAT = """{
	diffusemap aircraft/halberstadt-d3/%s
	normalmap aircraft/halberstadt-d3/%s_norm
	specularmap aircraft/halberstadt-d3/%s_spec
	roughness 1
	specularity %g
}
"""


def write_mat(directory, material, maps, specularity):
    with open(os.path.join(directory, material + '.mat'), 'w') as f:
        f.write(MAT % (material, maps, maps, specularity))


def main():
    directory = sys.argv[1] if len(sys.argv) > 1 else DIRECTORY
    fl = al.fields()
    path = os.path.join(directory, 'relief.json')
    stamp = json.load(open(path)) if os.path.exists(path) else {}
    wing_sheet(directory, fl, stamp, 'wings')
    wing_sheet(directory, fl, stamp, 'lower')
    fuselage_sheet(directory, fl, stamp)
    with open(path, 'w') as f:
        json.dump(stamp, f, indent=1, sort_keys=True)
        f.write('\n')


if __name__ == '__main__':
    main()
