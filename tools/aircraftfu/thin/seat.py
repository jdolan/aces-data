"""Looks at an aircraft from its pilot's seat, as it was and as it is now, and counts the sky that shows where none did.

    seat.py AIRCRAFT BEFORE_MODELS AFTER_MODELS [OUT_DIR]

The game puts the pilot's eye where the model's `model.cfg` rests it, moved by the seat commands (to half a metre
each way) and by head tracking, and zooms the view to 30 degrees. So the eye is put where it rests, and at EYES (48)
other places within LEAN (0.2 m) of it each way, drawn afresh by SEED (1917): not the places acthin.py looks from.
Only places in open air are taken, by acthin's open_air() on the aircraft as it was: the head leans there from where
it rests through no surface, and no surface that faces the place is within 5 cm of it. From inside a wall or with a
skin that near, the game's view is broken in either model. Where the eye rests is always taken, and counted by
itself too. Of the sky, the pixels in a patch are counted apart (two pixels thick or more: a face that went from
behind an opening), as a hairline along a seam shows as single pixels that fall elsewhere whenever a corner moves
within the flatten; and the sky that is gone is counted by the same rule, which says whether such a seam is worse.
SEAT_AT="x y z;..." adds eyes, in the aircraft.json's axes (ahead, left, up). From each, six ways, each ACROSS (3)
pictures wide of 4096 cells: 107 cells to a degree in the middle, as the zoom shows on a screen 3840 wide. The
control surfaces are at rest, and at each end of their travel for every fourth eye.

The aircraft is drawn as the game culls it (back faces gone, an `alpha_test` material from both sides, a `blend_`
one left out), and nothing within 5 cm of the eye (CG_COCKPIT_NEAR). The counting is done where the drawing is:
  sky     pixels that show the sky now and showed the aircraft before, with no sky near them before: within two
          pixels, and as many more as half a millimetre is wide at that distance (an edge that moved a hair shows
          new sky beside the old; a hole shows it through the skin)
  other   pixels that show the aircraft both times, but 4 mm and a hundredth of its distance nearer or farther, and
          a surface that showed nowhere near them before, as near is for the sky: another surface showing where one
          went, and not the edge between two that moved a hair

An aircraft with a bomb sight (`bombSight` in its aircraft.json) is looked at from that too: from where it is
fixed and from 8 places within 2 cm of it, drawn as others see it, without the materials that model.cfg shows to its
own pilot alone.

Prints the counts, which OBJs the pixels lay on as the aircraft was, and a row for the table; writes
OUT_DIR/AIRCRAFT.seat.json and, if any sky shows, OUT_DIR/AIRCRAFT.seat.jpg: the twelve worst pictures, before,
after, and the sky marked red, about the place. RANK=other in the environment shows the worst of the other surfaces."""
import glob, json, math, os, sys
import numpy as np
from PIL import Image

SCRIPTS = os.environ.get('ACES_SCRIPTS', os.path.join(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'), 'tools', 'aircraftfu', 'convert'))
sys.path.insert(0, SCRIPTS)
import acthin, acjson

name, before, after = sys.argv[1:4]
out = sys.argv[4] if len(sys.argv) > 4 else '.'
os.makedirs(out, exist_ok=True)
CELLS = 4096
ACROSS = int(os.environ.get('ACROSS', 3))
EYES = int(os.environ.get('EYES', 48))
LEAN = float(os.environ.get('LEAN', 0.2))
SEED = int(os.environ.get('SEED', 1917))
RANK = int(os.environ.get('RANK', '') == 'other')          # RANK=other: the sheet shows the worst of the other surfaces
NEAR, FAR = 0.05, 300.0
SLIP = 0.0005              # how far an edge may have moved, in metres: acthin flattens within 0.2 mm
SKY = (1.0, 0.95, 0.3)
LIGHT = np.array((0.5, 0.7, 0.5)) / np.linalg.norm((0.5, 0.7, 0.5))

os.environ.setdefault('SDL_MAC_BACKGROUND_APP', '1')
import pygame
from OpenGL import GL
pygame.init()
pygame.display.set_mode((64, 64), pygame.OPENGL | pygame.HIDDEN)


def target(kind=GL.GL_RGBA8):
    """A picture to draw into, with its depths."""
    buffer = GL.glGenFramebuffers(1)
    GL.glBindFramebuffer(GL.GL_FRAMEBUFFER, buffer)
    colour, depth = GL.glGenTextures(1), GL.glGenTextures(1)
    GL.glBindTexture(GL.GL_TEXTURE_2D, colour)
    GL.glTexImage2D(GL.GL_TEXTURE_2D, 0, kind, CELLS, CELLS, 0, GL.GL_RGBA, GL.GL_UNSIGNED_BYTE, None)
    GL.glBindTexture(GL.GL_TEXTURE_2D, depth)
    GL.glTexImage2D(GL.GL_TEXTURE_2D, 0, GL.GL_DEPTH_COMPONENT32F, CELLS, CELLS, 0, GL.GL_DEPTH_COMPONENT, GL.GL_FLOAT, None)
    for t in (colour, depth):
        GL.glBindTexture(GL.GL_TEXTURE_2D, t)
        for k, v in ((GL.GL_TEXTURE_MIN_FILTER, GL.GL_NEAREST), (GL.GL_TEXTURE_MAG_FILTER, GL.GL_NEAREST),
                     (GL.GL_TEXTURE_WRAP_S, GL.GL_CLAMP_TO_EDGE), (GL.GL_TEXTURE_WRAP_T, GL.GL_CLAMP_TO_EDGE)):
            GL.glTexParameteri(GL.GL_TEXTURE_2D, k, v)
    GL.glFramebufferTexture2D(GL.GL_FRAMEBUFFER, GL.GL_COLOR_ATTACHMENT0, GL.GL_TEXTURE_2D, colour, 0)
    GL.glFramebufferTexture2D(GL.GL_FRAMEBUFFER, GL.GL_DEPTH_ATTACHMENT, GL.GL_TEXTURE_2D, depth, 0)
    assert GL.glCheckFramebufferStatus(GL.GL_FRAMEBUFFER) == GL.GL_FRAMEBUFFER_COMPLETE
    return buffer, colour, depth


def program(vertex, fragment):
    made = GL.glCreateProgram()
    for kind, source in ((GL.GL_VERTEX_SHADER, vertex), (GL.GL_FRAGMENT_SHADER, fragment)):
        shader = GL.glCreateShader(kind)
        GL.glShaderSource(shader, source)
        GL.glCompileShader(shader)
        assert GL.glGetShaderiv(shader, GL.GL_COMPILE_STATUS), GL.glGetShaderInfoLog(shader)
        GL.glAttachShader(made, shader)
    GL.glLinkProgram(made)
    assert GL.glGetProgramiv(made, GL.GL_LINK_STATUS), GL.glGetProgramInfoLog(made)
    return made


one, two, marks = target(), target(), target()
# which pixels count: `what` 0 the new sky through the skin, 1 another surface in a block two by two
COUNTER = program('''
    void main() { gl_Position = vec4(gl_Vertex.xy, 0.0, 1.0); }''', '''
    uniform sampler2D was, now; uniform float cells, a, b, slip; uniform int what;
    float deep(sampler2D t, vec2 at) { float z = texture2D(t, at / cells).r; return z >= 1.0 ? -1.0 : b / (a - (2.0 * z - 1.0)); }
    bool other(vec2 at) {
        float p = deep(was, at), q = deep(now, at);
        return p > 0.0 && q > 0.0 && abs(p - q) > 0.004 + 0.01 * min(p, q);
    }
    void main() {
        vec2 at = gl_FragCoord.xy;
        if (what == 0) {
            float p = deep(was, at);
            if (deep(now, at) > 0.0 || p < 0.0) discard;
            float r = clamp(2.0 + slip / p, 2.0, 24.0);
            for (int i = -24; i <= 24; i++) for (int j = -24; j <= 24; j++) {
                vec2 o = vec2(float(i), float(j));
                if (dot(o, o) <= r * r && deep(was, at + o) < 0.0) discard;
            }
        } else {
            if (!other(at)) discard;
            float p = deep(was, at), q = deep(now, at);
            float r = clamp(2.0 + slip / min(p, q), 2.0, 24.0);
            for (int i = -24; i <= 24; i++) for (int j = -24; j <= 24; j++) {
                vec2 o = vec2(float(i), float(j));
                if (dot(o, o) > r * r) continue;
                float w = deep(was, at + o);
                if (w > 0.0 && abs(w - q) <= 0.004 + 0.01 * min(w, q)) discard;
            }
        }
        gl_FragColor = vec4(1.0);
    }''')
A, B = (FAR + NEAR) / (FAR - NEAR), 2 * FAR * NEAR / (FAR - NEAR)
query = int(np.asarray(GL.glGenQueries(1)).ravel()[0])
GL.glViewport(0, 0, CELLS, CELLS)
GL.glFrontFace(GL.GL_CCW); GL.glCullFace(GL.GL_BACK)
GL.glPixelStorei(GL.GL_PACK_ALIGNMENT, 1)


def parts(models, leave=()):
    """Each OBJ of the aircraft in a tree: its corners' places and colours, as drawn, without the materials named
    in `leave`. As check.py's."""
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
        if leave:
            casts &= ~np.isin(mesh.group, [g for g in range(len(mesh.groups)) if mesh.material(g).split('/')[-1] in leave])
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
    # each corner's colour, and in its fourth place the number of its part, by NAMES, from 1
    colours = np.concatenate([np.concatenate([c, np.full((len(c), 1), (NAMES.index(base) + 1) / 255.0)], axis=1)
                              for base, (_, c, _) in found.items()]).astype(np.float32)
    ids = GL.glGenBuffers(2)
    for i, data in zip(ids, (places, colours)):
        GL.glBindBuffer(GL.GL_ARRAY_BUFFER, i)
        GL.glBufferData(GL.GL_ARRAY_BUFFER, data.nbytes, data, GL.GL_STATIC_DRAW)
    return ids, len(places)


WAYS = [((1, 0, 0), (0, 1, 0)), ((-1, 0, 0), (0, 1, 0)), ((0, 1, 0), (0, 0, 1)), ((0, -1, 0), (0, 0, 1)),
        ((0, 0, 1), (0, 1, 0)), ((0, 0, -1), (0, 1, 0))]


def matrix(eye, way, i, j):
    """The view from the eye one of the six ways, its picture (i, j) of ACROSS each way."""
    forward, up = (np.array(v, float) for v in WAYS[way])
    right = np.cross(forward, up)
    view = np.eye(4)
    view[0, :3], view[1, :3], view[2, :3] = right, up, forward
    view[:3, 3] = -view[:3, :3] @ np.asarray(eye, float)
    lens = np.zeros((4, 4))
    lens[0, 0] = lens[1, 1] = 1
    lens[2, 2], lens[2, 3] = A, -B
    lens[3, 2] = 1
    tile = np.diag([ACROSS, ACROSS, 1.0, 1.0])
    tile[0, 3], tile[1, 3] = ACROSS - 1 - 2 * i, ACROSS - 1 - 2 * j
    return tile @ lens @ view


def paint(model, into, m):
    (places, colours), count = model
    GL.glUseProgram(0)
    GL.glBindFramebuffer(GL.GL_FRAMEBUFFER, into[0])
    GL.glEnable(GL.GL_DEPTH_TEST); GL.glDepthFunc(GL.GL_LESS); GL.glEnable(GL.GL_CULL_FACE)
    GL.glFrontFace(GL.GL_CCW)
    GL.glClearColor(*SKY, 0)
    GL.glClear(GL.GL_COLOR_BUFFER_BIT | GL.GL_DEPTH_BUFFER_BIT)
    GL.glMatrixMode(GL.GL_MODELVIEW); GL.glLoadIdentity()
    GL.glMatrixMode(GL.GL_PROJECTION); GL.glLoadMatrixf(np.ascontiguousarray(m.T, np.float32))
    GL.glEnableClientState(GL.GL_VERTEX_ARRAY); GL.glEnableClientState(GL.GL_COLOR_ARRAY)
    GL.glBindBuffer(GL.GL_ARRAY_BUFFER, places); GL.glVertexPointer(3, GL.GL_FLOAT, 0, None)
    GL.glBindBuffer(GL.GL_ARRAY_BUFFER, colours); GL.glColorPointer(4, GL.GL_FLOAT, 0, None)
    GL.glDrawArrays(GL.GL_TRIANGLES, 0, count)
    GL.glDisableClientState(GL.GL_VERTEX_ARRAY); GL.glDisableClientState(GL.GL_COLOR_ARRAY)
    GL.glBindBuffer(GL.GL_ARRAY_BUFFER, 0)


def counted(what, mark=False, back=False):
    """How many pixels count, of the two pictures drawn; with `mark`, they are drawn into the marks as well. With
    `back` the pictures change places: what counted 0 is then the sky that is gone, by the same rule."""
    GL.glBindFramebuffer(GL.GL_FRAMEBUFFER, marks[0])
    GL.glDisable(GL.GL_DEPTH_TEST); GL.glDisable(GL.GL_CULL_FACE)
    if mark:
        GL.glClearColor(0, 0, 0, 0)
        GL.glClear(GL.GL_COLOR_BUFFER_BIT)
    GL.glColorMask(mark, mark, mark, mark)
    GL.glUseProgram(COUNTER)
    for unit, (which, texture) in enumerate((('was', (two if back else one)[2]), ('now', (one if back else two)[2]))):
        GL.glActiveTexture(GL.GL_TEXTURE0 + unit)
        GL.glBindTexture(GL.GL_TEXTURE_2D, texture)
        GL.glUniform1i(GL.glGetUniformLocation(COUNTER, which), unit)
    GL.glActiveTexture(GL.GL_TEXTURE0)
    GL.glUniform1f(GL.glGetUniformLocation(COUNTER, 'cells'), float(CELLS))
    GL.glUniform1f(GL.glGetUniformLocation(COUNTER, 'a'), A)
    GL.glUniform1f(GL.glGetUniformLocation(COUNTER, 'b'), B)
    GL.glUniform1i(GL.glGetUniformLocation(COUNTER, 'what'), what)
    GL.glUniform1f(GL.glGetUniformLocation(COUNTER, 'slip'), SLIP * CELLS * ACROSS / 2)
    GL.glBeginQuery(GL.GL_SAMPLES_PASSED, query)
    GL.glBegin(GL.GL_TRIANGLES)
    for x, y in ((-1, -1), (3, -1), (-1, 3)):
        GL.glVertex2f(x, y)
    GL.glEnd()
    GL.glEndQuery(GL.GL_SAMPLES_PASSED)
    GL.glColorMask(True, True, True, True)
    GL.glUseProgram(0)
    return int(GL.glGetQueryObjectuiv(query, GL.GL_QUERY_RESULT))


def lay(what):
    """How many of the pixels that count lay on each part, as the aircraft was: by the part's number. And how many
    of them are in a patch: with five more among the eight about them, so two pixels thick or more. A hairline that
    shows as single pixels, or as a line one pixel wide, is not a patch."""
    counted(what, mark=True)
    GL.glBindFramebuffer(GL.GL_FRAMEBUFFER, marks[0])
    mask = np.frombuffer(GL.glReadPixels(0, 0, CELLS, CELLS, GL.GL_RED, GL.GL_UNSIGNED_BYTE), np.uint8) > 0
    GL.glBindFramebuffer(GL.GL_FRAMEBUFFER, one[0])
    number = np.frombuffer(GL.glReadPixels(0, 0, CELLS, CELLS, GL.GL_ALPHA, GL.GL_UNSIGNED_BYTE), np.uint8)
    grid = np.zeros((CELLS + 2, CELLS + 2), np.uint8)
    grid[1:-1, 1:-1] = mask.reshape(CELLS, CELLS)
    ys, xs = np.nonzero(grid)
    about = sum(grid[ys + i, xs + j].astype(np.int32) for i in (-1, 0, 1) for j in (-1, 0, 1))
    return np.bincount(number[mask], minlength=len(NAMES) + 1), int((about >= 6).sum())


def read(which):
    GL.glBindFramebuffer(GL.GL_FRAMEBUFFER, which[0])
    got = GL.glReadPixels(0, 0, CELLS, CELLS, GL.GL_RGB, GL.GL_UNSIGNED_BYTE)
    return np.frombuffer(got, np.uint8).reshape(CELLS, CELLS, 3)[::-1]


NAMES = sorted({os.path.basename(p) for models in (before, after)
                for p in glob.glob(os.path.join(models, 'aircraft', name, '*.obj'))})
directory = os.path.join(after, 'aircraft', name)
acthin.MODELS = after
own, _ = acthin.config(directory)
sight = acthin.bomb_sight(directory)
old, new = parts(before), parts(after)
# as others see it, for the bomb sight
out_old, out_new = (parts(before, own), parts(after, own)) if sight is not None and own else (old, new)
acthin.MODELS = before
hung = acthin.hinges(os.path.join(before, 'aircraft', name))
acthin.MODELS = after
hang = acthin.hinges(directory)
_, rest = acthin.config(directory)
if rest is None:
    sys.exit('%s: its model.cfg names no eye' % name)
rest = np.array(rest, float)
random = np.random.default_rng(SEED)
acthin.MODELS = before
stands = acthin.standing(os.path.join(before, 'aircraft', name))
acthin.MODELS = after
eyes, tried = [rest], 0
while len(eyes) < EYES + 1 and tried < 40 * EYES:
    some = rest + (random.random((EYES, 3)) * 2 - 1) * LEAN
    tried += len(some)
    eyes += list(some[acthin.open_air(stands, rest, some)])
eyes = eyes[:EYES + 1]
extra = [np.array([float(v) for v in at.split()]) for at in os.environ.get('SEAT_AT', '').split(';') if at.strip()]
eyes += [np.array((x, z, y)) for x, y, z in extra]                       # ahead, left, up: an OBJ's are ahead, up, left
seats = len(eyes)
if sight is not None:
    eyes += [np.array(sight, float)] + [np.array(sight, float) + (random.random(3) * 2 - 1) * 0.02 for _ in range(8)]

total = dict(pictures=0, sky=0, other=0, with_sky=0, sight_sky=0, sight_other=0, rest_sky=0, rest_other=0,
             thick=0, gone=0, rest_thick=0, rest_gone=0)
on = np.zeros((2, len(NAMES) + 1), np.int64)                  # the sky and the other pixels, by the part they lay on
worst = []
for end, pose in ((None, 'at rest'), (0, 'one end'), (-1, 'other end')):
    if end is not None and not hang:
        continue
    models = [(posed(old, hung, end), posed(new, hang, end))]
    models.append((posed(out_old, hung, end), posed(out_new, hang, end)) if out_old is not old else models[0])
    for n, eye in enumerate(eyes):
        if end is not None and n % 4 and EYES >= n < seats:
            continue
        a, b = models[n >= seats]
        for way in range(6):
            for i in range(ACROSS):
                for j in range(ACROSS):
                    m = matrix(eye, way, i, j)
                    paint(a, one, m)
                    paint(b, two, m)
                    sky, other, gone, thick = counted(0), counted(1), counted(0, back=True), 0
                    if sky:
                        lain, thick = lay(0)
                        on[0] += lain
                    total['gone'] += gone
                    total['thick'] += thick
                    total['pictures'] += 1
                    total['sky'] += sky
                    total['other'] += other
                    total['with_sky'] += sky > 0
                    if n >= seats:
                        total['sight_sky'] += sky
                        total['sight_other'] += other
                    if n == 0 and end is None:
                        total['rest_sky'] += sky
                        total['rest_other'] += other
                        total['rest_thick'] += thick
                        total['rest_gone'] += gone
                    if (other if RANK else sky):
                        worst.append((other if RANK else sky, pose, n, eye, way, i, j, end, thick))
                    if other:
                        on[1] += lay(1)[0]
    for pair in models[:1] + ([models[1]] if models[1] is not models[0] else []):
        for ids, _ in pair:
            GL.glDeleteBuffers(2, ids)

worst.sort(key=lambda w: (-w[8], -w[0]))                              # the patches first, then the most pixels
triangles = [sum(n for _, _, n in found.values()) for found in (old, new)]
print('%s: from the seat, %d eyes (of %d places tried in the box, the first %d in open air): %d pixels of sky '
      'through the skin in %d of %d pictures, %d of them in patches; %d of sky gone; %d of another surface' % (
          name, len(eyes), tried, EYES, total['sky'], total['with_sky'], total['pictures'], total['thick'],
          total['gone'], total['other']))
print('  of those from where the eye rests, the surfaces at rest: %d of sky, %d of them in patches; %d of sky gone; '
      '%d of another surface' % (total['rest_sky'], total['rest_thick'], total['rest_gone'], total['rest_other']))
if sight is not None:
    print('  of those from the bomb sight, %d eyes: %d of sky, %d of another surface' % (
        len(eyes) - seats, total['sight_sky'], total['sight_other']))
lain = {NAMES[k - 1]: (int(on[0, k]), int(on[1, k])) for k in range(1, len(NAMES) + 1) if on[:, k].any()}
if lain:
    print('  they lay on: ' + '; '.join('%s %d sky, %d other' % (base, *n)
                                         for base, n in sorted(lain.items(), key=lambda kv: -sum(kv[1]))))
print('  | %s | %d | %d | seat: %d sky, %d in patches (rest eye: %d, %d in patches); %d sky gone; %d other, '
      'in %d pictures of %d million |' % (
          name, triangles[0], triangles[1], total['sky'], total['thick'], total['rest_sky'], total['rest_thick'],
          total['gone'], total['other'], total['pictures'], CELLS * CELLS // 1000000), flush=True)
rows = []
if worst:
    side = 360
    sheet = Image.new('RGB', (side * 3, side * min(12, len(worst))), 'white')
    made = {}
    for k, (sky, pose, n, eye, way, i, j, end, thick) in enumerate(worst[:12]):
        if (end, n >= seats) not in made:
            made[end, n >= seats] = ((posed(out_old, hung, end), posed(out_new, hang, end)) if n >= seats else
                                     (posed(old, hung, end), posed(new, hang, end)))
        a, b = made[end, n >= seats]
        m = matrix(eye, way, i, j)
        paint(a, one, m)
        paint(b, two, m)
        counted(RANK, mark=True)
        was, now, mask = read(one), read(two), read(marks)[:, :, 0] > 0
        ys, xs = np.nonzero(mask)
        # a marked pixel in the midst of them: of those in a patch, where there are any
        grid = np.zeros((CELLS + 2, CELLS + 2), np.uint8)
        grid[1:-1, 1:-1] = mask
        about = sum(grid[ys + 1 + i, xs + 1 + j].astype(np.int32) for i in (-1, 0, 1) for j in (-1, 0, 1))
        of = np.nonzero(about >= 6)[0] if (about >= 6).any() else np.arange(len(ys))
        nearest = of[np.argmin((ys[of] - np.median(ys[of])) ** 2 + (xs[of] - np.median(xs[of])) ** 2)]
        r, c = int(ys[nearest]), int(xs[nearest])
        half = 90
        r, c = min(max(r, half), CELLS - half), min(max(c, half), CELLS - half)
        # where the place lies in space: along the middle pixel's ray, at the distance the picture before gives
        GL.glBindFramebuffer(GL.GL_FRAMEBUFFER, one[0])
        z = float(np.frombuffer(GL.glReadPixels(c, CELLS - 1 - r, 1, 1, GL.GL_DEPTH_COMPONENT, GL.GL_FLOAT), np.float32)[0])
        clip = np.array([(c + 0.5) / CELLS * 2 - 1, 1 - (r + 0.5) / CELLS * 2, 2 * z - 1, 1.0])
        at = np.linalg.solve(m, clip)
        at = at[:3] / at[3]
        marked = (now[r - half:r + half, c - half:c + half] // 3).copy()
        marked[mask[r - half:r + half, c - half:c + half]] = (255, 0, 0)
        for q, picture in enumerate((was[r - half:r + half, c - half:c + half], now[r - half:r + half, c - half:c + half], marked)):
            sheet.paste(Image.fromarray(np.ascontiguousarray(picture)).resize((side, side), Image.NEAREST), (q * side, k * side))
        offset = eye - (rest if n < seats else np.array(sight, float))
        print('  worst %d: %d pixels, %d in patches, %s, %s %d at %.3f %.3f %.3f (%+.2f %+.2f %+.2f from rest), '
              'about %.3f %.3f %.3f, %.2f m off, over %d by %d pixels' % (
                  k + 1, sky, thick, pose, 'eye' if n < seats else 'bomb sight', n, *eye, *offset, *at,
                  np.linalg.norm(at - eye), xs.max() - xs.min() + 1, ys.max() - ys.min() + 1))
        rows.append(dict(sky=sky, patches=thick, pose=pose, eye=[float(v) for v in eye], about=[float(v) for v in at]))
    sheet.save(os.path.join(out, name + '.seat.jpg'), quality=88)
json.dump(dict(aircraft=name, before=triangles[0], after=triangles[1], eyes=len(eyes), worst=rows, on=lain, **total),
          open(os.path.join(out, name + '.seat.json'), 'w'), indent=1)
