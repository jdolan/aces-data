"""
Works out each flexible-gun mount's arcs from its aircraft's own model, and writes them to aircraft.json.

A mount's arcs are what its gun can fire at clear of its own aircraft. The script casts rays from the muzzle
against the model: the fuselage and every part that aircraft.json lists (the wings and their struts, the
tail, fins, rudders, elevators, wheels), and each propeller's disc as a solid, turning or not; and not the
guns, their posts, or the gunner's own seat and coaming (a hit within COAMING metres of the muzzle is no
wall). A way is hidden if its ray strikes the model within REACH metres, on either side of the aircraft,
as bearing is counted alike on both; and every hidden way hides its neighbour a cell round it, which
rounds the arcs outward, so that a gunner is not seen firing through his own tail.

What is left is a map of the sky about the nose, bearing 0 to 180 and elevation -90 to 90. aircraft.json
holds it as a rectangle of bearing and of elevation, "bearing" and "elevation", the extent of the clear sky
joined to where the gun naturally points, less up to four rectangles, "masks", for what the aircraft hides
within it: a nacelle, a wing, the tail. A hidden way that no mask is left for is given to the nearest
mask, which grows to hold it. What a mounting can swing to is not in the model: SWING, below, gives
where a source says that a position could not fire, and the arcs are inside it.

Usage: python3 tools/aircraftfu/convert/acarcs.py [--write | --check] aircraft [aircraft ...]
  With neither option, prints each mount's map ('.' clear, '#' hidden) and the arcs that it finds.
  --write  sets each mount's "bearing", "elevation" and "masks" in the aircraft's aircraft.json, and says
           in a comment above "mounts" that the script did.
  --check  fails if any aircraft's file holds other arcs than it finds, as a reconversion that moved a tail
           would leave it. With no aircraft, every one that has mounts.
"""
import argparse, math, os, re, sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import acjson

# How far a ray looks for the aircraft's own structure, in metres.
REACH = 80.0

# A hit nearer the muzzle than this is the gunner's own seat and coaming, and no wall.
COAMING = 0.6

# A cell of the map, in degrees. The arcs are rounded outward by one.
CELL = 2.5

# The most masks a mount holds.
MASKS = 4

# What a mounting could swing to where a source says that it could not reach all that the model leaves
# clear: (aircraft, mount) -> (least bearing, greatest bearing, lowest elevation, highest elevation), and why.
SWING = {
    # The Handley Page O/400's ventral gunner lies facing aft over a trapdoor 0.48 m long and 0.6 m wide: the muzzle
    # is in it, so the rays clear the cabin's walls as his own coaming, and find the whole sky below. An estimate: he
    # could lay the gun within 45 degrees of dead astern, and no nearer level than 10 degrees below it.
    ('handley-page-o400', 2): (135.0, 180.0, -85.0, -10.0),
    # The Gotha G.V's belly gun fires down and aft through the tunnel in the floor (the Gotha-Tunnel, which let the
    # gunner cover the blind spot beneath the tail). An estimate: within 70 degrees of dead astern, and below the
    # level by at least 15 degrees, where the tunnel's roof stopped it.
    ('gotha-g5', 2): (110.0, 180.0, -85.0, -15.0),
}

MARKER = '// Each mount\'s "bearing", "elevation" and "masks" are written by tools/aircraftfu/convert/acarcs.py from the model; rerun it after a conversion.'


def read_obj(path):
    """The triangles of the OBJ in aircraft space: the OBJ's x forward, its z the aircraft's y, its y up."""
    verts, tris = [], []
    for line in open(path):
        if line.startswith('v '):
            x, y, z = map(float, line.split()[1:4])
            verts.append((x, z, y))
        elif line.startswith('f '):
            idx = [int(w.split('/')[0]) for w in line.split()[1:]]
            idx = [i - 1 if i > 0 else len(verts) + i for i in idx]
            for k in range(1, len(idx) - 1):
                tris.append((idx[0], idx[k], idx[k + 1]))
    v = np.array(verts, dtype=np.float64)
    t = np.array(tris, dtype=np.int64)
    return v[t] if len(t) else np.zeros((0, 3, 3))


def disc(hub, radius, n=24):
    """A propeller's disc, in the plane across the aircraft's nose, as triangles."""
    h = np.array(hub, dtype=np.float64)
    out = []
    for k in range(n):
        a0, a1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
        out.append([h, h + radius * np.array([0, math.cos(a0), math.sin(a0)]), h + radius * np.array([0, math.cos(a1), math.sin(a1)])])
    return np.array(out)


def own_triangles(directory, data):
    """The triangles of the airframe: the fuselage and every part's model, and the propellers' discs."""
    name = os.path.basename(directory)
    models = set(acjson.models(acjson.flatten(data.get('parts') or [])))
    models.add(name + '.obj')
    tris = []
    for m in sorted(models):
        path = os.path.join(directory, m)
        if os.path.exists(path):
            tris.append(read_obj(path))
    return np.concatenate(tris) if tris else np.zeros((0, 3, 3))


def propeller_discs(data):
    """The propellers' discs, which are walls whatever the gunner's seat is near."""
    discs = [disc([float(x) for x in p['hub']], float(p['radius']) + 0.1) for p in data.get('propellers') or []]
    return np.concatenate(discs) if discs else np.zeros((0, 3, 3))


def directions(bearings, elevations):
    """A unit vector for each (bearing, elevation) to the left: x forward, y left, z up."""
    b = np.radians(bearings)[:, None]
    e = np.radians(elevations)[None, :]
    return np.stack([np.cos(e) * np.cos(b), np.cos(e) * np.sin(b), np.sin(e) * np.ones_like(b)], axis=-1)


def hidden(origin, dirs, tris, near=COAMING):
    """Which of the rays from the origin strike a triangle between `near` and REACH metres away."""
    d = dirs.reshape(-1, 3)
    o = np.asarray(origin)
    v0, v1, v2 = tris[:, 0] - o, tris[:, 1] - o, tris[:, 2] - o
    e1, e2 = v1 - v0, v2 - v0
    cen = (v0 + v1 + v2) / 3.0
    rad = np.maximum.reduce([np.linalg.norm(v - cen, axis=1) for v in (v0, v1, v2)])
    dist = np.linalg.norm(cen, axis=1)
    keep = (dist - rad < REACH) & (dist + rad > near)
    v0, e1, e2, cen, rad, dist = v0[keep], e1[keep], e2[keep], cen[keep], rad[keep], dist[keep]
    cosr = np.cos(np.minimum(np.arcsin(np.clip(rad / np.maximum(dist, 1e-9), 0, 1)) + 1e-3, math.pi / 2))
    cdir = cen / np.maximum(dist, 1e-9)[:, None]
    hit = np.zeros(len(d), dtype=bool)
    for start in range(0, len(d), 400):
        chunk = d[start:start + 400]
        close = chunk @ cdir.T >= cosr[None, :]
        for k in range(len(chunk)):
            idx = np.nonzero(close[k])[0]
            if not len(idx):
                continue
            q = np.cross(chunk[k], e2[idx])
            det = np.einsum('ij,ij->i', e1[idx], q)
            ok = np.abs(det) > 1e-12
            inv = np.where(ok, 1.0 / np.where(ok, det, 1.0), 0.0)
            u = np.einsum('ij,ij->i', v0[idx], q) * -inv
            w = np.cross(-v0[idx], e1[idx])
            vv = (w @ chunk[k]) * inv
            t = np.einsum('ij,ij->i', e2[idx], w) * inv
            hit[start + k] = bool(np.any(ok & (u >= 0) & (vv >= 0) & (u + vv <= 1) & (t > near) & (t < REACH)))
    return hit.reshape(dirs.shape[:2])


def boxes_hidden(origin, dirs, boxes):
    """Which of the rays strike one of the aircraft's hit boxes, which are hit by the game as well as the model is: one that
    the ray does not start in and meets within REACH metres, or that it starts in and does not leave within 3."""
    d = dirs.reshape(-1, 3)
    o = np.asarray(origin)
    hit = np.zeros(len(d), dtype=bool)
    with np.errstate(divide='ignore', invalid='ignore'):
        for lo, hi in boxes:
            t1 = (np.asarray(lo) - o) / d
            t2 = (np.asarray(hi) - o) / d
            inside = (np.abs(d) < 1e-9) & ((o < np.asarray(lo)) | (o > np.asarray(hi)))
            enter = np.where(np.abs(d) < 1e-9, -np.inf, np.minimum(t1, t2)).max(axis=1)
            leave = np.where(np.abs(d) < 1e-9, np.inf, np.maximum(t1, t2)).min(axis=1)
            ok = (enter <= leave) & (leave >= 0) & ~inside.any(axis=1)
            hit |= ok & np.where(enter > 0, enter < REACH, leave > 3.0)
    return hit.reshape(dirs.shape[:2])


def grow(blocked):
    """The blocked cells, and each of their neighbours: the arcs rounded outward by a cell."""
    out = blocked.copy()
    out[1:, :] |= blocked[:-1, :]
    out[:-1, :] |= blocked[1:, :]
    out[:, 1:] |= blocked[:, :-1]
    out[:, :-1] |= blocked[:, 1:]
    return out


def biggest(mask):
    """The largest rectangle of True cells of the grid, as (r0, r1, c0, c1), or None."""
    rows, cols = mask.shape
    heights = np.zeros(cols, dtype=int)
    best, found = 0, None
    for r in range(rows):
        heights = np.where(mask[r], heights + 1, 0)
        for c0 in range(cols):
            h = heights[c0]
            for c1 in range(c0, cols):
                h = min(h, heights[c1])
                if h == 0:
                    break
                if h * (c1 - c0 + 1) > best:
                    best, found = h * (c1 - c0 + 1), (r - h + 1, r, c0, c1)
    return found


def component(clear, seed):
    """The cells joined to the seed through clear cells, by their edges."""
    seen = np.zeros_like(clear)
    todo = [seed]
    while todo:
        b, e = todo.pop()
        if b < 0 or e < 0 or b >= clear.shape[0] or e >= clear.shape[1] or seen[b, e] or not clear[b, e]:
            continue
        seen[b, e] = True
        todo += [(b + 1, e), (b - 1, e), (b, e + 1), (b, e - 1)]
    return seen


def arcs(directory, data, index, tris, discs, verbose=False):
    """A mount's arcs from the model: ((bearing min, max), (elevation min, max), [masks]) and its map."""
    mount = data['mounts'][index]
    gun = [float(x) for x in mount['muzzle']]
    bearings = np.arange(0.0, 180.0 + 1e-6, CELL)
    elevations = np.arange(-90.0, 90.0 + 1e-6, CELL)
    dirs = directions(bearings, elevations)

    # the worse of the left and the right, as bearing is counted alike on both
    wall = hidden(gun, dirs, tris) | hidden(gun, dirs * np.array([1.0, -1.0, 1.0]), tris)
    if len(discs):
        wall |= hidden(gun, dirs, discs, 0.05) | hidden(gun, dirs * np.array([1.0, -1.0, 1.0]), discs, 0.05)
    boxes = [([float(x) for x in b['mins']], [float(x) for x in b['maxs']]) for b in data.get('hitBoxes') or [] if b.get('zone') != 'pilot']
    wall |= boxes_hidden(gun, dirs, boxes) | boxes_hidden(gun, dirs * np.array([1.0, -1.0, 1.0]), boxes)
    wall = grow(wall)

    name = os.path.basename(directory)
    # a forward gun, by where it points now, swings over the forward half of the sky and a rear gun over the rear
    # half, a little past the beam: what the guns' places in the aircraft allow, whatever its model leaves clear
    forward = .5 * (mount['bearing'][0] + mount['bearing'][1]) < 90
    swing = SWING.get((name, index)) or ((0.0, 110.0, -85.0, 85.0) if forward else (70.0, 180.0, -85.0, 85.0))
    if swing:
        for i, b in enumerate(bearings):
            for j, e in enumerate(elevations):
                if b < swing[0] or b > swing[1] or e < swing[2] or e > swing[3]:
                    wall[i, j] = True

    # joined to where it points now: the middle of its present arcs, or the nearest clear cell to it
    mid_b = .5 * (mount['bearing'][0] + mount['bearing'][1])
    mid_e = .5 * (mount['elevation'][0] + mount['elevation'][1])
    clearcells = np.argwhere(~wall)
    swung = np.ones_like(wall)
    for i, b in enumerate(bearings):
        for j, e in enumerate(elevations):
            if swing and (b < swing[0] or b > swing[1] or e < swing[2] or e > swing[3]):
                swung[i, j] = False
    # a muzzle that sits inside the hull sees a little of the sky through a hatch, or none: the model is not to be believed
    if len(clearcells) < .25 * swung.sum():
        return None, wall, bearings, elevations
    nearest = clearcells[np.argmin([(bearings[b] - mid_b) ** 2 + (elevations[e] - mid_e) ** 2 for b, e in clearcells])]
    joined = component(~wall, (int(nearest[0]), int(nearest[1])))

    cells = np.argwhere(joined)
    b0, b1 = cells[:, 0].min(), cells[:, 0].max()
    e0, e1 = cells[:, 1].min(), cells[:, 1].max()

    # the rest of the rectangle is hidden, or clear but cut off: masks for it, the largest first
    rest = ~joined[b0:b1 + 1, e0:e1 + 1]
    masks = []
    left = rest.copy()
    while left.any():
        if len(masks) < MASKS:
            r0, r1, c0, c1 = biggest(left)
            masks.append([r0, r1, c0, c1])
            left[r0:r1 + 1, c0:c1 + 1] = False
        else:
            # what no mask is left for goes to the nearest one, which grows to hold it
            for b, e in np.argwhere(left):
                m = min(masks, key=lambda m: max(m[0] - b, 0, b - m[1]) ** 2 + max(m[2] - e, 0, e - m[3]) ** 2)
                m[0], m[1], m[2], m[3] = min(m[0], b), max(m[1], b), min(m[2], e), max(m[3], e)
            for m in masks:
                left[m[0]:m[1] + 1, m[2]:m[3] + 1] = False
    out = [[float(bearings[b0 + m[0]]), float(bearings[b0 + m[1]]), float(elevations[e0 + m[2]]), float(elevations[e0 + m[3]])] for m in masks]
    out.sort()
    return ((float(bearings[b0]), float(bearings[b1])), (float(elevations[e0]), float(elevations[e1])), out), wall, bearings, elevations


MOUNT_ARCS = re.compile(r'"bearing":\s*\[[^\]]*\],\s*"elevation":\s*\[[^\]]*\](?:,\s*"masks":\s*\[(?:\s*\[[^\]]*\],?)*\s*\])?')


def number(x):
    return ('%g' % x)


def text_of(found):
    (b, e, masks) = found
    out = '"bearing": [%s, %s], "elevation": [%s, %s]' % (number(b[0]), number(b[1]), number(e[0]), number(e[1]))
    if masks:
        out += ', "masks": [' + ', '.join('[' + ', '.join(number(x) for x in m) + ']' for m in masks) + ']'
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('aircraft', nargs='*')
    ap.add_argument('--write', action='store_true')
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--quiet', action='store_true')
    args = ap.parse_args()

    names = args.aircraft or sorted(n for n in os.listdir(acjson.AIRCRAFT)
                                    if os.path.exists(os.path.join(acjson.AIRCRAFT, n, 'aircraft.json'))
                                    and '"mounts"' in open(os.path.join(acjson.AIRCRAFT, n, 'aircraft.json')).read())
    bad = 0
    for name in names:
        directory = os.path.join(acjson.AIRCRAFT, name)
        path = os.path.join(directory, 'aircraft.json')
        data, text = acjson.load(path)
        # an airship's gunners are in its cars, a hundred metres from its hull, and its hull is not a wall to them
        if not data.get('mounts') or 'gasVolume' in data:
            continue
        tris = own_triangles(directory, data)
        discs = propeller_discs(data)
        found = []
        for i, m in enumerate(data['mounts']):
            f, wall, bearings, elevations = arcs(directory, data, i, tris, discs)
            found.append(f)
            if not args.quiet and not args.check:
                print('== %s mount %d, muzzle %s, now bearing %s elevation %s' % (name, i, m['muzzle'], m['bearing'], m['elevation']))
                for j in range(len(elevations) - 1, -1, -2):
                    print('  %5.1f ' % elevations[j] + ''.join('#' if wall[k, j] else '.' for k in range(len(bearings))))
                print('  arcs: %s' % (text_of(f) if f else 'none: the gun is walled in all about'))
        for i, f in enumerate(found):
            if f is None:
                m = data['mounts'][i]
                print('%s mount %d: walled in by its own model about the muzzle; it keeps the arcs that it has' % (name, i))
                found[i] = ((float(m['bearing'][0]), float(m['bearing'][1])), (float(m['elevation'][0]), float(m['elevation'][1])),
                            [[float(x) for x in k] for k in m.get('masks') or []])
        matches = list(MOUNT_ARCS.finditer(text))
        if len(matches) != len(found):
            print('%s: %d mounts, %d arcs in the file' % (name, len(found), len(matches)))
            bad += 1
            continue
        new = text
        for match, f in reversed(list(zip(matches, found))):
            new = new[:match.start()] + text_of(f) + new[match.end():]
        if MARKER not in new:
            new = re.sub(r'^(\s*)"mounts":', lambda mm: '%s%s\n%s"mounts":' % (mm.group(1), MARKER, mm.group(1)), new, count=1, flags=re.M)
        if args.check:
            if new != text:
                print('%s: its mounts\' arcs are not what acarcs.py finds for its model' % name)
                bad += 1
        elif args.write and new != text:
            open(path, 'w').write(new)
            print('wrote %s' % name)
    if args.check:
        sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
