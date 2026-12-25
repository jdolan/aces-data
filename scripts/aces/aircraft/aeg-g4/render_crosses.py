"""render_crosses.py FOLDER TAG [VIEW...]: draws the AEG's skinned faces, with FOLDER's <skin>.jpg, as the game would
(bilinear, nearest to the eye in front), to look at the crosses' arm ends without the game. It writes r_TAG_VIEW.png in
the current directory, for the views named, or all of VIEWS."""
import sys, glob, os
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import crosses as c
folder, tag = sys.argv[1], sys.argv[2]
paths = sorted(glob.glob(os.path.join(c.MODEL, '*.obj')))

def bilinear(tex, u, v):
    S = tex.shape[0]
    x, y = np.clip(u * S - 0.5, 0, S - 1.001), np.clip((1 - v) * S - 0.5, 0, S - 1.001)
    x0, y0 = x.astype(int), y.astype(int); fx, fy = (x - x0)[:, None], (y - y0)[:, None]
    return (tex[y0, x0] * (1 - fx) * (1 - fy) + tex[y0, x0 + 1] * fx * (1 - fy) + tex[y0 + 1, x0] * (1 - fx) * fy + tex[y0 + 1, x0 + 1] * fx * fy)

def render(skin, eye, upv, centre, half, n=800):
    """eye: the direction from the model toward the viewer."""
    tex = np.array(Image.open('%s/%s.jpg' % (folder, skin)).convert('RGB')).astype(float)
    eye = np.array(eye, float); eye /= np.linalg.norm(eye)
    right = np.cross(upv, eye); right /= np.linalg.norm(right); up = np.cross(eye, right)
    out = np.zeros((n, n, 3)); out[:] = (255, 0, 255); zb = np.full((n, n), -1e9)
    centre = np.array(centre, float)
    for path in paths:
        for p, uv in c.faces_of(path, skin):
            q = p - centre
            if np.abs(q).min(0).max() > 2 * half:
                continue
            x = (q @ right / half * 0.5 + 0.5) * n - 0.5; y = (0.5 - q @ up / half * 0.5) * n - 0.5; z = q @ eye
            for k in range(1, len(p) - 1):
                i = [0, k, k + 1]
                xs, ys = x[i], y[i]
                x0, x1, y0, y1 = max(int(np.floor(xs.min())), 0), min(int(np.ceil(xs.max())), n - 1), max(int(np.floor(ys.min())), 0), min(int(np.ceil(ys.max())), n - 1)
                if x0 > x1 or y0 > y1: continue
                gx, gy = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
                det = (ys[1] - ys[2]) * (xs[0] - xs[2]) + (xs[2] - xs[1]) * (ys[0] - ys[2])
                if abs(det) < 1e-9: continue
                a = ((ys[1] - ys[2]) * (gx - xs[2]) + (xs[2] - xs[1]) * (gy - ys[2])) / det
                b = ((ys[2] - ys[0]) * (gx - xs[2]) + (xs[0] - xs[2]) * (gy - ys[2])) / det
                w = 1 - a - b
                zz = a * z[i[0]] + b * z[i[1]] + w * z[i[2]]
                ok = (a >= 0) & (b >= 0) & (w >= 0) & (zz > zb[gy, gx])
                if not ok.any(): continue
                uu = a[ok] * uv[i[0], 0] + b[ok] * uv[i[1], 0] + w[ok] * uv[i[2], 0]
                vv = a[ok] * uv[i[0], 1] + b[ok] * uv[i[1], 1] + w[ok] * uv[i[2], 1]
                out[gy[ok], gx[ok]] = bilinear(tex, uu, vv); zb[gy[ok], gx[ok]] = zz[ok]
    return Image.fromarray(out.round().astype(np.uint8))

VIEWS = {
    'fus_top':   ('fuselage', (0.2, 0.6, 1), (0, 1, 0), (-0.715, 0.10, 0.48), 0.16),     # the upright's top end, left side, from above
    'fus_topR':  ('fuselage', (0.2, 0.6, -1), (0, 1, 0), (-0.715, 0.10, -0.48), 0.16),
    'fus_belly': ('fuselage', (-0.3, -0.8, 1), (0, 1, 0), (-0.715, -0.78, 0.48), 0.22),  # the bottom end, left side, from below
    'fus_bellyR': ('fuselage', (-0.3, -0.8, -1), (0, 1, 0), (-0.715, -0.78, -0.48), 0.22),
    'fus_fore':  ('fuselage', (0.3, 0.2, 1), (0, 1, 0), (-0.26, -0.335, 0.56), 0.14),
    'fus_aft':   ('fuselage', (-0.3, 0.2, 1), (0, 1, 0), (-1.17, -0.335, 0.5), 0.14),
    'wing_fwdL': ('wings', (0, 1, 0), (1, 0, 0), (2.78, 1.7, 5.5), 0.22),                # upper wing crosses' forward ends
    'wing_fwdR': ('wings', (0, 1, 0), (1, 0, 0), (2.78, 1.7, -5.5), 0.22),
    'wing_aftL': ('wings', (0, 1, 0), (1, 0, 0), (1.11, 1.7, 5.5), 0.22),
    'wing_outL': ('wings', (0, 1, 0), (1, 0, 0), (1.945, 1.8, 6.33), 0.22),
    'wing_inL':  ('wings', (0, 1, 0), (1, 0, 0), (1.945, 1.8, 4.67), 0.22),
    'wing_all':  ('wings', (0, 1, 0), (1, 0, 0), (1.945, 1.8, 5.5), 1.0),
    'low_all':   ('wings', (0, -1, 0), (1, 0, 0), (1.945, -0.6, 5.5), 1.0),
    'fus_all':   ('fuselage', (0, 0, 1), (0, 1, 0), (-0.715, -0.335, 0.5), 0.6),
    'fus_allR':  ('fuselage', (0, 0, -1), (0, 1, 0), (-0.715, -0.335, -0.5), 0.6),
    'fus_below': ('fuselage', (0.9, -0.45, 1), (0, 1, 0), (-0.715, -0.45, 0.5), 0.6),
    'fus_belowR': ('fuselage', (0.9, -0.45, -1), (0, 1, 0), (-0.715, -0.45, -0.5), 0.6),
    'iv':        ('fuselage', (0, 0, 1), (0, 1, 0), (1.12, -0.28, 0.7), 0.5),
}
for name in (sys.argv[3:] or VIEWS):
    render(*VIEWS[name]).save('r_%s_%s.png' % (tag, name))
