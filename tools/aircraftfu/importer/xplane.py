"""The X-Plane importer: the aircraft's .acf names its OBJ8 meshes (the _obja entries, in feet from the aircraft's origin); scripts/aces/xp2obj.py reads
them and writes the airframe, the control surfaces lifted by their rotate animations, the propeller and its textures. The pieces here are the meshes,
one each, not the groups inside them: a surface that is lifted out of the airframe's own mesh is found by xp2obj and not by name.

By default, the airframe is the mesh with most triangles and is lifted, the propeller is the mesh named for one, pilots' and glass meshes are left out
(a pilot is the game's own; named in `drop` it is also off the bounds) and every other mesh is written as part of the airframe at the place the .acf gives.
The settings' `xplane` is a list of xp2obj.py's own options for what that does not cover (`--flatten`, `--panel FILE`, `--glass-object FILE=MATERIAL`...)."""
import os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.normpath(os.path.join(HERE, '..', '..', '..', 'scripts', 'aces'))
EXTENSIONS = ('.acf',)
FEET = 0.3048
LEFT_OUT = re.compile(r'pilot|glass', re.I)


def acf_objects(acf):
    """-> [(path relative to the aircraft's directory, (x, y, z) in metres in X-Plane's frame)], in the .acf's order."""
    found = {}
    for line in open(acf, errors='replace'):
        m = re.match(r'P _obja/(\d+)/_(\S+) (.*)', line.rstrip())
        if m:
            found.setdefault(int(m[1]), {})[m[2]] = m[3]
    out = []
    for i in sorted(found):
        o = found[i]
        stl = o.get('v10_att_file_stl')
        if not stl:
            continue
        at = tuple(float(o.get('v10_att_%s_acf_prt_ref' % k, 0)) * FEET for k in 'xyz')
        out.append((os.path.normpath(os.path.join('objects', stl)), at))
    return out


def read_mesh(path):
    """-> (triangles, lo, hi in X-Plane's frame, TEXTURE file) of an OBJ8, cheaply: the VT lines' points and the TRIS counts."""
    pts, tris, tex = [], 0, None
    for line in open(path, errors='replace'):
        w = line.split()                                            # X-Plane's own files separate with tabs as often as spaces
        if not w:
            continue
        if w[0] == 'VT' and len(w) >= 4:
            pts.append((float(w[1]), float(w[2]), float(w[3])))
        elif w[0] == 'TRIS' and len(w) >= 3:
            tris += int(w[2]) // 3
        elif w[0] == 'TEXTURE' and not tex and len(w) > 1:
            tex = line.split(None, 1)[1].strip()
    return tris, pts, tex


def path_of(rel):
    """The piece's path as parts.py matches it: a directory, then the name without its ending."""
    return 'xplane/' + os.path.splitext(rel)[0].replace(os.sep, '/')


def pieces(path, settings):
    import numpy as np
    from importer import Piece
    src = os.path.dirname(os.path.abspath(path))
    out = []
    for rel, at in acf_objects(path):
        mesh = os.path.join(src, rel)
        if not os.path.exists(mesh):
            continue
        tris, pts, tex = read_mesh(mesh)
        if not tris or not pts:
            continue
        g = np.array([(-(z + at[2]), -(x + at[0]), y + at[1]) for x, y, z in pts])      # X-Plane's frame to the game's, placed
        stem = os.path.splitext(os.path.basename(rel))[0]
        out.append(Piece(stem, path_of(rel), tris, tuple(float(v) for v in g.min(axis=0)), tuple(float(v) for v in g.max(axis=0)), tex))
    return out


def animations(path, settings):
    """The surfaces are inside the airframe's mesh, so xp2obj finds them there; nothing here is a piece of its own."""
    return []


def convert(path, out, name, assign, settings):
    import subprocess
    src = os.path.dirname(os.path.abspath(path))
    objs = acf_objects(path)
    notes = settings.setdefault('notes', [])
    mine = []
    for rel, at in objs:
        if os.path.exists(os.path.join(src, rel)):
            tris, _, _ = read_mesh(os.path.join(src, rel))
            mine.append((rel, at, tris))
    drops = [re.compile(r) for r in settings.get('drop', [])]
    prop_re = re.compile(assign['propeller']) if 'propeller' in assign else None
    airframe = max((m for m in mine if not LEFT_OUT.search(m[0]) and not (prop_re and prop_re.search(path_of(m[0])))), key=lambda m: m[2], default=None)
    if airframe is None:
        raise SystemExit('aircraftfu: the .acf names no mesh that can be an airframe')
    args = [sys.executable, '-I', os.path.join(SCRIPTS, 'xp2obj.py'), src, out, name, ]
    for rel, at, tris in mine:
        if prop_re and prop_re.search(path_of(rel)):
            args += ['--propeller', rel]
            continue
        if LEFT_OUT.search(rel) or any(d.search(path_of(rel)) for d in drops):
            notes.append('%s left out (a pilot or glass mesh; the game has its own pilot, and glass is for a person to place)' % rel)
            continue
        mat = 'airframe' if rel == airframe[0] else None
        args += ['--object', '%s=%s' % (rel, name) if rel == airframe[0] else rel]
        if '--flatten' not in settings.get('xplane', []) and any(abs(v) > 1e-4 for v in at):
            args += ['--offset', '%s=%s' % (rel, ','.join('%.5f' % v for v in at))]
    # which written meshes hold the surfaces' and the propeller's animations: read for the datarefs they name
    written = [rel for rel, at, tris in mine if not (prop_re and prop_re.search(path_of(rel))) and not LEFT_OUT.search(rel) and not any(d.search(path_of(rel)) for d in drops)]
    text = {rel: open(os.path.join(src, rel), errors='replace').read() for rel in written}
    surf = re.compile(r'wing/(aileron|elevator|rudder)\d*_deg')
    yoke = re.compile(r'joystick/FC_(roll|ptch|hdng)')
    by_surface = any(surf.search(t) for t in text.values())
    lifted = [rel for rel in written if (surf if by_surface else yoke).search(text[rel])] or [airframe[0]]
    for rel in lifted:
        args += ['--lift', rel]
    if len(lifted) > 1:
        args += ['--lift-together', '--multi-surface']              # a triplane's ailerons are on every wing: the others are parts on the same driver
    if by_surface:
        args.append('--surface-datarefs')
    hubs = [rel for rel in written if 'prop_rotation_angle' in text[rel]]
    if 'propeller' in assign and hubs:
        args += ['--hub-from', hubs[0]]
        notes.append('the spinner is taken from %s, the mesh that a propeller rotation turns' % hubs[0])
    panel = os.path.join(src, 'cockpit', '-PANELS-', 'Panel.png')
    if os.path.exists(panel) and '--panel' not in settings.get('xplane', []):
        args += ['--panel', panel]
    if '--flatten' in settings.get('xplane', []):
        if prop_re and any('acf_num_blades' in open(os.path.join(src, rel), errors='replace').read() for rel, at, tris in mine if prop_re.search(path_of(rel))):
            args += ['--neutral', 'sim/aircraft/prop/acf_num_blades[0]=2']      # the blades are hidden at a count of none: two shows them
            notes.append('the propeller is hidden at a blade count of 0 in the original: shown at 2')
        args += ['--acf', path]                                     # a SketchUp export: each mesh in a frame of its own, which the .acf places
    args += list(settings.get('xplane', []))
    r = subprocess.run(args, capture_output=True, text=True)
    sys.stdout.write(r.stdout)
    hub = re.search(r'propeller hub in \S+ \(game x y z\): (\S+) (\S+) (\S+)', r.stdout)
    if hub:
        settings['hub_printed'] = [float(v) for v in hub.groups()]
    if r.returncode == 0:
        # xp2obj lifts more than the four surfaces: the ribs and horns that turn on the same hinge are parts on the same driver, and are carried on
        from importer import settings as S
        made = S.load(os.path.join(out, 'aircraft.json')).get('parts', [])
        made = side_aileron(out, made, notes)
        import json
        doc = S.load(os.path.join(out, 'aircraft.json'))
        doc['parts'] = made
        open(os.path.join(out, 'aircraft.json'), 'w').write(json.dumps(doc, indent=1))      # the parts as they now are, for the scripts that read them back
        if 'wheels' in assign:
            from importer import finish
            n, bad = finish.run(os.path.abspath(out), name, sys.executable, steps=('wheels',))
            if bad:
                notes.append('wheels: ' + '; '.join(bad))
            elif os.path.exists(os.path.join(out, 'wheels.obj')):
                notes.append('wheels lifted out of the airframe by shape (acwheels.py)')
            else:
                notes.append('wheels: acwheels.py found none by shape')
        settings['extra_parts'] = [p for p in made if p['name'] not in ('aileron-left', 'aileron-right', 'elevator', 'rudder') and p.get('driver') != 'wheels']
    if r.returncode:
        raise SystemExit('aircraftfu: xp2obj.py failed:\n' + (r.stderr or r.stdout)[-1500:])
    notes.append('xp2obj.py: ' + ' '.join(os.path.basename(a) if i < 3 else a for i, a in enumerate(args[2:])))


def side_aileron(out, made, notes):
    """xp2obj names a second wing's ailerons from a frame that is not yet placed, so that a right aileron can come out as a left one, turning the wrong way.
    Each is renamed by the side its mesh lies on, and its travel is reversed if it was given the other side's. The first aileron of each side takes the
    plain name (the importer lifts those two by their files)."""
    import numpy as np
    from importer import hinges
    fixed, taken = [], set()
    for part in made:
        if part.get('driver') != 'aileron':
            fixed.append(part); continue
        y = float(hinges.read_vertices(os.path.join(out, part['model']))[:, 1].mean())
        side = 'left' if y > 0 else 'right'
        base = part['name']
        if side not in base:
            other = 'right' if side == 'left' else 'left'
            part['name'] = base.replace(other, side)
            part['travel'] = [[k, -deg] for k, deg in part['travel']]
            notes.append('%s was named for the %s wing by the converter and lies on the %s: renamed %s, its travel reversed' % (base, other, side, part['name']))
        if ('aileron-' + side) not in taken and part['name'] != 'aileron-' + side:
            part['name'] = 'aileron-' + side
        taken.add(part['name'])
        new = part['name'] + '.obj'
        if new != part['model']:
            if os.path.exists(os.path.join(out, new)):
                new = part['name'] + '-' + os.path.splitext(part['model'])[0] + '.obj'
                part['name'] = os.path.splitext(new)[0]
            os.rename(os.path.join(out, part['model']), os.path.join(out, new))
            part['model'] = new
        fixed.append(part)
    return fixed
