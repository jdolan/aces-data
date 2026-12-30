"""Draws an aircraft as it was and as it is now from many places, and counts the pixels that differ.

    check.py AIRCRAFT BEFORE_MODELS AFTER_MODELS [OUT_DIR]

BEFORE_MODELS and AFTER_MODELS are `.../target/aces/models` of two trees. The aircraft is drawn as the game culls it:
back faces gone, an `alpha_test` material from both sides, a `blend_` one (glass) left out. Each corner is lit by its
own normal and its baked grey, so a surface that is drawn from fewer corners reads the same if its shading does. A
pixel differs if its colour does by more than 12 of 255, or if what it shows lies nearer or farther by more than
4 mm and a hundredth of its distance: another surface showing through, or the sky.

The places:
  whole     14 ways round the whole aircraft
  close     from 1.6 m, six ways, at steps of 1.5 m along every part, standing 0.25 m clear of every skin
  beside    from the open places 0.5 to 4 m round each half metre that lost triangles, at the nearest of those
  pilot     from the pilot's eye, seven ways, and from 0.15 m to each side of it, through the game's lens: nothing
            within 5 cm of the eye is drawn (CG_COCKPIT_NEAR), and what lies behind it shows
  stations  down into each seat from above and behind, above and ahead, and each side; and up from below it
each with the control surfaces at rest, and all of them at one end of their travel, and at the other.

Prints the counts, and one row for the batch's table; writes OUT_DIR/AIRCRAFT.json and, where anything differs,
OUT_DIR/AIRCRAFT.jpg: the worst places, before, after, and the difference marked in red. A hidden window; reads only.

A gunner's weapon and post are models in his own axes, 64 to the metre, and are left out: drawn as the airframe's
they are a pillar thirty metres long. A propeller and its hub are models about their own hub, and are drawn there.
KINDS=pilot,stations in the environment looks from those kinds of place alone."""
import glob, json, math, os, re, sys
import numpy as np
from scipy.ndimage import binary_dilation
from scipy.spatial import cKDTree
from PIL import Image

SCRIPTS = os.environ.get('ACES_SCRIPTS', os.path.join(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'), 'tools', 'aircraftfu', 'convert'))
sys.path.insert(0, SCRIPTS)
import acthin, acjson

name, before, after = sys.argv[1:4]
out = sys.argv[4] if len(sys.argv) > 4 else os.path.join(os.environ.get('ACES_SCRATCH', '/tmp/aircraftfu'), 'batch1', 'check')
os.makedirs(out, exist_ok=True)
WIDE, HIGH = 960, 720
SKY = (1.0, 0.95, 0.3)
LIGHT = np.array((0.5, 0.7, 0.5)) / np.linalg.norm((0.5, 0.7, 0.5))

os.environ.setdefault('SDL_MAC_BACKGROUND_APP', '1')
import pygame
from OpenGL import GL
pygame.init()
pygame.display.set_mode((64, 64), pygame.OPENGL | pygame.HIDDEN)
buffer = GL.glGenFramebuffers(1)
GL.glBindFramebuffer(GL.GL_FRAMEBUFFER, buffer)
colour, depth = GL.glGenTextures(1), GL.glGenTextures(1)
GL.glBindTexture(GL.GL_TEXTURE_2D, colour)
GL.glTexImage2D(GL.GL_TEXTURE_2D, 0, GL.GL_RGBA8, WIDE, HIGH, 0, GL.GL_RGBA, GL.GL_UNSIGNED_BYTE, None)
GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_MIN_FILTER, GL.GL_NEAREST)
GL.glFramebufferTexture2D(GL.GL_FRAMEBUFFER, GL.GL_COLOR_ATTACHMENT0, GL.GL_TEXTURE_2D, colour, 0)
GL.glBindTexture(GL.GL_TEXTURE_2D, depth)
GL.glTexImage2D(GL.GL_TEXTURE_2D, 0, GL.GL_DEPTH_COMPONENT32F, WIDE, HIGH, 0, GL.GL_DEPTH_COMPONENT, GL.GL_FLOAT, None)
GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_MIN_FILTER, GL.GL_NEAREST)
GL.glFramebufferTexture2D(GL.GL_FRAMEBUFFER, GL.GL_DEPTH_ATTACHMENT, GL.GL_TEXTURE_2D, depth, 0)
assert GL.glCheckFramebufferStatus(GL.GL_FRAMEBUFFER) == GL.GL_FRAMEBUFFER_COMPLETE
GL.glViewport(0, 0, WIDE, HIGH)
GL.glEnable(GL.GL_DEPTH_TEST); GL.glDepthFunc(GL.GL_LESS)
GL.glFrontFace(GL.GL_CCW); GL.glCullFace(GL.GL_BACK); GL.glEnable(GL.GL_CULL_FACE)
GL.glClearColor(*SKY, 1)
GL.glPixelStorei(GL.GL_PACK_ALIGNMENT, 1)
GL.glEnableClientState(GL.GL_VERTEX_ARRAY); GL.glEnableClientState(GL.GL_COLOR_ARRAY)


def parts(models):
    """Each OBJ of the aircraft in a tree: its corners' places and colours, as drawn."""
    acthin.MODELS = models
    found = {}
    described = acjson.aircraft_json(os.path.join(models, 'aircraft', name))
    data = acjson.load(described)[0] if os.path.exists(described) else {}
    gunners = {s.get(k) for group in ('mounts', 'seats') for s in data.get(group) or [] for k in ('weapon', 'post')}
    hubs = {}
    for propeller in data.get('propellers') or []:
        x, y, z = propeller['hub']                    # ahead, left, up: an OBJ's are ahead, up, left
        for base in (propeller['model'] + '.obj', propeller['model'] + '-hub.obj'):
            hubs.setdefault(base, np.array((x, z, y), float))
    for path in sorted(glob.glob(os.path.join(models, 'aircraft', name, '*.obj'))):
        base = os.path.basename(path)
        if base.endswith('-gun.obj') or base in gunners:      # a gunner's, in his axes and at their scale
            continue
        mesh = acthin.Mesh(path)
        if base in hubs:
            mesh.v = mesh.v + hubs[base]
        casts, both = acthin.materials(mesh)
        f = np.concatenate([mesh.f[casts], mesh.f[casts & both][:, ::-1]])
        back = np.concatenate([np.zeros(int(casts.sum()), bool), np.ones(int((casts & both).sum()), bool)])
        p = mesh.v[f[:, :, 0]]
        n = mesh.vn[f[:, :, 2]] if len(mesh.vn) else np.zeros_like(p)
        n = np.where(back[:, None, None], -n, n)
        shade = (0.2 + 0.5 * np.abs(n @ LIGHT) + 0.25 * np.abs(n[:, :, 0])) * (0.35 + 0.65 * mesh.grey[f[:, :, 3]])
        found[base] = (p.reshape(-1, 3), np.repeat(shade.reshape(-1, 1), 3, axis=1), len(mesh.f))
    return found


def posed(found, hang, end):
    """The parts as one buffer, the control surfaces at rest (end None) or at an end of their travel (0 or -1)."""
    places = []
    for base, (p, _, _) in found.items():
        mine = next(((pivot, axis, travel) for surfaces in hang.values() for m, pivot, axis, _, travel in surfaces
                     if m == base), None)
        if mine and end is not None and mine[2] and mine[2][end][1]:
            p = acthin.turned_about(p, np.array(mine[0]), mine[1], mine[2][end][1])
        places.append(p)
    places = np.concatenate(places).astype(np.float32)
    colours = np.concatenate([c for _, c, _ in found.values()]).astype(np.float32)
    ids = GL.glGenBuffers(2)
    for i, data in zip(ids, (places, colours)):
        GL.glBindBuffer(GL.GL_ARRAY_BUFFER, i)
        GL.glBufferData(GL.GL_ARRAY_BUFFER, data.nbytes, data, GL.GL_STATIC_DRAW)
    return ids, len(places)


def draw(model, eye, to, fov, near):
    """The picture and each pixel's distance from the eye's plane, infinite where it shows the sky."""
    (places, colours), count = model
    d = np.array(to, float) - np.array(eye, float)
    d = d / np.linalg.norm(d)
    side = np.cross(d, (0, 1, 0) if abs(d[1]) < 0.99 else (1, 0, 0))
    side /= np.linalg.norm(side)
    up = np.cross(side, d)
    far = 300.0
    tx = math.tan(math.radians(fov / 2))
    ty = tx * HIGH / WIDE
    view = np.eye(4)
    view[0, :3], view[1, :3], view[2, :3] = side, up, d
    view[:3, 3] = -view[:3, :3] @ np.array(eye, float)
    lens = np.zeros((4, 4))
    lens[0, 0], lens[1, 1] = 1 / tx, 1 / ty
    a, b = (far + near) / (far - near), 2 * far * near / (far - near)
    lens[2, 2], lens[2, 3] = a, -b
    lens[3, 2] = 1
    GL.glMatrixMode(GL.GL_MODELVIEW); GL.glLoadIdentity()
    GL.glMatrixMode(GL.GL_PROJECTION); GL.glLoadMatrixf(np.ascontiguousarray((lens @ view).T, np.float32))
    GL.glClear(GL.GL_COLOR_BUFFER_BIT | GL.GL_DEPTH_BUFFER_BIT)
    GL.glBindBuffer(GL.GL_ARRAY_BUFFER, places); GL.glVertexPointer(3, GL.GL_FLOAT, 0, None)
    GL.glBindBuffer(GL.GL_ARRAY_BUFFER, colours); GL.glColorPointer(3, GL.GL_FLOAT, 0, None)
    GL.glDrawArrays(GL.GL_TRIANGLES, 0, count)
    rgb = np.frombuffer(GL.glReadPixels(0, 0, WIDE, HIGH, GL.GL_RGB, GL.GL_UNSIGNED_BYTE), np.uint8).reshape(HIGH, WIDE, 3)
    z = np.frombuffer(GL.glReadPixels(0, 0, WIDE, HIGH, GL.GL_DEPTH_COMPONENT, GL.GL_FLOAT), np.float32).reshape(HIGH, WIDE)
    z = z.astype(np.float64)
    with np.errstate(divide='ignore'):
        deep = np.where(z >= 1.0, np.inf, b / (a - (2 * z - 1)))
    return rgb[::-1].copy(), deep[::-1].copy()


def unit(v):
    v = np.array(v, float)
    return v / np.linalg.norm(v)


old, new = parts(before), parts(after)
directory = os.path.join(after, 'aircraft', name)
acthin.MODELS = before
hung = acthin.hinges(os.path.join(before, 'aircraft', name))       # each tree turns its own parts: one may have dropped a part
acthin.MODELS = after
hang = acthin.hinges(directory)
_, eye = acthin.config(directory)
data = acjson.load(acjson.aircraft_json(directory))[0] if os.path.exists(acjson.aircraft_json(directory)) else {}
seats = [np.array((s['origin'][0], s['origin'][2], s['origin'][1]), float) for s in data.get('seats') or []]

every = np.concatenate([p for p, _, _ in old.values()])
low, high = every.min(0), every.max(0)

# An eye stands clear of the aircraft: one that a skin passes within CLEAR of looks through that skin, as its lens
# cuts it, and shows the inside of a wing that nobody sees. Such an eye steps back along its line until it is clear.
CLEAR = 0.25
cloud = cKDTree(np.concatenate([acthin.sampled(every.reshape(-1, 3, 3), 0.03, 64)[0], every]))
moved_back = [0, 0]

# And outside it. A hull that a crew stands in is wider than a close eye stands off, and an eye within it, clear of
# every skin, sees what nobody does: the Staaken's is 1.9 m deep, and three eyes under its decking made 49,000 of
# the 58,000 pixels that differed, by the undersides of fittings that had gone as unseen, and were.
WAYS = acthin.directions(64)
AXES = np.array([(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)], float)
hull = every.reshape(-1, 3, 3)
hull = (hull[:, 0], hull[:, 1] - hull[:, 0], hull[:, 2] - hull[:, 0], hull.reshape(-1, 3).min(0), hull.reshape(-1, 3).max(0))


def blocked(at, ways):
    """Which of the ways from a place meet a triangle of the aircraft, whichever way it faces."""
    a, e1, e2 = hull[:3]
    s = at - a
    q = np.cross(s, e1)
    along = (e2 * q).sum(axis=1)
    out = np.zeros(len(ways), bool)
    for i, d in enumerate(ways):
        h = np.cross(d, e2)
        det = (h * e1).sum(axis=1)
        with np.errstate(divide='ignore', invalid='ignore'):
            u, v, w = (h * s).sum(axis=1) / det, (q @ d) / det, along / det
            out[i] = ((np.abs(det) > 1e-14) & (u >= 0) & (v >= 0) & (u + v <= 1) & (w > 0)).any()
    return out


def enclosed(at):
    """Whether a place is inside the structure: nine ways in ten out of it meet the aircraft. Outside, under a wing
    and between the struts, seven in ten do at most."""
    if (at < hull[3]).any() or (at > hull[4]).any() or not blocked(at, AXES).all():
        return False
    return blocked(at, WAYS).mean() >= 0.9


def clear(to, e, far):
    """The eye on the line from `to` along `e`, `far` away or farther, that stands clear and outside the structure;
    None if none does."""
    for more in (0, 0.3, 0.6, 1.0, 1.5):
        at = to + unit(e) * (far + more)
        if cloud.query(at)[0] > CLEAR and not enclosed(at):
            moved_back[0] += more > 0
            return at
    moved_back[1] += 1
    return None
mid, reach = (low + high) / 2, np.linalg.norm(high - low) / 2
places = []                                               # (kind, eye, to, fov, near)
r = reach / math.tan(math.radians(20)) * 0.82
for e in [(1, 0.5, 1), (-1, 0.6, -1), (0.3, -1, 0.5), (0, 0.05, 1), (0.02, 1, 0.01), (1, 0.1, 0.05), (-1, 0.1, 0.05),
          (0, 0.05, -1), (0.02, -1, 0.01), (1, 0.5, -1), (-1, 0.6, 1), (-0.3, -1, -0.5), (1, -0.4, 1), (-1, -0.4, -1)]:
    places.append(('whole', mid + unit(e) * r, mid, 40, 0.3))
for base, (p, _, _) in old.items():
    lo, hi = p.min(0), p.max(0)
    axis = int(np.argmax(hi - lo))
    steps = max(1, int(math.ceil((hi - lo)[axis] / 1.5)))
    for k in range(steps):
        to = (lo + hi) / 2
        to[axis] = lo[axis] + (hi - lo)[axis] * (k + 0.5) / steps
        for e in [(1, 0.6, 0.4), (-1, 0.6, -0.4), (0.3, -1, 0.4), (-0.3, -0.8, -0.6), (0.2, 0.3, 1), (-0.2, 0.3, -1)]:
            at = clear(to, e, 1.6)
            if at is not None:
                places.append(('close', at, to, 60, 0.05))
# And from beside whatever has gone: the looks above aim along the middle of each part, which on a bomber is its
# fuselage, and on an airship the inside of its hull. They never aimed at an engine's nacelle or a car, and an eye within
# the hull was left out: the Zeppelin's cars lost a wall that showed from 1.6 m, and nothing here said so. So each
# half metre that lost triangles is looked at from the open places round it that acthin.py's places_beside() gives, 0.5 to 4 m
# off, but no more than MOST to an aircraft.
MOST = 6000
gone = []
for base in old:
    if base in new:
        key = lambda p: {tuple(sorted(map(tuple, t))) for t in np.round(p.reshape(-1, 3, 3), 3).tolist()}
        left = key(new[base][0])
        was = old[base][0].reshape(-1, 3, 3)
        gone.append(was[[tuple(sorted(map(tuple, t))) not in left for t in np.round(was, 3).tolist()]])
gone = np.concatenate(gone) if gone else np.zeros((0, 3, 3))
if len(gone):
    at_all, middle = acthin.places_beside(every.reshape(-1, 3, 3), gone)
    for at in at_all[::max(1, -(-len(at_all) // MOST))]:
        near_ = middle[np.argsort(np.linalg.norm(middle - at, axis=1))[0]]
        places.append(('beside', at, near_, 75, 0.05))
if eye is not None:
    for lean in (0.0, 0.15, -0.15):
        at = np.array(eye, float) + (0, 0, lean)
        for e in [(1, 0, 0), (1, -0.6, 0), (0.3, 0, 1), (0.3, 0, -1), (1, 0.6, 0), (-1, 0.1, 0.4), (-1, 0.1, -0.4)]:
            places.append(('pilot', at, at + unit(e), 90, 0.05))
for seat in seats:
    to = seat + (0, 0.4, 0)
    for e in [(-0.5, 1, 0), (0.5, 1, 0), (0, 0.5, 1), (0, 0.5, -1), (0.2, -1, 0.1)]:
        at = clear(to, e, 1.4)
        if at is not None:
            places.append(('stations', at, to, 60, 0.05))

kinds = ['whole', 'close', 'beside', 'pilot', 'stations']
if os.environ.get('KINDS'):
    places = [p for p in places if p[0] in os.environ['KINDS'].split(',')]
count = {k: [0, 0, 0, 0, 0, 0] for k in kinds}            # places, pixels that differ, new sky, sky gone, in patches, sky through the skin
worst = []


def patches(mask):
    """The pixels of a mask that lie in a block of it two by two: an edge that moved a hair is a line one pixel wide,
    and is not among them; a hole is."""
    block = mask[:-1, :-1] & mask[1:, :-1] & mask[:-1, 1:] & mask[1:, 1:]
    out = np.zeros_like(mask)
    out[:-1, :-1] |= block; out[1:, :-1] |= block; out[:-1, 1:] |= block; out[1:, 1:] |= block
    return out


def where(at, to, fov, far, mask):
    """The places in space of a picture's masked pixels, each at the distance `far` gives it."""
    d = unit(np.array(to, float) - np.array(at, float))
    side = unit(np.cross(d, (0, 1, 0) if abs(d[1]) < 0.99 else (1, 0, 0)))
    up = np.cross(side, d)
    tx = math.tan(math.radians(fov / 2))
    ty = tx * HIGH / WIDE
    rows, columns = np.nonzero(mask)
    x, y = ((columns + 0.5) / WIDE * 2 - 1) * tx, (1 - (rows + 0.5) / HIGH * 2) * ty
    return np.array(at, float) + far[rows, columns, None] * (d + x[:, None] * side + y[:, None] * up)
for end, pose in ((None, 'at rest'), (0, 'one end'), (-1, 'other end')):
    if end is not None and not hang:
        continue
    a, b = posed(old, hung, end), posed(new, hang, end)
    for kind, at, to, fov, near in places:
        if kind == 'beside' and pose != 'at rest':           # many, and a pose hides or bares little from there
            continue
        one, far_one = draw(a, at, to, fov, near)
        two, far_two = draw(b, at, to, fov, near)
        sky_one, sky_two = np.isinf(far_one), np.isinf(far_two)
        both = ~sky_one & ~sky_two
        moved = np.zeros(both.shape, bool)
        moved[both] = np.abs(far_one[both] - far_two[both]) > 0.004 + 0.01 * np.minimum(far_one[both], far_two[both])
        differ = (np.abs(one.astype(int) - two.astype(int)).max(axis=2) > 12) | moved | (sky_one != sky_two)
        n = int(differ.sum())
        row = count[kind]
        row[0] += 1
        row[1] += n
        row[2] += int((sky_two & ~sky_one).sum())
        row[3] += int((sky_one & ~sky_two).sum())
        # sky where there was none, and none beside it: an edge that moved a hair shows new sky beside the old, and a
        # crack or a hole shows it through the skin
        through = sky_two & ~sky_one & ~binary_dilation(sky_one, iterations=2)
        holes = patches(differ) | through
        row[4] += int(holes.sum())
        row[5] += int(through.sum())
        n = int(holes.sum()) + 20 * int(through.sum())
        if n:
            # where the patches lie, on the aircraft as it was (or as it is, where it was sky)
            far = np.where(np.isinf(far_one), far_two, far_one)
            lie = where(at, to, fov, far, holes & ~np.isinf(far))
            worst.append((n, kind, pose, one, two, holes, at, to, lie, fov))
            worst.sort(key=lambda w: -w[0])
            seen = set()
            worst = [w for w in worst if not (tuple(np.round(w[6], 3)) in seen or seen.add(tuple(np.round(w[6], 3))))][:12]
    for ids, _ in (a, b):
        GL.glDeleteBuffers(2, ids)

triangles = [sum(n for _, _, n in found.values()) for found in (old, new)]
total = sum(row[1] for row in count.values())
views = sum(row[0] for row in count.values())
print('%s: %d triangles, %d now (%.0f%%)' % (name, triangles[0], triangles[1], 100.0 * triangles[1] / triangles[0]))
if any(moved_back):
    print('  %d close eyes stepped back to stand %.2f m clear of the skin and outside the structure, %d left out' % (moved_back[0], CLEAR, moved_back[1]))
for kind in kinds:
    row = count[kind]
    if row[0]:
        print('  %-9s %4d places: %6d pixels differ (%.4f%%), %d of them in patches; new sky %d, through the skin %d; sky gone %d' % (
            kind, row[0], row[1], 100.0 * row[1] / (row[0] * WIDE * HIGH), row[4], row[2], row[5], row[3]))
print('  | %s | %d | %d | %d of %.0f million in %d pictures, %d in patches | new sky %d, through the skin %d |' % (
    name, triangles[0], triangles[1], total, views * WIDE * HIGH / 1e6, views, sum(row[4] for row in count.values()),
    sum(row[2] for row in count.values()), sum(row[5] for row in count.values())), flush=True)
json.dump(dict(aircraft=name, before=triangles[0], after=triangles[1], pictures=views, pixels=views * WIDE * HIGH,
               differ=total, patches=sum(row[4] for row in count.values()), kinds=count,
               parts={k: (old[k][2], new[k][2] if k in new else None) for k in old},
               worst=[dict(pixels=n, kind=kind, pose=pose, eye=list(map(float, at)), to=list(map(float, to)), fov=fov,
                           places=np.round(lie, 4).tolist()) for n, kind, pose, _, _, _, at, to, lie, fov in worst]),
          open(os.path.join(out, name + '.json'), 'w'), indent=1)
if worst:
    # each of the worst: the picture before, after, and the patches marked, about the largest patch at full size
    box = 240
    sheet = Image.new('RGB', (box * 2 * 3, box * 2 * len(worst)), 'white')
    for i, (n, kind, pose, one, two, holes, at, to, lie, fov) in enumerate(worst):
        rows, columns = np.nonzero(holes)
        r, c = int(np.median(rows)), int(np.median(columns))
        r, c = min(max(r, box // 2), HIGH - box // 2), min(max(c, box // 2), WIDE - box // 2)
        mark = two // 3
        mark[holes] = (255, 0, 0)
        for j, picture in enumerate((one, two, mark)):
            crop = Image.fromarray(picture[r - box // 2:r + box // 2, c - box // 2:c + box // 2])
            sheet.paste(crop.resize((box * 2, box * 2), Image.NEAREST), (j * box * 2, i * box * 2))
        about = np.median(lie, axis=0) if len(lie) else np.zeros(3)
        print('  worst %d: %s, %s: %d (patches, sky through the skin 20 each), from %.2f %.2f %.2f to %.2f %.2f %.2f, about %.3f %.3f %.3f' % (
            i + 1, kind, pose, n, *at, *to, *about))
    sheet.save(os.path.join(out, name + '.jpg'), quality=85)
