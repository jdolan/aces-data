"""Converts an aircraft's propeller disc (FlightGear's translucent blur, drawn above a few hundred
rpm in place of the blades) to an OBJ about the same hub as its propeller.obj, with an alpha-blended
material (surface "blend_100": the texture's alpha).

It reads the same AC3D files, placed by the same --add offsets, as the aircraft's ac2obj.py
conversion, from copies in which the disc's materials are made opaque (ac2obj.py leaves out
transparent surfaces) and texture paths are absolute; their transparency is multiplied into the
texture's alpha instead. A texture shared with other parts (an atlas) is cropped to the disc's UVs.
A one-sided disc is made two-sided.

Usage: disc.py --out DIR --name NAME --obj FILE.obj --material MAT --disc REGEX --hub X,Y,Z
               [--alpha-from-luminance] MODEL.ac [--add FILE.ac@X,Y,Z ...]
  NAME is the aircraft's directory (materials are aircraft/NAME/MAT); --hub is as ac2obj.py's.
"""
import argparse, collections, importlib.util, os, re, shutil, subprocess, sys, tempfile
import numpy as np
from PIL import Image

AC2OBJ = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ac2obj.py')
PYTHON = os.environ.get('PYTHON', sys.executable)

spec = importlib.util.spec_from_file_location('ac2obj', AC2OBJ)
ac2obj = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ac2obj)

MAT = """{
	diffusemap aircraft/%s/%s
	roughness 0
	specularity 0.163265
	surface "blend_100"
}
"""


def fail(msg):
    sys.exit('disc: ' + msg)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True)
    ap.add_argument('--name', required=True)
    ap.add_argument('--obj', required=True)
    ap.add_argument('--material', required=True)
    ap.add_argument('--disc', required=True)
    ap.add_argument('--hub', required=True)
    ap.add_argument('--alpha-from-luminance', action='store_true')
    ap.add_argument('model')
    ap.add_argument('--add', action='append', default=[])
    args = ap.parse_args()
    disc = re.compile(args.disc)

    sources = [(os.path.abspath(args.model), '')]
    for add in args.add:
        f, _, at = add.partition('@')
        sources.append((os.path.abspath(f), at))

    with tempfile.TemporaryDirectory() as tmp:
        # Copies: the disc's materials opaque, their transparency noted; textures absolute.
        stems, copies, trans = set(), [], {}
        for k, (path, at) in enumerate(sources):
            stem = os.path.splitext(os.path.basename(path))[0]
            n, base = 2, stem
            while stem in stems:
                stem, n = '%s#%d' % (base, n), n + 1
            stems.add(stem)
            materials, world = ac2obj.read_ac(path, stem)
            used = set()
            for o in ac2obj.walk(world):
                if disc.search(o.path):
                    for x in ac2obj.walk(o):
                        used |= {mat for flags, mat, refs in x.surfs}
            for m in used:
                trans[(stem, m)] = materials[m][2]
            lines = open(path, encoding='latin-1').read().split('\n')
            out, mi = [], 0
            for line in lines:
                if line.startswith('MATERIAL'):
                    if mi in used:
                        line = re.sub(r'\btrans\s+[-0-9.eE]+', 'trans 0', line)
                    mi += 1
                elif line.startswith('texture '):
                    t = line.split(None, 1)[1].strip().strip('"')
                    line = 'texture "%s"' % os.path.normpath(os.path.join(os.path.dirname(path), t))
                out.append(line)
            d = os.path.join(tmp, 'src%d' % k)
            os.makedirs(d)
            copy = os.path.join(d, os.path.basename(path))
            open(copy, 'w', encoding='latin-1').write('\n'.join(out))
            copies.append((copy, at))
        if not trans:
            fail('no object matches --disc %s' % args.disc)
        factors = sorted(set(1.0 - t for t in trans.values()))
        if len(factors) > 1:
            fail('the disc has materials of different transparency: %s' % factors)
        factor = factors[0]

        cmd = [PYTHON, '-I', AC2OBJ, copies[0][0], os.path.join(tmp, 'out'), args.name,
               '--propeller', args.disc, '--hub=' + args.hub]
        for copy, at in copies[1:]:
            cmd += ['--add', '%s@%s' % (copy, at)]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode != 0:
            fail('ac2obj.py failed: %s%s' % (r.stdout[-1500:], r.stderr[-1500:]))
        prop = os.path.join(tmp, 'out', 'propeller.obj')
        if not os.path.exists(prop):
            fail('ac2obj.py wrote no propeller.obj')

        # The disc's triangles.
        v, vt, vn, faces, mats, cur = [], [], [], [], [], None
        for line in open(prop):
            if line.startswith('v '):
                v.append(line[2:].strip())
            elif line.startswith('vt '):
                vt.append([float(x) for x in line.split()[1:3]])
            elif line.startswith('vn '):
                vn.append([float(x) for x in line.split()[1:4]])
            elif line.startswith('usemtl '):
                cur = line.split()[1].rsplit('/', 1)[-1]
            elif line.startswith('f '):
                faces.append([tuple(int(i) - 1 for i in tok.split('/')) for tok in line.split()[1:]])
                mats.append(cur)
        if len(set(mats)) != 1:
            fail('the disc uses more than one texture: %s' % sorted(set(mats)))
        texname = mats[0]
        if texname == 'palette':
            fail('the disc is untextured')
        vt = np.array(vt)

        # Two-sided: every face needs its reverse.
        winding = set(tuple(a for a, b, c in f) for f in faces)
        added = 0
        for f in list(faces):
            pos = tuple(a for a, b, c in f)
            rev = (pos[0], pos[2], pos[1])
            if not any(r in winding for r in (rev, rev[1:] + rev[:1], rev[2:] + rev[:2])):
                n = len(vn)
                for a, b, c in (f[0], f[2], f[1]):
                    vn.append([-x for x in vn[c]])
                faces.append([(f[0][0], f[0][1], n), (f[2][0], f[2][1], n + 1), (f[1][0], f[1][1], n + 2)])
                added += 1

        # The texture: alpha times the disc's opacity; cropped to the disc's UVs if they use little of it.
        img = Image.open(os.path.join(tmp, 'out', texname + '.png'))
        img.load()
        rgba = np.array(img.convert('RGBA')).astype(np.float64)
        has_alpha = 'A' in img.getbands() and rgba[..., 3].min() < 255
        if not has_alpha:
            if args.alpha_from_luminance:
                rgba[..., 3] = rgba[..., :3].mean(axis=2)
            elif factor >= 1.0:
                fail('the disc\'s texture %s has no alpha and its material is opaque: pass '
                     '--alpha-from-luminance, or decide otherwise' % texname)
        rgba[..., 3] *= factor
        h, w = rgba.shape[:2]
        used_vt = sorted(set(b for f in faces for a, b, c in f))
        uv = vt[used_vt]
        if uv.min() < -1e-4 or uv.max() > 1 + 1e-4:
            fail('the disc\'s UVs leave the texture: %s %s' % (uv.min(axis=0), uv.max(axis=0)))
        x0 = max(0, int(np.floor(uv[:, 0].min() * w)) - 2)
        x1 = min(w, int(np.ceil(uv[:, 0].max() * w)) + 2)
        y0 = max(0, int(np.floor((1 - uv[:, 1].max()) * h)) - 2)
        y1 = min(h, int(np.ceil((1 - uv[:, 1].min()) * h)) + 2)
        cropped = (x1 - x0) * (y1 - y0) < 0.5 * w * h
        if cropped:
            rgba = rgba[y0:y1, x0:x1]
            vt[:, 0] = (vt[:, 0] * w - x0) / (x1 - x0)
            vt[:, 1] = 1 - ((1 - vt[:, 1]) * h - y0) / (y1 - y0)
        os.makedirs(args.out, exist_ok=True)
        Image.fromarray(np.clip(np.round(rgba), 0, 255).astype(np.uint8), 'RGBA').save(
            os.path.join(args.out, args.material + '.png'), optimize=True)
        open(os.path.join(args.out, args.material + '.mat'), 'w').write(MAT % (args.name, args.material))
        Image.new('L', (8, 8), 0).save(os.path.join(args.out, args.material + '_spec.jpg'), quality=95)  # no highlight: black

        out = ['# %s: the propeller disc of %s, about the same hub as its propeller, by disc.py over '
               'tools/aircraftfu/convert/ac2obj.py' % (args.obj, args.name)]
        out += ['v ' + x for x in v]
        out += ['vt %.5f %.5f' % tuple(x) for x in vt]
        out += ['vn %.5f %.5f %.5f' % tuple(x) for x in vn]
        out.append('usemtl aircraft/%s/%s' % (args.name, args.material))
        out += ['f ' + ' '.join('%d/%d/%d' % (a + 1, b + 1, c + 1) for a, b, c in f) for f in faces]
        open(os.path.join(args.out, args.obj), 'w').write('\n'.join(out) + '\n')

        pts = np.array([[float(x) for x in p.split()] for p in v])
        print('%s: %d triangles (%d added for two sides), texture %s %dx%d%s, opacity x%.2f, '
              'extent about the hub (game x y z) min %s max %s' % (
                  args.obj, len(faces), added, texname, rgba.shape[1], rgba.shape[0],
                  ' (cropped from %dx%d)' % (w, h) if cropped else '', factor,
                  np.round(pts[:, [0, 2, 1]].min(axis=0), 3), np.round(pts[:, [0, 2, 1]].max(axis=0), 3)))


main()
