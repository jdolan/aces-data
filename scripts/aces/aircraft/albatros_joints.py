#!/usr/bin/env python3
"""Checks the joints of an Albatros's plywood shell, as its relief.py lays them out: that none ends in open ply, and
that each meets itself across the sheet's seams.

    python3 -I -B scripts/aces/aircraft/albatros_joints.py albatros-d3|albatros-d1|albatros-d5|albatros-c3 [picture.png]

It changes nothing. The aircraft's relief.py is run as far as its fuselage sheet, in memory, and the joints that it
laid are taken from it (its SEEN, or for the D.Va, whose script is left alone, what albatros.shell returned).

- Loose ends: the joints' lines are thinned to one texel, and each end of a line needs a reason: a fitting or an
  opening beside it (a texel of the hull that is not plywood), the other half of the same joint across a seam of the
  sheet, within 25 mm on the model (the thinned line stops a few texels short of each edge), a fitting across such a
  seam, the ply's own end, where the model has nothing beyond, or the edge of a fin or the tailplane, which are
  boards of their own. Any other is LOOSE.
- Seams: where a ring crosses from one chart to another, the two halves' places along the fuselage are compared,
  each the mean x of the joint's texels at the chart's edge: the gap in millimetres, above and below the middle.
  2 mm or less is met.

With a second argument the joints are drawn alone, white on black over the hull in grey, each loose end ringed red.
"""
import importlib.util, os, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
from scipy.spatial import cKDTree
from skimage.morphology import skeletonize

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, '..'), HERE]
import acskinbake as ab
import albatros as al

SHEET = {'albatros-d3': 'fuse', 'albatros-d1': 'albd2_f', 'albatros-d5': 'fuselage', 'albatros-c3': 'albatros_ciii_f'}
NEAR, MEET, BEYOND = 5, 0.025, 0.04     # texels to a fitting or an edge; metres to the other half, and to anything
APART = 40                              # texels between two places in the sheet that a seam parts


BOARDS = [None]                         # the fins and the tailplane, flat boards that stand against the hull


def laid_out(aircraft):
    """The bake of the fuselage's sheet, and what the aircraft's relief.py laid on it: joints, hull and shell."""
    spec = importlib.util.spec_from_file_location('relief', os.path.join(HERE, aircraft, 'relief.py'))
    relief = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(relief)
    b = ab.bake(relief.DIRECTORY, relief.FILES, (SHEET[aircraft], ), relief.SIZE)
    fl = al.fields()
    if aircraft == 'albatros-d5':
        seen = {}
        girth, shell = al.girth, al.shell

        def girth_seen(b, mask, *a, **k):
            seen['hull'] = mask
            return girth(b, mask, *a, **k)

        def shell_seen(*a, **k):
            h, F = shell(*a, **k)
            seen['joint'] = F['joint']
            return h, F
        al.girth, al.shell = girth_seen, shell_seen
        relief.body(b, fl, relief.DIRECTORY)
        metal = np.asarray(Image.open(relief.METAL).convert('L')) > 127
        return b, seen['joint'] * seen['hull'] * ~metal, seen['hull'], seen['hull'] & ~metal
    relief.body(b, fl)
    BOARDS[0] = relief.SEEN.get('boards')
    return b, relief.SEEN['joint'], relief.SEEN['hull'], relief.SEEN['shell']


def main():
    aircraft = sys.argv[1]
    b, joint, hull, shell = laid_out(aircraft)
    x, y = b.P[..., 0], b.P[..., 1]
    lines = joint > 0.5
    thin = skeletonize(lines)
    neighbours = ndimage.convolve(thin.astype(np.uint8), np.ones((3, 3), np.uint8), mode='constant') - 1
    ends = np.argwhere(thin & (neighbours <= 1))
    to_fitting = ndimage.distance_transform_edt(~(hull & ~shell))
    to_edge = ndimage.distance_transform_edt(hull)
    rows, cols = np.nonzero(thin)
    tree = cKDTree(b.P[rows, cols])
    hr, hc = np.nonzero(hull)
    hr, hc = hr[::4], hc[::4]
    every = cKDTree(b.P[hr, hc])
    every_ply = shell[hr, hc]

    def across(r, c, rr, cc):
        """Whether two texels that are near each other on the model are apart in the sheet: across a seam."""
        return max(abs(int(rr) - int(r)), abs(int(cc) - int(c))) > APART
    loose, reasons = [], {}
    for r, c in ends:
        if to_fitting[r, c] <= NEAR:
            why = 'a fitting or an opening'
        elif to_edge[r, c] <= 2 * NEAR and BOARDS[0] is not None and BOARDS[0][r, c]:     # an edge met aslant
            why = "a board's own edge"
        elif to_edge[r, c] <= NEAR:
            beyond = [i for i in every.query_ball_point(b.P[r, c], BEYOND) if across(r, c, hr[i], hc[i])]
            if any(across(r, c, rows[i], cols[i]) for i in tree.query_ball_point(b.P[r, c], MEET)):
                why = 'its other half, across a seam'
            elif not beyond:
                why = "the ply's end"
            elif any(not every_ply[i] for i in beyond):
                why = 'a fitting or an opening, across a seam'
            else:
                why = None
        else:
            why = None
        if why is None:
            loose.append((r, c))
        else:
            reasons[why] = reasons.get(why, 0) + 1
    print('%s: %d lines\' ends' % (aircraft, len(ends)))
    for why, n in sorted(reasons.items()):
        print('  %4d end at %s' % (n, why))
    print('  %4d LOOSE' % len(loose))
    for r, c in loose:
        print('       column %d row %d: x %.3f y %.3f z %.3f' % (c, r, *b.P[r, c]))

    # the seams: each ring's two halves, where it leaves one chart and enters the next
    middle = (y[hull].max() + y[hull].min()) / 2
    rim = hull & (to_edge <= NEAR) & (to_fitting > NEAR)
    rings = lines & ndimage.binary_opening(lines, structure=np.ones((5, 1), bool)) | \
        lines & ndimage.binary_opening(lines, structure=np.ones((1, 5), bool))
    rr, rc = np.nonzero(rim & rings)
    worst = {}
    if len(rr):
        P = b.P[rr, rc]
        w = joint[rr, rc]
        near = cKDTree(P)
        done = set()
        for i in range(len(rr)):
            if i in done:
                continue
            group = near.query_ball_point(P[i], 0.03)
            group = [k for k in group if abs(P[k, 0] - P[i, 0]) < 0.012]    # a ring: one station
            done.update(group)
            # the ring's two halves: the texels on this side of the seam, and those apart from them in the sheet
            sides = {}
            for k in group:
                sides.setdefault(across(rr[i], rc[i], rr[k], rc[k]), []).append(k)
            if len(sides) < 2:
                continue
            place = [np.average(P[s, 0], weights=w[s]) for s in sides.values() if len(s) >= 3]
            # a ring's halves only: each side's texels must lie along a line across the fuselage, not along it
            spread = [np.ptp(P[s, 0]) for s in sides.values() if len(s) >= 3]
            if len(place) < 2 or max(spread) > 0.012:
                continue
            key = (round(float(np.mean(place)), 2), 'above' if P[i, 1] > middle else 'below')
            worst[key] = max(worst.get(key, 0.0), (max(place) - min(place)) * 1000)
    print('rings across the seams, the gap between the halves in mm:')
    stations = sorted({k[0] for k in worst}, reverse=True)
    for s in stations:
        print('  x %+.2f: ' % s + ', '.join('%s %.1f' % (where, worst[(s, where)]) for where in ('above', 'below')
                                           if (s, where) in worst))
    if worst:
        print('  the widest: %.1f mm' % max(worst.values()))
    else:
        print('  no ring crosses a seam')

    if len(sys.argv) > 2:
        img = np.zeros(hull.shape + (3, ), np.uint8)
        img[hull] = 60
        img[hull & ~shell] = (40, 70, 60)
        img[lines] = 255
        picture = Image.fromarray(img)
        draw = ImageDraw.Draw(picture)
        for r, c in loose:
            draw.ellipse((c - 9, r - 9, c + 9, r + 9), outline=(255, 0, 0), width=2)
        picture.save(sys.argv[2])


if __name__ == '__main__':
    main()
