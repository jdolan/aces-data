"""Draws each aircraft whole from six sides, as it ships and as welded in trial/, and counts the pixels that differ:
a weld that moved a surface, turned a face over or opened a hole shows as a patch. Flat shading by the faces' normals.
compare.py AIRCRAFT …   writes out/compare-<aircraft>.jpg (welded above, difference below)."""
import glob, math, os, re, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.join(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'), 'tools', 'aircraftfu', 'convert'))
import acthin
acthin.MODELS = os.path.join(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'), 'target', 'aces', 'models')
A = os.path.join(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'), 'target', 'aces', 'models', 'aircraft')
T = os.environ.get('COMPARE_WITH', os.path.join(os.environ.get('ACES_SCRATCH', '/tmp/aircraftfu'), 'seams', 'trial'))
OUT = os.path.join(os.environ.get('ACES_SCRATCH', '/tmp/aircraftfu'), 'seams', 'out')
WIDE, HIGH = 960, 720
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
GL.glViewport(0, 0, WIDE, HIGH)
GL.glEnable(GL.GL_DEPTH_TEST); GL.glDepthFunc(GL.GL_LESS)
GL.glFrontFace(GL.GL_CCW); GL.glCullFace(GL.GL_BACK); GL.glEnable(GL.GL_CULL_FACE)
GL.glClearColor(1.0, 0.95, 0.3, 1)
GL.glPixelStorei(GL.GL_PACK_ALIGNMENT, 1)
GL.glEnableClientState(GL.GL_VERTEX_ARRAY); GL.glEnableClientState(GL.GL_COLOR_ARRAY)


def load(folder):
    places, colours = [], []
    for path in sorted(glob.glob(folder + '/*.obj')):
        base = os.path.basename(path)
        if 'propeller' in base or base.endswith('-gun.obj') or base.endswith('-post.obj'):
            continue
        mesh = acthin.Mesh(path)
        casts, both = np.ones(len(mesh.f), bool), np.zeros(len(mesh.f), bool)
        for g in range(len(mesh.groups)):
            mat = os.path.join(acthin.MODELS, mesh.material(g) + '.mat')
            text = open(mat).read() if os.path.exists(mat) else ''
            if re.search(r'^\s*surface\s.*blend_', text, re.M):
                casts[mesh.group == g] = False
            elif re.search(r'alpha_test', text):
                both[mesh.group == g] = True
        f = np.concatenate([mesh.f[casts], mesh.f[casts & both][:, ::-1]])
        p = mesh.v[f[:, :, 0]]
        n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
        n = n / np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
        shade = 0.25 + 0.3 * np.abs(n @ np.array((0.5, 0.7, 0.5))) + 0.2 * np.abs(n[:, 0])
        places.append(p.reshape(-1, 3).astype(np.float32))
        colours.append(np.repeat(np.repeat(shade[:, None], 3, axis=0), 3, axis=1).astype(np.float32))
    return np.concatenate(places), np.concatenate(colours)


def draw(places, colours, eye, to):
    d = np.array(to) - np.array(eye); d = d / np.linalg.norm(d)
    side = np.cross(d, (0, 1, 0) if abs(d[1]) < 0.99 else (1, 0, 0)); side /= np.linalg.norm(side)
    up = np.cross(side, d)
    near, far = 0.3, 200.0
    tx = math.tan(math.radians(20)); ty = tx * HIGH / WIDE
    view = np.eye(4)
    view[0, :3], view[1, :3], view[2, :3] = side, up, d
    view[:3, 3] = -view[:3, :3] @ np.array(eye)
    lens = np.zeros((4, 4))
    lens[0, 0], lens[1, 1] = 1 / tx, 1 / ty
    lens[2, 2], lens[2, 3] = (far + near) / (far - near), -2 * far * near / (far - near)
    lens[3, 2] = 1
    GL.glMatrixMode(GL.GL_MODELVIEW); GL.glLoadIdentity()
    GL.glMatrixMode(GL.GL_PROJECTION); GL.glLoadMatrixf(np.ascontiguousarray((lens @ view).T, np.float32))
    GL.glClear(GL.GL_COLOR_BUFFER_BIT | GL.GL_DEPTH_BUFFER_BIT)
    GL.glVertexPointer(3, GL.GL_FLOAT, 0, places); GL.glColorPointer(3, GL.GL_FLOAT, 0, colours)
    GL.glDrawArrays(GL.GL_TRIANGLES, 0, len(places))
    return np.frombuffer(GL.glReadPixels(0, 0, WIDE, HIGH, GL.GL_RGB, GL.GL_UNSIGNED_BYTE), np.uint8).reshape(HIGH, WIDE, 3)[::-1, ::-1].copy()


for name in sys.argv[1:]:
    a, b = load(A + name), load(T + name)
    low, high = a[0].min(0), a[0].max(0)
    mid, reach = (low + high) / 2, np.linalg.norm(high - low) / 2
    r = reach / math.tan(math.radians(20)) * 0.82
    eyes = [(1, 0.5, 1), (-1, 0.6, -1), (0.3, -1, 0.5), (0, 0.05, 1), (0.02, 1, 0.01), (1, 0.1, 0.05)]
    sheet = Image.new('RGB', (WIDE * 3, HIGH * 2))
    total = worst = 0
    for k, e in enumerate(eyes):
        e = np.array(e) / np.linalg.norm(e)
        one, two = draw(*a, mid + e * r, mid), draw(*b, mid + e * r, mid)
        differ = (np.abs(one.astype(int) - two.astype(int)).max(axis=2) > 12)
        total += int(differ.sum()); worst = max(worst, int(differ.sum()))
        if k < 3:
            sheet.paste(Image.fromarray(two), (k * WIDE, 0))
            mark = two // 3
            mark[differ] = (255, 0, 0)
            sheet.paste(Image.fromarray(mark), (k * WIDE, HIGH))
    sheet.resize((WIDE * 3 // 2, HIGH)).save(OUT + 'compare-%s.jpg' % name, quality=85)
    print('%-20s %d triangles; pixels that differ in six views of %d: %d in all, %d in the worst' % (name, len(a[0]) // 3, WIDE * HIGH, total, worst), flush=True)
