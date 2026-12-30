"""Looks at each crack that fleet.py found, straight on from 6 cm against a yellow sky, with the whole aircraft drawn
as the game draws it (back faces culled, two-sided materials from both sides). A crack that shows sky in a frame
otherwise filled by the aircraft is one a player can see through. Reads only; a hidden window.
probe.py [AIRCRAFT …]   reads out/cracks.json, writes out/probe.json, out/<aircraft>-N.png for some."""
import collections, glob, json, math, os, sys
import numpy as np
from PIL import Image
import re
sys.path.insert(0, os.path.join(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'), 'tools', 'aircraftfu', 'convert'))
import acthin


def drawn(mesh):
    """Which triangles are drawn, and which from both sides, by the material's .mat: a `blend_` surface is glass,
    and is not drawn here; an `alpha_test` one is drawn from both sides, whole."""
    casts, both = np.ones(len(mesh.f), bool), np.zeros(len(mesh.f), bool)
    for g in range(len(mesh.groups)):
        path = os.path.join(acthin.MODELS, mesh.material(g) + '.mat')
        text = open(path).read() if os.path.exists(path) else ''
        mine = mesh.group == g
        if re.search(r'^\s*surface\s.*blend_', text, re.M):
            casts[mine] = False
        elif re.search(r'alpha_test', text):
            both[mine] = True
    return casts, both

A = os.environ.get('SEAMS_MODELS', os.path.join(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'), 'target', 'aces', 'models', 'aircraft'))
OUT = os.path.join(os.environ.get('ACES_SCRATCH', '/tmp/aircraftfu'), 'seams', 'out')
TAG = os.environ.get('SEAMS_TAG', '')
acthin.MODELS = os.path.join(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'), 'target', 'aces', 'models')
table = json.load(open(OUT + 'cracks%s.json' % TAG))
names = sys.argv[1:] or sorted(table)
PLACES, WIDE, HIGH, AWAY, FOV = 160, 640, 480, 0.06, math.radians(60)
SKY = (1.0, 0.95, 0.3)

os.environ.setdefault('SDL_MAC_BACKGROUND_APP', '1')
import pygame
from OpenGL import GL
pygame.init()
pygame.display.set_mode((64, 64), pygame.OPENGL | pygame.HIDDEN)
buffer = GL.glGenFramebuffers(1)
GL.glBindFramebuffer(GL.GL_FRAMEBUFFER, buffer)
colour, depth = GL.glGenTextures(1), GL.glGenRenderbuffers(1)
GL.glBindTexture(GL.GL_TEXTURE_2D, colour)
GL.glTexImage2D(GL.GL_TEXTURE_2D, 0, GL.GL_RGBA8, WIDE, HIGH, 0, GL.GL_RGBA, GL.GL_UNSIGNED_BYTE, None)
GL.glTexParameteri(GL.GL_TEXTURE_2D, GL.GL_TEXTURE_MIN_FILTER, GL.GL_NEAREST)
GL.glFramebufferTexture2D(GL.GL_FRAMEBUFFER, GL.GL_COLOR_ATTACHMENT0, GL.GL_TEXTURE_2D, colour, 0)
GL.glBindRenderbuffer(GL.GL_RENDERBUFFER, depth)
GL.glRenderbufferStorage(GL.GL_RENDERBUFFER, GL.GL_DEPTH_COMPONENT24, WIDE, HIGH)
GL.glFramebufferRenderbuffer(GL.GL_FRAMEBUFFER, GL.GL_DEPTH_ATTACHMENT, GL.GL_RENDERBUFFER, depth)
assert GL.glCheckFramebufferStatus(GL.GL_FRAMEBUFFER) == GL.GL_FRAMEBUFFER_COMPLETE
GL.glViewport(0, 0, WIDE, HIGH)
GL.glEnable(GL.GL_DEPTH_TEST); GL.glDepthFunc(GL.GL_LESS)
GL.glFrontFace(GL.GL_CCW); GL.glCullFace(GL.GL_BACK); GL.glEnable(GL.GL_CULL_FACE)
GL.glClearColor(*SKY, 1)
GL.glPixelStorei(GL.GL_PACK_ALIGNMENT, 1)
GL.glEnableClientState(GL.GL_VERTEX_ARRAY); GL.glEnableClientState(GL.GL_COLOR_ARRAY)


def load(name):
    """The aircraft's triangles as the game draws them, shaded by their normals: places and colours."""
    places, colours = [], []
    for path in sorted(glob.glob(A + name + '/*.obj')):
        base = os.path.basename(path)
        if 'propeller' in base or base.endswith('-gun.obj') or base.endswith('-post.obj'):
            continue
        try:
            mesh = acthin.Mesh(path)
            casts, both = drawn(mesh)
        except Exception as e:
            sys.stderr.write('%s/%s: left out (%s)\n' % (name, base, e))
            continue
        f = np.concatenate([mesh.f[casts], mesh.f[casts & both][:, ::-1]])
        if not len(f):
            continue
        p = mesh.v[f[:, :, 0]]
        n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
        n = n / np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
        shade = 0.16 + 0.22 * np.abs(n @ np.array((0.5, 0.7, 0.5)))
        places.append(p.reshape(-1, 3).astype(np.float32))
        colours.append(np.repeat(np.repeat(shade[:, None], 3, axis=0), 3, axis=1).astype(np.float32) * np.array((0.9, 1.0, 1.25), np.float32))
    return np.concatenate(places), np.concatenate(colours)


def look(at, out):
    d = -np.array(out)
    eye = np.array(at) + AWAY * np.array(out)
    side = np.cross(d, (0, 1, 0) if abs(d[1]) < 0.99 else (1, 0, 0)); side /= np.linalg.norm(side)
    up = np.cross(side, d)
    near, far = 0.01, 80.0
    tx = math.tan(FOV / 2); ty = tx * HIGH / WIDE
    view = np.eye(4)
    view[0, :3], view[1, :3], view[2, :3] = side, up, d
    view[:3, 3] = -view[:3, :3] @ eye
    lens = np.zeros((4, 4))
    lens[0, 0], lens[1, 1] = 1 / tx, 1 / ty
    lens[2, 2], lens[2, 3] = (far + near) / (far - near), -2 * far * near / (far - near)
    lens[3, 2] = 1
    GL.glMatrixMode(GL.GL_MODELVIEW); GL.glLoadIdentity()
    GL.glMatrixMode(GL.GL_PROJECTION); GL.glLoadMatrixf(np.ascontiguousarray((lens @ view).T, np.float32))
    GL.glClear(GL.GL_COLOR_BUFFER_BIT | GL.GL_DEPTH_BUFFER_BIT)
    GL.glDrawArrays(GL.GL_TRIANGLES, 0, count)
    rgb = np.frombuffer(GL.glReadPixels(0, 0, WIDE, HIGH, GL.GL_RGB, GL.GL_UNSIGNED_BYTE), np.uint8).reshape(HIGH, WIDE, 3)[::-1, ::-1]
    sky = (rgb[..., 0] > 240) & (rgb[..., 1] > 225) & (rgb[..., 2] < 100)
    return rgb, sky


result = json.load(open(OUT + 'probe%s.json' % TAG)) if os.path.exists(OUT + 'probe%s.json' % TAG) else {}
for name in names:
    every = [dict(c, part=part) for part, found in table[name]['parts'].items() if not part.endswith('-gun.obj') for c in found if c['broad']]
    if not every:
        print('%-20s no cracks in its surfaces' % name, flush=True)
        continue
    every.sort(key=lambda c: (c['part'], c['material'], c['at']))
    # places at equal steps of the cracks' length, so that each stands for as much crack as another
    run = np.cumsum([c['length'] for c in every])
    some = [every[int(i)] for i in np.unique(np.searchsorted(run, (np.arange(PLACES) + 0.5) * run[-1] / PLACES))]
    places, colours = load(name)
    count = len(places)
    GL.glVertexPointer(3, GL.GL_FLOAT, 0, places); GL.glColorPointer(3, GL.GL_FLOAT, 0, colours)
    rows, saved = [], 0
    for k, c in enumerate(some):
        rgb, sky = look(c['at'], c['out'])
        share = float(sky.mean())
        # sky through a surface: some, in a frame the aircraft otherwise fills. Mostly sky is a wire or an edge.
        seen = 0.0003 < share < 0.08       # a crack of 4 mm across the frame is 7.5% of it
        rows.append(dict(part=c['part'], material=c['material'], width=c['width'], at=c['at'], sky=share, seen=seen))
        if seen and saved < 12 and k % 3 == 0:
            Image.fromarray(np.ascontiguousarray(rgb)).save(OUT + '%s%s-%d.png' % (name, TAG, saved))
            rows[-1]['picture'] = '%s%s-%d.png' % (name, TAG, saved)
            saved += 1
    result[name] = dict(rows=rows, cracks=len(every), metres=sum(c['length'] for c in every) / 2,
                        seen=sum(r['seen'] for r in rows) * (run[-1] / 2) / len(rows))
    by = collections.defaultdict(lambda: [0, 0])
    total = collections.Counter()
    for c in every:
        total[c['part'][:-4] + ':' + c['material']] += c['length'] / 2
    for r in rows:
        by[r['part'][:-4] + ':' + r['material']][0] += 1
        by[r['part'][:-4] + ':' + r['material']][1] += r['seen']
    est = {k: s * (run[-1] / 2) / len(rows) for k, (n, s) in by.items() if s}
    print('%-20s %6.1f m of crack in its surfaces; %3d places looked at, %3d with sky through: about %5.1f m: %s' % (name, run[-1] / 2, len(rows), sum(r['seen'] for r in rows), sum(est.values()),
          ', '.join('%s %.1f m (%d of %d)' % (k, m, by[k][1], by[k][0]) for k, m in sorted(est.items(), key=lambda kv: -kv[1])[:5])), flush=True)
    json.dump(result, open(OUT + 'probe%s.json' % TAG, 'w'))
