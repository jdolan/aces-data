"""Writes a rotated copy of an AC3D model, as FlightGear's <offsets> rotate a sub-model, so that
ac2obj.py, which only translates, can place it. Each object's loc is baked into its vertices.

Usage: acturn.py IN.ac OUT.ac [--only REGEX] [--heading DEG] [--pitch DEG] [--roll DEG] [--about X,Y,Z]
Angles and the point turned about are in FlightGear's model frame (x aft, y right, z up, metres).
--only keeps the objects whose path matches, with everything beneath them. Textures are made
absolute, so the copy may live anywhere.
"""
import argparse, importlib.util, math, os, re

spec = importlib.util.spec_from_file_location('ac2obj', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'scripts', 'aces', 'ac2obj.py'))
ac2obj = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ac2obj)

ap = argparse.ArgumentParser()
ap.add_argument('src'); ap.add_argument('dst')
ap.add_argument('--only'); ap.add_argument('--heading', type=float, default=0.0)
ap.add_argument('--pitch', type=float, default=0.0); ap.add_argument('--about', default='0,0,0')
ap.add_argument('--roll', type=float, default=0.0)
args = ap.parse_args()

about = tuple(float(x) for x in args.about.split(','))
h, p, r = math.radians(args.heading), math.radians(args.pitch), math.radians(args.roll)


def turn(v):
    """An AC3D point (x aft, y up, z left), turned in FlightGear's frame (x aft, y right, z up)."""
    x, y, z = v[0] - about[0], -v[2] - about[1], v[1] - about[2]
    # roll about x, then pitch about y (right-handed), then heading about z
    y, z = y * math.cos(r) - z * math.sin(r), y * math.sin(r) + z * math.cos(r)
    x, z = x * math.cos(p) + z * math.sin(p), -x * math.sin(p) + z * math.cos(p)
    x, y = x * math.cos(h) - y * math.sin(h), x * math.sin(h) + y * math.cos(h)
    x, y, z = x + about[0], y + about[1], z + about[2]
    return x, z, -y


lines = open(args.src, encoding='latin-1').read().split('\n')
header = [l for l in lines[1:] if l.startswith('MATERIAL')]
materials, world = ac2obj.read_ac(args.src, 'world')
base = os.path.dirname(os.path.abspath(args.src))
only = re.compile(args.only) if args.only else None
out = ['AC3Db'] + header


def keep(o):
    return only is None or only.search(o.path) or any(keep(k) for k in o.kids)


def write(o, offset, inside):
    m = ac2obj.compose(offset, o)
    inside = inside or only is None or bool(only.search(o.path))
    kids = [k for k in o.kids if inside or keep(k)]
    out.append('OBJECT %s' % o.kind)
    out.append('name "%s"' % o.name.split('#')[0])
    if inside and o.texture:
        out.append('texture "%s"' % os.path.normpath(os.path.join(base, o.texture)))
        out.append('texrep %r %r' % o.texrep)
        out.append('texoff %r %r' % o.texoff)
    out.append('crease %r' % o.crease)
    if inside and o.verts:
        out.append('numvert %d' % len(o.verts))
        out.extend('%.6f %.6f %.6f' % turn(ac2obj.apply(m, v)) for v in o.verts)
        out.append('numsurf %d' % len(o.surfs))
        for flags, mat, refs in o.surfs:
            out.extend(['SURF 0x%x' % flags, 'mat %d' % mat, 'refs %d' % len(refs)])
            out.extend('%d %r %r' % r for r in refs)
    out.append('kids %d' % len(kids))
    for k in kids:
        write(k, m, inside)


write(world, (0.0, 0.0, 0.0), False)
open(args.dst, 'w', encoding='latin-1').write('\n'.join(out) + '\n')
print('wrote', args.dst)
