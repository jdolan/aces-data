"""The Rumpler C.IV as a built thing: the normal and specular maps of its wings, its tail and its fuselage, drawn from
where each texel lies on the aircraft.

    python3 -I -B scripts/aces/aircraft/rumpler-c4/relief.py [directory]

Its maps came from acsurfaces.py and acdetail.py, made for a roughness of 2: a comb of low ridges on the wings and
the tail, and on the fuselage nothing but the weave and the paint's scratches. Here the structure is placed in metres
on the model (acskinbake.py), with the tools of aircraft/albatros.py and of aircraft/worn.py, which keeps every
wearer of a texel and measures each cloth surface's rim on the model.

What the fuselage is skinned with is read from the Deutsches Museum's machine (aces-sources/photos/rumpler-c4,
twelve frames; NOTES.md says what they show):

- from the nose's sheets (`cowl` and `spinner`, at x 2.15) back to a laced seam under the observer's ring (LACE), hard
  flat panels in olive-grey paint: butt joints at the frames, a joint along the upper longeron, a square hatch each
  side, and few fasteners. The paint has these joints, and they are where the relief lies (FRAMES, LONGERON, HATCH);
- from the laced seam aft to the tailplane's leading edge (REAR), printed cloth drawn taut over a wire-braced frame:
  an upright every 0.55 m, which the paint has as faint lines (FRAMES), the longerons at the sides' edges. The cloth
  hangs a little in each bay (TAUT_SAG, a quarter of a wing's); the seam's eyelets and cord stand where the paint
  has them (EYELETS);
- the decking round the two cockpits, and the last bay under the tailplane, are plywood on the museum's machine, and
  plain olive. Jay's paint prints lozenge on both: they are flat here, without a bay's sag, under the cloth's gloss.

The wings' ribs are 0.322 m apart from 0.248 m out (RIBS), where the paint has its faint tapes and the old map had
its ridges; the model's own stations, 0.15 m apart above and 0.166 below, are its mesh's, and its sheets are flat
between them. The sag is the fleet's, the Albatros D.III's 3.6 mm in a bay of 0.38 m, by the bay's width (DEPTH:
3.05 mm), which the tools draw five times as deep; at the Pfalz D.III's 2.2 mm the ribs did not read through the
lozenge. The ailerons' hinge and ends are open. Tailplane and elevator take the same stations; the fin's posts and the
rudder's cross tubes are by eye.

The maps are 2048 a side, PNGs, right at `roughness 1`. The colour takes the hollows' shade once (relief.json is the
stamp): a shade moves no hue, and the lozenge keeps its five. The script runs last in convert.sh.
"""
import json, os, sys
import cv2
import numpy as np
from PIL import Image
from scipy import ndimage
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, '..', '..'), os.path.join(HERE, '..')]
import acskinbake as ab
from acskinbake import band, smoothstep
import albatros as al
import worn

ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..'))
AIRCRAFT = 'rumpler-c4'
DIRECTORY = os.path.join(ROOT, 'target', 'aces', 'models', 'aircraft', AIRCRAFT)
FILES = ['rumpler-c4.obj', 'tail.obj', 'elevator.obj', 'rudder.obj', 'wing-left.obj', 'wing-right.obj',
         'aileron-left.obj', 'aileron-right.obj']
BODY, TAIL, ELEVATOR, RUDDER, WING_L, WING_R, AIL_L, AIL_R = range(8)
SIZE = 2048

# Specularity: the sharpest highlight a map can ask for is (1 + s)^4. The fuselage's and the wings' are as they
# were; the tail's was 1.25, which holds its cloth under an exponent of 26, below the dope's own: it takes the wings'.
SPECULARITY = dict(fuselage=2.5, wings=1.75, tail=1.75)

# the fuselage's vertex normals: the mean of the face normals about a corner, this far off (a deviation, in metres),
# of the faces within this angle of its own
SMOOTH, CREASE = 0.04, np.cos(np.radians(30.0))

# --- the wings, in the model's metres: x forward, y up, z along the span
DEPTH = 0.0036 * 0.322 / 0.38           # the cloth's sag in a bay, in life: the Albatros D.III's, by the bay's width
RIBS = tuple(round(0.248 + 0.322 * k, 3) for k in range(19))
SPARS = (0.25, 1.07)                    # behind the leading edge: where the struts stand, above and below
UPPER = dict(root=3.606, spars=SPARS, riblets=0.0, ribs=RIBS, depth=DEPTH)
LOWER = dict(root=99.0, spars=SPARS, riblets=0.0, ribs=RIBS, depth=DEPTH)
LEVEL = 0.6                             # the upper wing is above this, the lower below
HINGE = (3.606, 1.45, -0.016)           # the ailerons' hinge: the span at its inboard end, x there, its sweep a metre
WING_SURFACES = [('upper wing, top', (0, 2)), ('upper wing, bottom', (0, 2)), ('lower wing, top', (0, 2)),
                 ('lower wing, bottom', (0, 2))]

# --- the tail
TAIL_RIBS = RIBS[:6]
FIN_POSTS = (-3.10, -2.70)              # by eye
RUDDER_RIBS = (0.15, 0.40, 0.65, 0.90)  # by eye
FIN_DEPTH = 0.0014
ELEVATOR_HINGE, RUDDER_HINGE = -3.388, -3.547
TAIL_SURFACES = [('tailplane, top', (0, 2)), ('tailplane, bottom', (0, 2)), ('elevator, top', (0, 2)),
                 ('elevator, bottom', (0, 2)), ('fin, left', (0, 1)), ('fin, right', (0, 1)),
                 ('rudder, left', (0, 1)), ('rudder, right', (0, 1))]
PLANE, ELEVATORS, FIN, RUDDERS = (0, 1), (2, 3), (4, 5), (6, 7)

# --- the fuselage. The frames are the paint's upright lines, measured on both sides, which agree; two of them lie
# under the crosses and are set by the pitch of the others, 0.548 m.
FRAMES = (1.846, 1.298, 0.754, 0.198, -0.350, -0.898, -1.446, -2.002, -2.554, -3.098)
LACE = 0.6075                           # the laced seam's middle
EYELETS = (0.575, 0.64, 0.0586, -0.428) # its two rows' x, the eyelets' pitch, and the height of one of the aft row
SEAM = 0.66                             # ahead of this the sides are hard panels
REAR = -2.30                            # behind this too: the bay under the tailplane
DECK = -0.350                           # the decking is hard back to the frame behind the observer's cockpit
BAYS = (0.56, 0.198, -0.350, -0.898, -1.446, -2.002, REAR)          # where the cloth lies on something
LONGERON = 0.377                        # the height of the painted joint along the upper longeron, ahead of the seam
HATCH = (1.759, 1.901, -0.184, -0.028)  # the painted hatch each side: x and y, from and to
NOSE, NOSE_SLOPE = 0.75, 0.35           # lozenge.py's: the olive paint ends at x = NOSE - NOSE_SLOPE * y
TAUT_SAG = 0.004                        # the height of a fuselage bay's sag in the map: a quarter of a wing bay's
STEEP = 0.08                            # the steepest slope on the painted panels: their paint is satin, not varnish
PINS = 0.11                             # a fastener this often along a joint: the museum's panels show few


def wing_group(fi, p, n):
    """The wing surface that a face belongs to (WING_SURFACES)."""
    return (0 if p.mean(0)[1] > LEVEL else 2) + int(n[1] < 0)


def tail_group(fi, p, n):
    """The tail's surface that a face belongs to (TAIL_SURFACES). No face is left out for the way it looks: the
    tailplane's leading edge is rolled, and an outline without its faces is bitten all along."""
    if fi == TAIL:
        if abs(p.mean(0)[2]) < 0.06 and abs(n[2]) > abs(n[1]):
            return 4 + int(n[2] < 0)
        return 0 + int(n[1] < 0)
    if fi == ELEVATOR:
        return 2 + int(n[1] < 0)
    if fi == RUDDER:
        return 6 + int(n[2] < 0)
    return -1


def report(w, surfaces, ways, ribs):
    """What worn.py finds of a sheet's charts that lie on one another."""
    L = w.layers
    print('wearers a texel: %s; past the fourth: %d'
          % ({int(k): int((L.count == k).sum()) for k in np.unique(L.count)}, L.lost))
    worn.report(w, surfaces, ways, ribs)


def save(directory, name, slopes, refl, alpha, sharp=None):
    """A sheet's normal map, a PNG in place of acsurfaces.py's JPEG, and its specular map."""
    sx, sy = slopes
    al.save_normals(sx, sy, os.path.join(directory, name + '_norm.png'),
                    sharp=np.zeros(sx.shape, bool) if sharp is None else sharp)
    if os.path.exists(os.path.join(directory, name + '_norm.jpg')):
        os.remove(os.path.join(directory, name + '_norm.jpg'))
    al.save_specular(refl, alpha, os.path.join(directory, name + '_spec.png'))
    with open(os.path.join(directory, name + '.mat'), 'w') as f:
        f.write(MAT % (name, name, name, SPECULARITY[name]))


def big(directory, name, a):
    """A map's picture at its diffuse map's size."""
    side = Image.open(os.path.join(directory, name + '.jpg')).size
    return cv2.resize(a.astype(np.float32), side, interpolation=cv2.INTER_LINEAR)


def wings(directory, fl, stamp):
    """The wings' sheet, as albatros.flying draws a wing."""
    w = worn.wear(directory, FILES, ('wings', ), SIZE, wing_group, WING_SURFACES)
    span = lambda P: np.abs(P[..., 2])
    report(w, WING_SURFACES, [span] * 4, [RIBS] * 4)
    b = w.bake
    cloth = b.inside & (w.surface >= 0)
    under = b.inside & np.isin(w.surface, (1, 3))
    (slopes, refl, alpha, shade), padded, cloth = al.flying(b, fl, dict(
        upper=UPPER, lower=LOWER, level=LEVEL, hinge=HINGE, ailerons=(AIL_L, AIL_R), specularity=SPECULARITY['wings'],
        plates=~cloth, tapes=0.3, under=under, rim=w.rim))
    save(directory, 'wings', slopes, refl, alpha)
    al.shaded(directory, stamp, 'wings', big(directory, 'wings', shade))


def tail(directory, fl, stamp):
    """The tail's sheet: printed cloth over steel tube, and the open hinges."""
    w = worn.wear(directory, FILES, ('tail', ), SIZE, tail_group, TAIL_SURFACES)
    x_of, z_of, y_of = (lambda P: P[..., 0]), (lambda P: np.abs(P[..., 2])), (lambda P: P[..., 1])
    report(w, TAIL_SURFACES, [z_of] * 4 + [x_of] * 2 + [y_of] * 2,
           [TAIL_RIBS] * 4 + [FIN_POSTS] * 2 + [RUDDER_RIBS] * 2)
    b = w.bake
    x, y, z = b.P[..., 0], b.P[..., 1], b.P[..., 2]
    zero = np.zeros(x.shape, np.float32)
    none = zero > 1
    of = lambda surfaces: b.inside & np.isin(w.surface, surfaces)
    plane, elevator, fin, rudder = of(PLANE), of(ELEVATORS), of(FIN), of(RUDDERS)
    cloth = plane | elevator | fin | rudder
    under = of((1, 3))
    h, tape, crest, hollow = zero.copy(), zero.copy(), zero.copy(), zero.copy()
    for mask, span, run, stations, deep in ((plane, np.abs(z), x, TAIL_RIBS, DEPTH),
                                            (elevator, np.abs(z), x, TAIL_RIBS, DEPTH),
                                            (fin, x, y, FIN_POSTS, FIN_DEPTH), (rudder, y, x, RUDDER_RIBS, FIN_DEPTH)):
        out = al.frame_cloth(b, span, run, stations, w.rim, deep)
        h, tape, crest, hollow = (np.where(mask, new, old) for new, old in zip(out, (h, tape, crest, hollow)))
    tape, crest = 0.3 * tape, 0.3 * crest                            # a printed pattern hides a tape, as on the wings
    gap = np.maximum(band(x - ELEVATOR_HINGE, 0.004, 0.004) * (plane | elevator),
                     band(x - RUDDER_HINGE, 0.004, 0.004) * (fin | rudder))
    h = h + al.open_hinge(gap)
    rest = b.inside & ~cloth                                         # horns and edges, painted smooth
    K = dict(ply=none, metal=none, plain=rest, fabric=cloth, under=under, upright=fin | rudder, joint=zero,
             pins=zero, studs=zero, edges=zero, tape=tape, hollow=hollow, crest=crest, gap=gap, handled=zero,
             grimy=zero, tone=zero)
    gloss, refl, shade = al.finish(b, fl, K, (1 + SPECULARITY['tail']) ** 4)
    slopes, refl, alpha, shade = al.maps(b, np.where(cloth, h, 0.0), gloss, refl, shade, SPECULARITY['tail'])
    save(directory, 'tail', slopes, refl, alpha)
    al.shaded(directory, stamp, 'tail', big(directory, 'tail', shade))


def along(b, mask, value, which, step=0.05):
    """A table of (x, value) along the fuselage: the `which` percentile of `value` on the texels `mask`, a step."""
    x, v = b.P[..., 0][mask], value[mask]
    rows = []
    for a in np.arange(x.min(), x.max(), step):
        m = (x >= a) & (x < a + step)
        if m.sum() >= 20:
            rows.append((a + step / 2, np.percentile(v[m], which)))
    t = np.array(rows)
    t[:, 1] = ndimage.uniform_filter1d(ndimage.median_filter(t[:, 1], 5, mode='nearest'), 3, mode='nearest')
    return t


def fuselage(directory, fl, stamp):
    """The fuselage's sheet: hard painted panels ahead of the laced seam, taut cloth over the frame behind it."""
    b = ab.bake(directory, FILES, ('fuselage', ), SIZE)
    x, y, z, n = b.P[..., 0], b.P[..., 1], b.P[..., 2], b.N
    zero = np.zeros(x.shape, np.float32)
    none = zero > 1
    shell = b.inside
    side = shell & (np.abs(n[..., 2]) >= np.abs(n[..., 1]))
    deck = shell & ~side & (n[..., 1] > 0)
    belly = shell & ~side & ~deck
    # how far a texel lies from the edge of its face of the box: a longeron
    top, bottom = al.interp(along(b, side, y, 99), x), al.interp(along(b, side, y, 1), x)
    wide = np.where(deck, al.interp(along(b, deck, np.abs(z), 99), x), al.interp(along(b, belly, np.abs(z), 99), x))
    edge = np.maximum(np.where(side, np.minimum(top - y, y - bottom), wide - np.abs(z)), 0.0)
    hard = shell & ((x > SEAM) | (x < REAR) | (deck & (x > DECK)))
    cloth = shell & ~hard
    olive = np.clip((x - (NOSE - NOSE_SLOPE * y)) / 0.06 + 0.5, 0.0, 1.0)      # as lozenge.py sprays its edge

    # --- the panels: a joint at each frame, right round; one along the upper longeron; the hatch; their fasteners
    girth = np.where(side, y, z)
    joint, pins = zero.copy(), zero.copy()
    for frame in FRAMES:
        if SEAM < frame or frame < REAR:
            joint = np.maximum(joint, band(x - frame, 0.0022, 0.004))
            pins = np.maximum(pins, al.dots(girth, np.abs(x - frame) - 0.013, PINS, 0.0062))
    ahead = side & (x > SEAM + 0.03)
    joint = np.maximum(joint, band(y - LONGERON, 0.0022, 0.004) * ahead)
    pins = np.maximum(pins, al.dots(x, np.abs(y - LONGERON) - 0.013, PINS, 0.0062, offset=0.04) * ahead)
    x0, x1, y0, y1 = HATCH
    box = np.maximum(np.maximum(x0 - x, x - x1), np.maximum(y0 - y, y - y1))   # under 0 inside the hatch
    joint = np.maximum(joint, band(box, 0.0022, 0.004) * side)
    joint, pins = joint * hard, pins * hard * ndimage.binary_erosion(shell, iterations=2)
    h = -0.0006 * joint - 0.0005 * pins

    # --- the cloth: taut from longeron to longeron, lying on each upright
    d, bay = al.nearest(x, BAYS)
    t = d / (bay / 2)
    t = np.sqrt(t * t + 0.18 ** 2) - 0.18                            # the cloth turns over an upright, not an edge
    hollow = (1 - (1 - np.clip(t, 0, 1)) ** 2) * smoothstep(0.0, 0.10, edge) * cloth
    h = h - TAUT_SAG * hollow
    # the laced seam: a doubled hem, two rows of eyelets and the cord that zigzags between them, where the paint has
    # them on both sides (EYELETS: measured on the skin, row by row)
    aft, fore, pitch, first = EYELETS
    lace = band(x - LACE, 0.04, 0.01) * side * smoothstep(0.0, 0.03, edge)     # on the cloth, within the longerons
    eyelets = np.maximum(al.dots(y, x - aft, pitch, 0.008, offset=first),
                         al.dots(y, x - fore, pitch, 0.008, offset=first + pitch / 2))
    turn = np.abs(((y - first) / pitch) % 1.0 * 2.0 - 1.0)          # 1 at an eyelet of the aft row, 0 at the fore row's
    line = fore + (aft - fore) * turn
    lean = 1.0 / np.hypot(1.0, (fore - aft) / (pitch / 2))           # the cord runs aslant: across it, not along x
    cord = band((x - line) * lean, 0.0025, 0.003) * (x > aft - 0.004) * (x < fore + 0.004)
    h = h + (0.0004 + 0.0012 * cord + 0.0006 * eyelets) * lace

    # --- the finish: olive paint on a hard panel is a satin coat, printed cloth is dope; the sprayed edge parts them
    grimy = np.where(belly, smoothstep(-2.6, 0.5, x), 0.0)
    K = dict(ply=none, metal=hard, plain=none, fabric=cloth, under=belly, upright=side, joint=joint, pins=pins,
             studs=zero, edges=zero, tape=zero, hollow=0.4 * hollow, crest=zero, gap=zero, handled=zero,
             grimy=grimy, tone=zero, joint_shade=0.12, pins_shade=0.15)
    limit = (1 + SPECULARITY['fuselage']) ** 4
    gloss, refl, shade = al.finish(b, fl, K, limit)
    doped = al.finish(b, fl, dict(K, metal=none, fabric=shell), limit)[0]
    painted = al.finish(b, fl, dict(K, metal=shell, fabric=none), limit)[0]
    gloss = doped ** (1 - olive) * painted ** olive
    sharp = hard & (olive > 0.5)
    (sx, sy), refl, alpha, shade = al.maps(b, h, gloss, refl, shade, SPECULARITY['fuselage'])
    slopes = [np.where(sharp, np.clip(a, -STEEP, STEEP), a) for a in (sx, sy)]
    save(directory, 'fuselage', slopes, refl, alpha, sharp=ab.pad(sharp, shell, reach=4) > 0.5)
    al.shaded(directory, stamp, 'fuselage', big(directory, 'fuselage', shade))
    print('fuselage: %d texels of hard panel, %d of them olive; %d of cloth' % (hard.sum(), sharp.sum(), cloth.sum()))


MAT = """{
	diffusemap aircraft/rumpler-c4/%s
	normalmap aircraft/rumpler-c4/%s_norm
	specularmap aircraft/rumpler-c4/%s_spec
	roughness 1
	specularity %g
}
"""


def smooth(directory):
    """The fuselage's vertex normals, smoothed; no corner moves. The source's skin is not quite fair, a degree or two
    from face to face, and where its cross was cut into the side each corner kept several normals: a sharp highlight
    showed the triangles. Every corner of a face of the fuselage's material takes the mean of the face normals about
    it (SMOOTH, by area and nearness), of those faces within CREASE of its own: a cockpit's rim stays an edge. The
    faces of every file are one pool, so the join with the tail's part is fair too. Run again it changes nothing."""
    models = []
    for name in FILES:
        path = os.path.join(directory, name)
        lines = open(path).read().split('\n')
        v = np.array([[float(a) for a in l.split()[1:4]] for l in lines if l.startswith('v ')])
        vn = np.array([[float(a) for a in l.split()[1:4]] for l in lines if l.startswith('vn ')])
        faces, material = [], None
        for i, l in enumerate(lines):
            if l.startswith('usemtl '):
                material = l.split()[1]
            elif l.startswith('f ') and material == 'aircraft/%s/fuselage' % AIRCRAFT:
                faces.append((i, [c.split('/') for c in l.split()[1:]]))
        models.append((path, lines, v, vn, faces))
    centre, normal = [], []
    for path, lines, v, vn, faces in models:
        for i, c in faces:
            q = v[[int(a[0]) - 1 for a in c]]
            n = np.cross(q[1] - q[0], q[2] - q[0])                  # twice the face's area long
            if n @ vn[int(c[0][2]) - 1] < 0:                        # the faces wind either way
                n = -n
            centre.append(q.mean(0))
            normal.append(n)
    centre, normal = np.array(centre), np.array(normal)
    unit = normal / np.maximum(np.linalg.norm(normal, axis=1, keepdims=True), 1e-12)
    tree = cKDTree(centre)
    k, total = 0, 0
    for path, lines, v, vn, faces in models:
        fresh, index = [], {}
        for i, c in faces:
            for a in c:
                at = v[int(a[0]) - 1]
                near = np.array(tree.query_ball_point(at, 2.5 * SMOOTH), int)
                near = near[unit[near] @ unit[k] > CREASE]
                if not len(near):                                   # a face without area keeps what it has
                    continue
                w = np.exp(-0.5 * (np.linalg.norm(centre[near] - at, axis=1) / SMOOTH) ** 2)
                n = (normal[near] * w[:, None]).sum(0)
                n = n / max(np.linalg.norm(n), 1e-12)
                if np.abs(vn[int(a[2]) - 1] - n).max() > 2e-4:
                    text = 'vn %.4f %.4f %.4f' % tuple(n)
                    if text not in index:
                        fresh.append(text)
                        index[text] = str(len(vn) + len(fresh))
                    a[2] = index[text]
            lines[i] = 'f ' + ' '.join('/'.join(a) for a in c)
            k += 1
        if fresh:
            last = max(i for i, l in enumerate(lines) if l.startswith('vn ')) + 1
            lines[last:last] = fresh
            open(path, 'w').write('\n'.join(lines))
        total += len(fresh)
    print('fuselage: %d faces, %d normals made fair' % (len(centre), total))


def main():
    directory = sys.argv[1] if len(sys.argv) > 1 else DIRECTORY
    smooth(directory)
    fl = al.fields()
    path = os.path.join(directory, 'relief.json')
    stamp = json.load(open(path)) if os.path.exists(path) else {}
    wings(directory, fl, stamp)
    tail(directory, fl, stamp)
    fuselage(directory, fl, stamp)
    with open(path, 'w') as f:
        json.dump(stamp, f, indent=1, sort_keys=True)
        f.write('\n')


if __name__ == '__main__':
    main()
