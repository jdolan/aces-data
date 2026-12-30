"""side.py AIRCRAFT OUT.png X0 X1 Y0 Y1 [left|right|top|bottom] [SCALE] [MATERIALS...]: an aircraft's airframe (or
FILE=part.obj) looked at square from one side, over x X0..X1 and y Y0..Y1 (OBJ axes, metres; from the top or the
bottom Y0..Y1 is z, toward the left wing): to the left each face in a colour for its material with its edges drawn,
to the right the paint that it wears (its diffuse map). The outermost face at each place. MODELS= is the models'
folder, the worktree's by default. The processor alone: no GPU."""
import sys, os
sys.path[:0] = [os.path.join(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'), 'tools', 'aircraftfu', 'convert')]
import numpy as np
from PIL import Image
import acthin
name, out = sys.argv[1:3]
x0, x1, y0, y1 = map(float, sys.argv[3:7])
side = sys.argv[7] if len(sys.argv) > 7 else 'left'
scale = float(sys.argv[8]) if len(sys.argv) > 8 else 2500.0      # pixels a metre
only = sys.argv[9:]
root = os.environ.get('MODELS', os.path.join(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'), 'target', 'aces', 'models'))
m = acthin.Mesh('%s/aircraft/%s/%s' % (root, name, os.environ.get('FILE', name + '.obj')))
mat = np.array([m.material(g) for g in m.group])
last = np.array([s.split('/')[-1] for s in mat])
P = m.v[m.f[:, :, 0]]; UV = m.vt[m.f[:, :, 1]]
sign = 1 if side in ('left', 'top') else -1
across = 2 if side in ('left', 'right') else 1                    # the axis looked along
upward = 1 if side in ('left', 'right') else 2                    # the axis up the picture
n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
keep = (n[:, across] * sign > 0) & (P[:, :, 0].max(1) > x0) & (P[:, :, 0].min(1) < x1) & (P[:, :, upward].max(1) > y0) & (P[:, :, upward].min(1) < y1)
if only: keep &= np.isin(last, only)
P, UV, mat, last = P[keep], UV[keep], mat[keep], last[keep]
W, H = int((x1 - x0) * scale), int((y1 - y0) * scale)
depth = np.full((H, W), -1e9); which = np.full((H, W), -1); bary = np.zeros((H, W, 3))
px = (P[:, :, 0] - x0) * scale if side == 'right' else (x1 - P[:, :, 0]) * scale     # the nose to the left, seen from the left
py = (y1 - P[:, :, 1]) * scale if upward == 1 else ((P[:, :, 2] - y0) * scale if side == 'top' else (y1 - P[:, :, 2]) * scale)
for i in range(len(P)):
    ax, bx, cx = px[i]; ay, by, cy = py[i]
    lo_x, hi_x = int(max(0, np.floor(min(ax, bx, cx)))), int(min(W - 1, np.ceil(max(ax, bx, cx))))
    lo_y, hi_y = int(max(0, np.floor(min(ay, by, cy)))), int(min(H - 1, np.ceil(max(ay, by, cy))))
    if hi_x < lo_x or hi_y < lo_y: continue
    gx, gy = np.meshgrid(np.arange(lo_x, hi_x + 1) + 0.5, np.arange(lo_y, hi_y + 1) + 0.5)
    den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
    if abs(den) < 1e-12: continue
    u = ((by - cy) * (gx - cx) + (cx - bx) * (gy - cy)) / den
    v = ((cy - ay) * (gx - cx) + (ax - cx) * (gy - cy)) / den
    w = 1 - u - v
    inside = (u >= -1e-6) & (v >= -1e-6) & (w >= -1e-6)
    z = (u * P[i, 0, across] + v * P[i, 1, across] + w * P[i, 2, across]) * sign
    sub = depth[lo_y:hi_y + 1, lo_x:hi_x + 1]
    win = inside & (z > sub)
    sub[win] = z[win]
    which[lo_y:hi_y + 1, lo_x:hi_x + 1][win] = i
    bary[lo_y:hi_y + 1, lo_x:hi_x + 1][win] = np.stack([u, v, w], axis=2)[win]
names = sorted(set(last.tolist()))
palette = {'nose': (90, 120, 220), 'fuselage': (90, 170, 90), 'cowl': (90, 120, 220), 'deck': (230, 150, 60), 'wings': (200, 200, 120)}
rng = np.random.default_rng(7)
colour = {k: palette.get(k, tuple(int(c) for c in rng.integers(60, 230, 3))) for k in names}
A = np.full((H, W, 3), 255, np.uint8); B = np.full((H, W, 3), 255, np.uint8)
hit = which >= 0
for k in names:
    A[hit & (last[np.maximum(which, 0)] == k)] = colour[k]
# the edges between faces: where the face changes from a pixel to the next
edge = np.zeros((H, W), bool)
edge[:, 1:] |= which[:, 1:] != which[:, :-1]; edge[1:, :] |= which[1:, :] != which[:-1, :]
A[edge & hit] = (A[edge & hit] * 0.55).astype(np.uint8)
# the paint
textures = {}
def texture(material):
    if material not in textures:
        path = None
        f = '%s/%s.mat' % (root, material)
        if os.path.exists(f):
            for line in open(f):
                if line.split()[:1] == ['diffusemap']:
                    for ext in ('.jpg', '.png', '.tga'):
                        if os.path.exists('%s/%s%s' % (root, line.split()[1], ext)): path = '%s/%s%s' % (root, line.split()[1], ext)
        for ext in ('.jpg', '.png'):
            if path is None and os.path.exists('%s/%s%s' % (root, material, ext)): path = '%s/%s%s' % (root, material, ext)
        textures[material] = np.asarray(Image.open(path).convert('RGB')) if path else None
    return textures[material]
ys, xs = np.nonzero(hit)
t = which[ys, xs]; b = bary[ys, xs]
uv = (b[:, :, None] * UV[t]).sum(axis=1)
for material in sorted(set(mat[t].tolist())):
    tex = texture(material)
    sel = mat[t] == material
    if tex is None:
        B[ys[sel], xs[sel]] = (255, 0, 255); continue
    h, w = tex.shape[:2]
    B[ys[sel], xs[sel]] = tex[np.clip(((1 - uv[sel, 1] % 1) * h).astype(int), 0, h - 1), np.clip(((uv[sel, 0] % 1) * w).astype(int), 0, w - 1)]
sheet = np.concatenate([A, np.full((H, 6, 3), 255, np.uint8), B], axis=1)
Image.fromarray(sheet).save(out)
print(out, sheet.shape, {k: int((last == k).sum()) for k in names})
