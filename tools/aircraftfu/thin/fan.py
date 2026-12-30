"""fan.py AIRCRAFT OUT_DIR TX TY TZ AX AY AZ [DISTANCE] [FOV] [SPREAD] [STEP]: looks at a place (OBJ axes: nose, up,
left) from a fan of eyes DISTANCE metres (2) off it, about the direction AX AY AZ, SPREAD degrees (60) each way by
STEP (15), with main's models and the thinned ones (env AFTER), and says from which eyes the two differ, and by how
many pixels, and how many of them are sky in the thinned alone. Writes OUT_DIR/fan.jpg, the worst six, main left."""
import glob, math, os, subprocess, sys
import numpy as np
from PIL import Image
name, out = sys.argv[1:3]
t, a = np.array([float(x) for x in sys.argv[3:6]]), np.array([float(x) for x in sys.argv[6:9]])
distance, fov, spread, step = (float(sys.argv[i]) if len(sys.argv) > i else d for i, d in ((9, 2.0), (10, 12.0), (11, 60.0), (12, 15.0)))
trees = {'main': os.path.join(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'), 'target', 'aces', 'models'),
         'thin': os.environ.get('AFTER', os.path.join(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'), 'target', 'aces', 'models'))}
a = a / np.linalg.norm(a)
up = np.array([0.0, 1.0, 0.0]) if abs(a[1]) < 0.9 else np.array([1.0, 0.0, 0.0])
u = np.cross(up, a); u /= np.linalg.norm(u)
v = np.cross(a, u)
os.makedirs(out, exist_ok=True)
rows, n = [], int(spread // step)
for i in range(-n, n + 1):
    for j in range(-n, n + 1):
        yaw, pitch = math.radians(i * step), math.radians(j * step)
        way = a * math.cos(yaw) * math.cos(pitch) + u * math.sin(yaw) * math.cos(pitch) + v * math.sin(pitch)
        eye = t + way * distance
        shots = {}
        for which, models in trees.items():
            parts = [p for p in sorted(glob.glob(os.path.join(models, 'aircraft', name, '*.obj'))) if not p.endswith('-gun.obj')]
            path = os.path.join(out, '%s_%d_%d.png' % (which, i, j))
            subprocess.run([sys.executable, '-I', '-B', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'hinge', 'aim.py'), path] +
                           ['%.4f' % x for x in list(eye) + list(t)] + ['%g' % fov] + parts,
                           env=dict(os.environ, LOOK_SKY='yellow', PERSP_SIZE='640x480'), capture_output=True)
            shots[which] = np.asarray(Image.open(path).convert('RGB')).astype(int)
        differ = (np.abs(shots['main'] - shots['thin']).max(axis=2) > 48)
        sky = [(s[..., 0] > 200) & (s[..., 1] > 200) & (s[..., 2] < 140) for s in (shots['main'], shots['thin'])]
        rows.append((int(differ.sum()), int((sky[1] & ~sky[0]).sum()), i, j, eye))
rows.sort(key=lambda r: (-r[1], -r[0]))
print('%d eyes; %d with any pixel that differs, %d with new sky' % (len(rows), sum(r[0] > 0 for r in rows), sum(r[1] > 0 for r in rows)))
for differ, sky, i, j, eye in rows[:12]:
    if differ:
        print('  yaw %4d pitch %4d  eye %6.3f %6.3f %6.3f: %5d differ, %5d new sky' % (i * step, j * step, *eye, differ, sky))
worst = [r for r in rows[:6] if r[0]]
if worst:
    sheet = Image.new('RGB', (1286, 480 * len(worst)), (255, 0, 255))
    for r, (_, _, i, j, _) in enumerate(worst):
        for c, which in enumerate(trees):
            sheet.paste(Image.open(os.path.join(out, '%s_%d_%d.png' % (which, i, j))).convert('RGB'), (c * 646, r * 480))
    sheet.save(os.path.join(out, 'fan.jpg'), quality=90)
