"""look.py OUT.png EX EY EZ TX TY TZ HFOV PART.obj ...: the parts drawn from an eye toward a target, as
tools/hinge/aim.py draws them (OBJ axes: nose, up, left), but by the processor alone: it uses no GPU, so it may run
while a game is up. Each triangle is drawn as points a fraction of a pixel apart, the nearest point at each pixel
kept; faces that look away from the eye are left out, as the game leaves them, but a two-sided material's.
PERSP_SIZE=WxH is the picture's size; LOOK_SKY=yellow paints the sky yellow. It prints the count of sky pixels."""
import math, os, re, sys
import numpy as np
from PIL import Image

sys.path.insert(0, os.environ.get('ACES_DATA_SCRIPTS', os.path.join(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'), 'tools', 'aircraftfu', 'convert')))
import acthin

out = sys.argv[1]
eye = np.array([float(a) for a in sys.argv[2:5]])
target = np.array([float(a) for a in sys.argv[5:8]])
hfov = math.radians(float(sys.argv[8]))
WIDE, HIGH = (int(a) for a in os.environ.get('PERSP_SIZE', '1600x900').split('x'))
DENSE = 5.0             # points a pixel
NEAR = 0.05
d = (target - eye) / np.linalg.norm(target - eye)
side = np.cross(d, (0, 1, 0)); side /= np.linalg.norm(side)
up = np.cross(side, d)
focal = WIDE / 2 / math.tan(hfov / 2)
light = -d * 0.55 + up * 0.6 + side * 0.6
light /= np.linalg.norm(light)
sky = (255, 242, 76) if os.environ.get('LOOK_SKY') == 'yellow' else (143, 168, 204)
GAIN = float(os.environ.get('LOOK_GAIN', '1'))  # a night bomber's paint is too dark to see wires against

first = os.path.abspath(next(a for a in sys.argv[9:] if a.endswith('.obj')))
if '/models/' in first:
    acthin.MODELS = first[:first.index('/models/') + len('/models')]


def picture(name):
    """A material's picture, by its .mat, as an array, or None."""
    path = os.path.join(acthin.MODELS, name + '.mat')
    text = open(path).read() if os.path.exists(path) else ''
    found = re.search(r'^\s*diffusemap\s+(\S+)', text, re.M)
    base = found[1] if found else name
    file = next((os.path.join(acthin.MODELS, base + e) for e in ('.jpg', '.png', '.tga')
                 if os.path.exists(os.path.join(acthin.MODELS, base + e))), None)
    if not file:
        return None
    image = Image.open(file).convert('RGB')
    image.thumbnail((1024, 1024))
    return np.asarray(image)


depth = np.full(WIDE * HIGH, np.inf, np.float32)
colour = np.tile(np.array(sky, np.uint8), (WIDE * HIGH, 1))
rng = np.random.default_rng(1917)
pictures = {}
drawn = 0
for path in sys.argv[9:]:
    mesh = acthin.Mesh(path)
    casts, both = acthin.materials(mesh)
    P = mesh.v[mesh.f[:, :, 0]]
    z = (P - eye) @ d
    normal = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    area = np.linalg.norm(normal, axis=1) / 2
    faces = (np.einsum('ij,ij->i', normal, P[:, 0] - eye) < 0) | both
    x, y = (P - eye) @ side, (P - eye) @ up
    zz = np.maximum(z, NEAR)
    px, py = focal * x / zz, focal * y / zz
    seen = casts & faces & (z.max(axis=1) > NEAR) & (px.max(axis=1) > -WIDE / 2) & (px.min(axis=1) < WIDE / 2) \
        & (py.max(axis=1) > -HIGH / 2) & (py.min(axis=1) < HIGH / 2) & (area > 0)
    for g in range(len(mesh.groups)):
        which = np.nonzero(seen & (mesh.group == g))[0]
        if not len(which):
            continue
        name = mesh.material(g)
        if name not in pictures:
            pictures[name] = picture(name)
        image = pictures[name]
        drawn += len(which)
        # each triangle's points: by its size on the screen, at its nearest corner
        count = np.minimum(np.ceil(DENSE * area[which] * (focal / np.maximum(z[which].min(axis=1), NEAR)) ** 2), 3e6).astype(int) + 3
        starts = np.unique(np.searchsorted(np.cumsum(count), np.arange(0, count.sum(), 4000000)))
        for a, b in zip(starts, list(starts[1:]) + [len(which)]):
            if True:
                ww, cc = which[a:b], count[a:b]
                tri = np.repeat(ww, cc)
                u, v = rng.random(len(tri), dtype=np.float32), rng.random(len(tri), dtype=np.float32)
                over = u + v > 1
                u[over], v[over] = 1 - u[over], 1 - v[over]
                bary = np.stack([1 - u - v, u, v], axis=1)
                f = mesh.f[tri]
                p = np.einsum('ij,ijk->ik', bary, mesh.v[f[:, :, 0]])
                rel = p - eye
                pz = rel @ d
                ok = pz > NEAR
                sx = np.floor(WIDE / 2 + focal * (rel @ side) / np.where(ok, pz, 1)).astype(int)
                sy = np.floor(HIGH / 2 - focal * (rel @ up) / np.where(ok, pz, 1)).astype(int)
                ok &= (sx >= 0) & (sx < WIDE) & (sy >= 0) & (sy < HIGH)
                index = sy[ok] * WIDE + sx[ok]
                pz = pz[ok].astype(np.float32)
                nearer = pz < depth[index]
                index, pz = index[nearer], pz[nearer]
                keep = np.nonzero(ok)[0][nearer]
                n = np.einsum('ij,ijk->ik', bary[keep], mesh.vn[f[keep][:, :, 2]])
                n /= np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]
                lit = n @ light
                lit = np.where(np.einsum('ij,ij->i', n, rel[keep]) > 0, -lit, lit)        # a two-sided face's back
                shade = (0.45 + 0.55 * np.clip(lit, 0, 1)) * np.einsum('ij,ij->i', bary[keep], mesh.grey[f[keep][:, :, 3]])
                if image is not None:
                    uv = np.einsum('ij,ijk->ik', bary[keep], mesh.vt[f[keep][:, :, 1]])
                    tx = np.floor((uv[:, 0] % 1) * image.shape[1]).astype(int) % image.shape[1]
                    ty = np.floor(((1 - uv[:, 1]) % 1) * image.shape[0]).astype(int) % image.shape[0]
                    rgb = image[ty, tx].astype(np.float32)
                else:
                    rgb = np.full((len(keep), 3), 128, np.float32)
                rgb = np.clip(rgb * shade[:, None] * 1.5 * GAIN, 0, 255).astype(np.uint8)
                order = np.argsort(-pz, kind='stable')                                    # the nearest is written last
                depth[index[order]] = pz[order]
                colour[index[order]] = rgb[order]

Image.fromarray(colour.reshape(HIGH, WIDE, 3)).save(out)
print('%s: %d triangles drawn; %d pixels of sky' % (out, drawn, int(np.isinf(depth).sum())))
