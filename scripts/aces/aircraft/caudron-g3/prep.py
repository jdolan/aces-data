"""Working copies of the Caudron G.3's AC3D files for ac2obj.py, in $C/work/Models:

- g3.ac with its "Tissus" material, the wings' and tail's fabric, opaque: it is translucent by
  0.01, which ac2obj.py would leave out with the glass.
- alt.ac, asi.ac and tach.ac turned about their vertical axes by their <offsets>' heading in
  panel.xml (20, -20 and -90 degrees), which ac2obj.py's --add cannot do. FlightGear's heading here
  turns +x (aft) toward +y (right): it toes the two dials in and faces the tachometer inboard.

Usage: prep.py SRC_MODELS_DIR WORK_MODELS_DIR
"""
import math, os, re, shutil, sys

src, dst = sys.argv[1], sys.argv[2]


def copy(rel):
    os.makedirs(os.path.dirname(os.path.join(dst, rel)), exist_ok=True)
    shutil.copyfile(os.path.join(src, rel), os.path.join(dst, rel))


text = open(os.path.join(src, 'g3.ac'), encoding='latin-1').read()
text, n = re.subn(r'^(MATERIAL "Tissus" .* trans) 0\.01$', r'\1 0', text, flags=re.M)
if n != 1:
    sys.exit('prep: expected one Tissus material, found %d' % n)
os.makedirs(dst, exist_ok=True)
open(os.path.join(dst, 'g3.ac'), 'w', encoding='latin-1').write(text)
copy('texture.png')


def turn(rel, heading):
    """Bakes each object's loc, composed with its parents', into its vertices, turned by heading
    about AC3D's y (up), and writes the object with no loc."""
    t = math.radians(heading)
    c, s = math.cos(t), math.sin(t)
    lines = open(os.path.join(src, rel), encoding='latin-1').read().split('\n')
    out = []

    def read_object(i, parent):
        out.append(lines[i])                                # OBJECT
        i += 1
        loc = (0.0, 0.0, 0.0)
        while True:
            line = lines[i]
            if line.startswith('loc '):
                loc = tuple(float(x) for x in line.split()[1:4])
                i += 1
            elif line.startswith('rot '):
                sys.exit('prep: %s has a rot' % rel)
            elif line.startswith('numvert'):
                base = tuple(parent[k] + loc[k] for k in range(3))
                n = int(line.split()[1])
                out.append(line)
                for k in range(n):
                    x, y, z = (float(v) for v in lines[i + 1 + k].split()[:3])
                    x, y, z = x + base[0], y + base[1], z + base[2]
                    out.append('%.6f %.6f %.6f' % (x * c + z * s, y, -x * s + z * c))
                i += 1 + n
            elif line.startswith('kids'):
                out.append(line)
                base = tuple(parent[k] + loc[k] for k in range(3))
                i += 1
                for _ in range(int(line.split()[1])):
                    i = read_object(i, base)
                return i
            else:
                out.append(line)
                i += 1

    i = 0
    while not lines[i].startswith('OBJECT'):
        out.append(lines[i])
        i += 1
    i = read_object(i, (0.0, 0.0, 0.0))
    out += lines[i:]
    os.makedirs(os.path.dirname(os.path.join(dst, rel)), exist_ok=True)
    open(os.path.join(dst, rel), 'w', encoding='latin-1').write('\n'.join(out))
    for png in sorted(set(re.findall(r'^texture "([^"]+)"', '\n'.join(lines), flags=re.M))):
        copy(os.path.join(os.path.dirname(rel), png))


for name, heading in (('alt', 20), ('asi', -20), ('tach', -90)):
    turn('Interior/Panel/Instruments/%s/%s.ac' % (name, name), heading)
print('prepared', dst)
