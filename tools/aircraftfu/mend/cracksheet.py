"""cracksheet.py AIRCRAFT TAG OUT.jpg MODELS...: a sheet of the places where the crack survey's probe.py saw sky through
a crack (seams/out/probe<TAG>.json and cracks<TAG>.json), a row a place and a column a models tree
(.../target/aces/models), each drawn from 0.3 m straight on against a yellow sky. As tools/thin/cracklook.py, but
drawn by the processor alone (look.py), so it may run while a game or a thinning has the GPU."""
import glob, json, os, subprocess, sys
from PIL import Image, ImageDraw
name, tag, out = sys.argv[1:4]
trees = sys.argv[4:]
O = os.path.join(os.environ.get('ACES_SCRATCH', '/tmp/aircraftfu'), 'seams', 'out')
probe, cracks = json.load(open(O + 'probe%s.json' % tag)), json.load(open(O + 'cracks%s.json' % tag))
rows = []
for row in probe[name]['rows']:
    if not row['seen']:
        continue
    crack = next(c for c in cracks[name]['parts'][row['part']] if c['at'] == row['at'])
    at = row['at']
    eye = [a + w * 0.3 for a, w in zip(at, crack['out'])]
    shots = []
    for k, models in enumerate(trees):
        parts = [p for p in sorted(glob.glob(os.path.join(models, 'aircraft', name, '*.obj'))) if not p.endswith('-gun.obj')]
        path = '%s.%d.%d.png' % (out, len(rows), k)
        env = dict(os.environ, LOOK_SKY='yellow', PERSP_SIZE='480x360',
                   ACES_DATA_SCRIPTS=os.path.join(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'), 'tools', 'aircraftfu', 'convert'))
        subprocess.run([sys.executable, '-I', '-B', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'look.py'), path] +
                       ['%.4f' % x for x in eye + at] + ['40'] + parts, env=env, capture_output=True)
        shots.append(path)
    rows.append((shots, '%d: %s %s %.2f mm at %.2f %.2f %.2f' % (len(rows), row['part'][:-4], row['material'], row['width'] * 1e3, *at)))
    print(rows[-1][1], flush=True)
sheet = Image.new('RGB', (len(trees) * 484, len(rows) * 364), 'white')
for i, (shots, label) in enumerate(rows):
    for k, path in enumerate(shots):
        if os.path.exists(path):
            sheet.paste(Image.open(path).convert('RGB').resize((480, 360)), (k * 484, i * 364))
    ImageDraw.Draw(sheet).text((6, i * 364 + 4), label, fill=(255, 0, 0))
sheet.save(out, quality=88)
print(out, sheet.size)
