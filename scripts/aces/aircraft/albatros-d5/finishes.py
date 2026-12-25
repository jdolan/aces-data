#!/usr/bin/env python3
"""
Gives the Albatros D.Va's interplane and centre-section struts and its tyres materials of their own, in the shipped
OBJs, and then the shared ones: the struts' steel tube in black enamel, and the tyres in rubber. They wore the wings'
and the wheels' skins, flat.

    finishes.py

Which faces are a strut's or a tyre's is the surfaces recipe's own split of each skin by place (its `parts`): a face
is found again in the OBJs by its texture coordinates. Run with Python's -I; needs numpy and scipy. Run it again and
nothing moves.
"""
import collections, glob, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [SCRIPTS, os.path.join(SCRIPTS, 'surfaces')]
import acsurfaces

FOLDER = os.path.abspath(os.path.join(SCRIPTS, '..', '..', 'target', 'aces', 'models', 'aircraft', 'albatros-d5'))
# skin, the part of it in the surfaces recipe, the material its faces take here, and the shared one after
MOVES = [('wings_left', 'struts', 'struts', 'enamel'), ('wings_right', 'struts', 'struts', 'enamel'),
         ('wheels', 'tyres', 'tyres', 'rubber')]


def key(uvs):
    return tuple(sorted((round(float(u), 5), round(float(v), 5)) for u, v in uvs))


def main():
    recipe = acsurfaces.load_recipe(os.path.join(SCRIPTS, 'surfaces', 'albatros-d5.py'))
    faces = acsurfaces.load_faces(FOLDER)
    wanted = {}                                     # a skin's material: {a face's texture coordinates: its new material}
    for skin, part, name, _ in MOVES:
        spec = recipe.SKINS[skin]
        if spec['material'] not in faces:
            continue
        tris = acsurfaces.model_parts(acsurfaces.skin_faces(faces, spec), spec['parts']).get(part, [])
        wanted.setdefault(spec['material'], {}).update({key(t): 'aircraft/albatros-d5/' + name for t in tris})
    total = collections.Counter()
    for path in sorted(glob.glob(os.path.join(FOLDER, '*.obj'))):
        text = open(path).read()
        # a comment between a usemtl and its faces (acleather.py's '#was f') makes the group look empty, to this
        # script and to materials.py --assign, which would then drop its usemtl: the comments go first
        lines = [l for l in text.split('\n') if not l.startswith('#was ')]
        if len(lines) != text.count('\n') + 1:
            open(path, 'w').write('\n'.join(lines))
        vt = [l.split()[1:3] for l in lines if l.startswith('vt ')]
        kept, moved, material = [], collections.defaultdict(list), None
        for line in lines:
            if line.startswith('usemtl '):
                material = line.split()[1]
            if line.startswith('f ') and material in wanted:
                to = wanted[material].get(key(vt[int(c.split('/')[1]) - 1] for c in line.split()[1:]))
                if to:
                    moved[to].append(line)
                    continue
            kept.append(line)
        if not moved:
            continue
        kept = [l for i, l in enumerate(kept)                        # no group is left empty
                if not l.startswith('usemtl ') or (i + 1 < len(kept) and kept[i + 1].startswith('f '))]
        while kept and not kept[-1]:
            kept.pop()
        for to in sorted(moved):
            kept += ['usemtl ' + to] + moved[to]
            total[to] += len(moved[to])
        open(path, 'w').write('\n'.join(kept) + '\n')
    print(', '.join('%d faces to %s' % (n, to) for to, n in sorted(total.items())) or 'the parts have their materials')
    for name, shared in sorted({(m[2], m[3]) for m in MOVES}):
        subprocess.check_call([sys.executable, '-I', '-B', os.path.join(SCRIPTS, 'materials.py'), '--assign',
                               'albatros-d5', 'aircraft/albatros-d5/' + name, shared])


if __name__ == '__main__':
    main()
