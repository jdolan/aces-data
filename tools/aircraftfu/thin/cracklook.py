"""cracklook.py AIRCRAFT TAG MODELS OUT.jpg [DISTANCE]: a sheet of the places where probe.py saw sky through a crack
(out/probe<TAG>.json, out/cracks<TAG>.json), each drawn in the aircraft's paint from DISTANCE metres (0.3) straight
on, against a yellow sky, by tools/hinge/aim.py. MODELS is .../target/aces/models."""
import glob, json, os, subprocess, sys
from PIL import Image, ImageDraw
name, tag, models, out = sys.argv[1:5]
distance = float(sys.argv[5]) if len(sys.argv) > 5 else 0.3
O = os.path.join(os.environ.get('ACES_SCRATCH', '/tmp/aircraftfu'), 'seams', 'out')
W = os.path.join(os.environ.get('ACES_SCRATCH', '/tmp/aircraftfu'), 'batch1', 'cracks')
probe, cracks = json.load(open(O + 'probe%s.json' % tag)), json.load(open(O + 'cracks%s.json' % tag))
parts = [p for p in sorted(glob.glob(os.path.join(models, 'aircraft', name, '*.obj'))) if not p.endswith('-gun.obj')]
shots = []
for row in probe[name]['rows']:
    if not row['seen']:
        continue
    crack = next(c for c in cracks[name]['parts'][row['part']] if c['at'] == row['at'])
    at, way = row['at'], crack['out']
    eye = [a + w * distance for a, w in zip(at, way)]
    path = W + '%s-%d.png' % (name, len(shots))
    env = dict(os.environ, LOOK_SKY='yellow', PERSP_SIZE='640x480')
    subprocess.run([sys.executable, '-I', '-B', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'hinge', 'aim.py'), path] +
                   ['%.4f' % x for x in eye + at] + ['40'] + parts, env=env, capture_output=True)
    shots.append((path, '%s %s %.2f mm at %.2f %.2f %.2f' % (row['part'][:-4], row['material'], row['width'] * 1e3, *at)))
cols = 4
sheet = Image.new('RGB', (cols * 480, ((len(shots) + cols - 1) // cols) * 360), 'white')
for i, (path, label) in enumerate(shots):
    if os.path.exists(path):
        sheet.paste(Image.open(path).convert('RGB').resize((480, 360)), ((i % cols) * 480, (i // cols) * 360))
    ImageDraw.Draw(sheet).text(((i % cols) * 480 + 6, (i // cols) * 360 + 4), '%d: %s' % (i, label), fill=(255, 0, 0))
sheet.save(out, quality=88)
print(len(shots), 'places:', out)
