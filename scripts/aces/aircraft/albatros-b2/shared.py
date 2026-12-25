#!/usr/bin/env python3
"""
Moves the Albatros B.II's metal and wooden parts, which finishes.py gave materials of their own, onto the shared
materials (materials.py, woods.py): the engine's castings, the radiators' honeycomb, the steel fittings, the wires
in blued steel, the cowl and tank in aluminium wrapped about the nose's axis, and the struts and skid in varnished
spruce, wrapped along their length.

    shared.py

Run it after finishes.py, with Python's -I; needs numpy and Pillow. Run again it moves nothing. What it writes goes
before acleather.py's mark, as that script takes back what follows it.
"""
import glob, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, SCRIPTS)
import materials, rewood

np = rewood.np
AIRCRAFT = 'albatros-b2'
SKIN = 'aircraft/albatros-b2/texture'
FOLDER = os.path.join(materials.MODELS, 'aircraft', AIRCRAFT)


def planar(name):
    """Each face laid flat on the axis it most faces, u toward the nose, at the tile's size."""
    tile = materials.FINISH[name][1]

    def uvs(q, centre):
        n = np.abs(np.cross(q[1] - q[0], q[2] - q[0]))
        i, j = [k for k in range(3) if k != int(np.argmax(n))]
        return [(a[i] / tile[0], a[j] / tile[1]) for a in q]
    return uvs


def wrapped(name):
    """Each face about the sheet's x axis: u along it, v around it, at the tile's size."""
    tile = materials.FINISH[name][1]

    def uvs(q, centre):
        phi = np.arctan2(q[:, 2] - centre[2], q[:, 1] - centre[1])
        if np.ptp(phi) > np.pi:
            phi[phi < 0] += 2 * np.pi
        radius = np.hypot(q[:, 2] - centre[2], q[:, 1] - centre[1]).mean()
        return [(x / tile[0], a * radius / tile[1]) for x, a in zip(q[:, 0], phi)]
    return uvs


def reassign(suffix, name, mapper):
    """The faces of the skin's alias `suffix` (or of the material whose name is `suffix`) in every OBJ onto materials/`name`."""
    source, total = ('%s_%s' % (SKIN, suffix) if '/' not in suffix else suffix), 0
    for path in sorted(glob.glob(os.path.join(FOLDER, '*.obj'))):
        body, rest = rewood.read_obj(path)
        v = np.array([[float(a) for a in l.split()[1:4]] for l in body if l.startswith('v ')])
        vts = sum(l.startswith('vt ') for l in body)
        mine, material = [], None
        for line in body:
            if line.startswith('usemtl '):
                material = line.split()[1]
            if line.startswith('f ') and material == source:
                mine.append([c.split('/') for c in line.split()[1:]])
        if not mine:
            continue
        everything = np.array([v[int(c[0]) - 1] for f in mine for c in f])
        centre = (everything.min(0) + everything.max(0)) / 2
        kept, fresh, moved, material = [], [], [], None
        for line in body:
            if line.startswith('usemtl '):
                material = line.split()[1]
            if line.startswith('f ') and material == source:
                corners = [c.split('/') for c in line.split()[1:]]
                q = v[[int(c[0]) - 1 for c in corners]]
                for c, (u, w) in zip(corners, mapper(q, centre)):
                    fresh.append('vt %.5f %.5f' % (u, w))
                    while len(c) < 2:
                        c.append('')
                    c[1] = str(vts + len(fresh))
                moved.append('f ' + ' '.join('/'.join(c) for c in corners))
                continue
            kept.append(line)
        kept = [l for i, l in enumerate(kept)
                if not l.startswith('usemtl ') or (i + 1 < len(kept) and kept[i + 1].startswith('f '))]
        rewood.write_obj(path, kept, rest, vts, fresh, {'materials/' + name: moved})
        total += len(moved)
    print('%d faces to materials/%s' % (total, name))


def reddish(skin, uv):
    """The struts' paint on the source's sheet is a red, not a wood's colour: all of it is the wood to replace."""
    return np.ones(len(uv), bool)


def main():
    for part, name, mapper in [('engine', 'engine', planar('engine')), ('radiator', 'radiator', planar('radiator')),
                               ('fittings', 'steel', planar('steel')), ('wires', 'gunsteel', planar('gunsteel')),
                               ('cowl', 'casting', wrapped('casting')),
                               ('materials/aluminium', 'casting', wrapped('casting'))]:   # the cowl, once on the aluminium
        reassign(part, name, mapper)
    rewood.RECIPES[AIRCRAFT] = [dict(material=SKIN + '_wood', to='woods/spruce', wood='spruce', struts=True)]
    rewood.wood_at = reddish
    opened = rewood.Image.open
    # the faces' material is an alias of the skin, which has no picture of its own: read the skin's
    rewood.Image.open = lambda path, *a: opened(path.replace('texture_wood', 'texture'), *a)
    sys.argv[1:] = [AIRCRAFT]
    rewood.main()


if __name__ == '__main__':
    main()
