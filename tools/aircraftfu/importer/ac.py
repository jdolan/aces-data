"""The AC3D importer (FlightGear's models): reads with scripts/aces/ac2obj.py, converts with it. Its pieces are the file's objects."""
import os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.normpath(os.path.join(HERE, '..', '..', '..', 'scripts', 'aces'))
sys.path.insert(0, SCRIPTS)
EXTENSIONS = ('.ac',)


def _modules():
    import ac2obj
    return ac2obj


def pieces(path, settings):
    """Every object of the file with triangles: its path, its triangles, its bounds in game axes about the file's origin."""
    from importer import Piece
    a = _modules()
    out = []
    materials, world = a.read_ac(path, os.path.splitext(os.path.basename(path))[0])

    def visit(o, parent):
        m = a.compose(parent, o)
        pts = [a.ac_to_game(a.apply(m, v)) for v in o.verts]
        n = sum(len(r) - 2 for f, mat, r in o.surfs if not f & 0xF)
        if n and pts:
            lo = tuple(min(p[k] for p in pts) for k in range(3))
            hi = tuple(max(p[k] for p in pts) for k in range(3))
            out.append(Piece(o.name, o.path, n, lo, hi, o.texture))
        for kid in o.kids:
            visit(kid, m)
    visit(world, (0.0, 0.0, 0.0))
    return out


def animations(path, settings):
    """FlightGear's rotate animations of the elevator, ailerons and rudder, from the model's XML beside the .ac, and its spin animation."""
    from importer import Animation
    xml = settings.get('xml')
    if not xml:
        found = [f for f in os.listdir(os.path.dirname(path)) if f.lower().endswith('-model.xml') or f.lower() == 'model.xml']
        xml = os.path.join(os.path.dirname(path), found[0]) if found else None
    if not xml or not os.path.exists(xml):
        return []
    import acparts
    out = []
    for an in acparts.read_animations(xml):
        fg = lambda v: None if v is None else (-v[0], -v[1], v[2])       # FlightGear's x aft, y right, z up to ours
        out.append(Animation(an.driver, list(an.objects), fg(an.center), fg(an.axis), an.table))
    return out


def prepare(path, prep, notes):
    """A copy of the .ac whose textures are named by the files they are: a path in the author's own Windows or FlightGear tree is looked for by its
    file name beside the model (and in folders below it); a texture nowhere is left off, the object takes its material's colour, and it is noted."""
    base = os.path.dirname(os.path.abspath(path))
    index = {}
    for root, dirs, files in os.walk(base):
        for f in files:
            index.setdefault(f.lower(), os.path.join(root, f))
    text = open(path, encoding='latin-1').read()

    def fix(m):
        tex = m.group(1)
        leaf = re.split(r'[\\/]', tex)[-1]
        found = os.path.join(base, tex) if os.path.exists(os.path.join(base, tex)) else index.get(leaf.lower())
        if found:
            return 'texture "%s"' % found
        notes.append('texture %s not found: its objects take the material colour' % leaf)
        return 'texture ""'
    text = re.sub(r'texture "([^"]*)"', fix, text)
    text = re.sub(r'\ntexture ""', '', text)
    os.makedirs(os.path.dirname(prep), exist_ok=True)
    open(prep, 'w', encoding='latin-1').write(text)
    return prep


def convert(path, out, name, assign, settings):
    """assign: {stem: regex matching object paths}; 'propeller' and the hub are its own. Writes with ac2obj."""
    import subprocess
    notes = settings.setdefault('notes', [])
    path = prepare(path, os.path.join(out + '.prep', os.path.basename(path)), notes)
    args = [sys.executable, '-I', os.path.join(SCRIPTS, 'ac2obj.py'), path, out, name]
    for stem, regex in assign.items():
        if stem == 'propeller':
            args += ['--propeller', regex]
        else:
            args += ['--part', '%s=%s' % (stem, regex)]
    for regex in settings.get('drop', []):
        args += ['--drop', regex]
    if settings.get('scale', 1.0) != 1.0:
        args += ['--scale', '%.8g' % settings['scale']]
    if 'hub' in settings:
        args.append('--hub=%s' % ','.join('%g' % x for x in settings['hub']))
    r = subprocess.run(args, capture_output=True, text=True)
    sys.stdout.write(r.stdout)
    if r.returncode:
        raise SystemExit(r.stderr or 'ac2obj failed')
