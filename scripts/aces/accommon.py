#!/usr/bin/env python3
"""
The materials that several aircraft share: one copy of each, in target/aces/models/aircraft/common, so that a gun, a
cockpit's leather or a gauge is changed in one place, and is loaded once.

    accommon.py [--check]

COMMON names each shared material, and the aircraft's own materials that it stands for. Every OBJ, .skin, .mat and .cfg of the
aircraft that names one of those names the shared one instead, and the aircraft's own copy is deleted. A rebuild of an
aircraft from its original makes its copies again, so this is the last step of each rebuild.sh; run again it changes
nothing. The first of the materials named is the one that was kept, where common has none yet.

Then it reports what else could be shared: a picture that two aircraft hold, byte for byte. --check changes nothing, and
fails if there is anything to do. Materials that are common from the start are made by materials.py, woods.py and
pillar.py. Run with Python's -I; needs only the standard library.
"""
import collections, fnmatch, glob, hashlib, os, re, sys

MODELS = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'target', 'aces', 'models'))
AIRCRAFT = os.path.join(MODELS, 'aircraft')
IMAGES = ('.png', '.jpg')
RIMS = ('aeg-g4 airco-dh2 albatros-b2 albatros-d3 albatros-d5 breguet-14 bristol-scout caudron-g3 caudron-g4 fokker-dr1 gotha-g5 '
        'halberstadt-d3 handley-page-o400 nieuport-17 pfalz-d3 raf-be12 raf-se5a siemens-schuckert-d4 spad-s13 spad-s7').split()


def each(name, *aircraft):
    return ['%s/%s' % (a, name) for a in aircraft]


COMMON = {
    # the cockpits' padded rims
    'leather': ['fokker-e3/coaming', *each('coaming', *RIMS), 'staaken-r6/leather'],
    # the guns
    'spandau': each('spandau', 'albatros-d3', 'albatros-c3', 'albatros-d1'),
    'gunbarrelholes': each('gunbarrelholes', 'albatros-d3', 'albatros-c3', 'albatros-d1'),
    'gunjacket': each('gunjacket', 'aeg-g4', 'rumpler-c4', 'staaken-r6'),
    'gunstock': each('gunstock', 'aeg-g4', 'rumpler-c4', 'sopwith-strutter', 'staaken-r6'),
    'gunsteel': [*each('gunsteel', 'caproni-ca3', 'fokker-d8', 'fokker-e3', 'raf-se5a'), 'sopwith-snipe/vickers'],
    'ringsight': each('ringsight', 'albatros-d3', 'albatros-c3', 'bristol-scout', 'raf-be12'),
    'ring': each('ring', 'breguet-14', 'handley-page-o400'),
    # the Mercedes engine, and other fittings
    'mercedes-crankcase': each('crankcase', 'aeg-g4', 'albatros-d1', 'rumpler-c4'),
    'mercedes-cylinder': each('cylinder', 'aeg-g4', 'albatros-d1', 'rumpler-c4'),
    'manifold': each('manifold', 'aeg-g4', 'rumpler-c4'),
    'disc': each('disc', 'aeg-g4', 'staaken-r6'),
    'skid': each('skid', 'aeg-g4', 'sopwith-snipe'),
    'greygreen': each('greygreen', 'albatros-d3', 'albatros-d5'),
    'seat': each('seat', 'albatros-b2', 'ansaldo-sva5', 'caudron-g3', 'caudron-g4'),
    'bolt-m8': each('bolt-m8', 'sopwith-camel', 'raf-be12', 'raf-se5a'),
    'bolt-m8_888888': each('bolt-m8_888888', 'sopwith-camel', 'raf-be12', 'raf-se5a'),
    'rivet_888888': each('rivet_888888', 'sopwith-camel', 'raf-be12', 'raf-se5a'),
    'brushed_alloy': ['sopwith-camel/brushed_alloy'],
    'brushed_brass2': ['raf-se5a/brushed_brass2'],
    'aluminium': ['sopwith-camel/aluminium'],
    'steelwork': ['sopwith-camel/steelwork'],
    'palette': ['sopwith-camel/palette'],
    # the Fokkers' from one set of parts
    **{n: each(n, 'fokker-dr1', 'fokker-d8') for n in (
        'dirtmap dirtmap_1a1a1a dirtmap_333333 dirtmap_808080 dirtmap_888888 dirtmap_a9adae dirtmap_ccb24c spring wood1 '
        'wood1_808080 wood1_e60000 brushed_alloy_000000 brushed_alloy_a3a5a0 brushed_alloy_ccb24c brushed_alloy_e6ce5a').split()},
    # the Caudrons'
    'caudron-propeller': each('propeller', 'caudron-g3', 'caudron-g4'),
    'caudron-spoke': each('spoke', 'caudron-g3', 'caudron-g4'),
    **{'caudron-' + n: ['caudron-g3/board_' + n, 'caudron-g3/' + n] for n in ('asi', 'alt', 'tach')},
    # glass
    'glass_ffffff': each('glass_ffffff', 'albatros-b2', 'airco-dh2', 'ansaldo-sva5', 'breguet-14', 'caproni-ca3', 'caudron-g3', 'fokker-e3',
                         'gotha-g5', 'handley-page-o400', 'nieuport-11', 'raf-se5a', 'sopwith-camel', 'spad-s7'),
    'glass': each('glass', 'rumpler-c4', 'sopwith-dolphin', 'sopwith-pup', 'sopwith-snipe', 'sopwith-strutter', 'sopwith-triplane'),
    'glass_8c9098_glass': each('glass_8c9098_glass', 'bristol-scout', 'raf-be12'),
    'lens_8c9098_glass': ['bristol-scout/lens_8c9098_glass', 'raf-be12/compass-glass_8c9098_glass'],
    'glass_8c9098': each('glass_8c9098', 'bristol-scout', 'raf-be12'),
    # the gauges: French, then British, then German
    'alt-french': each('alt', 'albatros-b2', 'fokker-e3', 'nieuport-11', 'spad-s7'),
    'asi-french': each('asi', 'albatros-b2', 'fokker-e3'),
    'asi-badin': each('asi', 'nieuport-11', 'raf-se5a'),
    'tach-phylax': each('tach', 'albatros-b2', 'fokker-e3'),
    'tach-jaeger': each('rpm', 'airco-dh2', 'caproni-ca3'),
    'compass-rose': each('compass', 'albatros-b2', 'fokker-e3'),
    'turn': each('turn', 'albatros-b2', 'fokker-e3', 'handley-page-o400', 'nieuport-11', 'spad-s7'),
    'pump': each('pump', 'albatros-b2', 'spad-s7'),
    'divers': each('divers', 'albatros-b2', 'spad-s7'),
    'fuelselector': each('fuelselector', 'albatros-b2', 'spad-s7'),
    'asi-british': each('asi', 'bristol-scout', 'raf-be12'),
    'alt-british': each('alt', 'bristol-scout', 'raf-be12'),
    'tach-british': each('tach', 'bristol-scout', 'raf-be12'),
    'instruments-british': each('instruments', 'bristol-scout', 'raf-be12'),
    'compassdisc': each('compassdisc', 'bristol-scout', 'raf-be12'),
    **{'sopwith-' + n: ['sopwith-triplane/' + n] for n in ('board', 'cockpit', 'dash', 'gauges', 'sight', 'sightglass_glass')},
    'instruments-german': ['albatros-d3/instruments'],
    'cockpit-german': ['albatros-d3/int-wood'],
}
SHARED = {'aircraft/' + own: 'aircraft/common/' + name for name, owns in COMMON.items() for own in owns}
NAME = re.compile(r'(?<![\w/.-])aircraft/[\w.-]+/[\w.-]+')
MAP = re.compile(r'(?m)^([ \t]*(diffusemap|normalmap|specularmap|heightmap|texture)[ \t]+)(\S+)')


def image(name):
    return next((os.path.join(MODELS, name + e) for e in IMAGES if os.path.exists(os.path.join(MODELS, name + e))), None)


def read(path):
    with open(path, encoding='utf-8', newline='') as f:
        return f.read()


def keep(own, name):
    """Copies an aircraft's material to common, and its maps, each under the shared material's name."""
    text = read(os.path.join(MODELS, own + '.mat'))
    at = {k: n for _, k, n in MAP.findall(text)}
    diffuse = at['diffusemap']
    maps = {'diffusemap': (diffuse, name), 'normalmap': (at.get('normalmap', diffuse + '_norm'), name + '_norm'),
            'specularmap': (at.get('specularmap', diffuse + '_spec'), name + '_spec')}
    for source, to in maps.values():
        path = image(source + to[len(name):]) or image(source)      # a .mat may name a map by its picture
        if path:
            with open(path, 'rb') as f, open(os.path.join(MODELS, to + os.path.splitext(path)[1]), 'wb') as g:
                g.write(f.read())
    text = MAP.sub(lambda m: m[1] + (maps[m[2]][1] if m[2] in maps else SHARED.get(m[3], m[3])), text)
    with open(os.path.join(MODELS, name + '.mat'), 'w', encoding='utf-8', newline='') as f:
        f.write(text)


def inside(path, renamed):
    """Names the shared materials in a model.cfg's "internal" block, where it names the aircraft's own that they replace:
    it names each by its last part, and may hold a pattern. `renamed` holds (own, shared) names."""
    text = out = read(path)
    faces = re.findall(r'"face" "([^"]+)"', text)
    last = lambda name: name.rsplit('/', 1)[1].lower()
    matches = lambda name: any(fnmatch.fnmatchcase(last(name), f.lower()) for f in faces)
    for own, shared in sorted(renamed):
        if matches(own) and not matches(shared):
            out = re.sub(r'(?m)^("face" "[^"]+"\n)(?!"face")', lambda m: m[1] + '"face" "%s"\n' % last(shared), out, count=1)
            faces.append(last(shared))
        elif matches(shared) and not matches(own):
            print('%s: %s is inside now, which %s was not' % (os.path.relpath(path, AIRCRAFT), shared, own))
    return text, out


def main():
    check = sys.argv[1:] == ['--check']
    todo = []
    os.makedirs(os.path.join(AIRCRAFT, 'common'), exist_ok=True)
    for name, owns in COMMON.items():
        if not os.path.exists(os.path.join(AIRCRAFT, 'common', name + '.mat')):
            todo.append('common/%s is not there' % name)
            if not check:
                keep('aircraft/' + owns[0], 'aircraft/common/' + name)

    files = [f for e in ('obj', 'skin', 'mat') for f in glob.glob(os.path.join(AIRCRAFT, '*', '*.' + e))]
    own = {os.path.join(MODELS, n + '.mat') for n in SHARED}
    renamed = collections.defaultdict(set)
    for path in sorted(files):
        if path in own:
            continue
        text = read(path)
        if path.endswith('.mat'):          # an aircraft's finish of its own over a shared picture
            out = MAP.sub(lambda m: m[1] + SHARED.get(m[3], m[3]), text)
        else:
            out = NAME.sub(lambda m: SHARED.get(m[0], m[0]), text)
            if path.endswith('.obj') and out != text:
                renamed[os.path.dirname(path)] |= {(n, SHARED[n]) for n in NAME.findall(text) if n in SHARED}
        if out != text:
            todo.append(os.path.relpath(path, AIRCRAFT))
            if not check:
                with open(path, 'w', encoding='utf-8', newline='') as f:
                    f.write(out)

    for folder, names in sorted(renamed.items()):
        path = os.path.join(folder, 'model.cfg')
        text, out = inside(path, names) if os.path.exists(path) else ('', '')
        if out != text:
            todo.append(os.path.relpath(path, AIRCRAFT))
            if not check:
                with open(path, 'w', encoding='utf-8', newline='') as f:
                    f.write(out)

    # the copies go, but for an image that a material of the aircraft's still names or finds
    gone = [p for p in own if os.path.exists(p)]
    used = set()
    for path in glob.glob(os.path.join(AIRCRAFT, '*', '*.mat')):
        if path not in own:
            for _, kind, name in MAP.findall(read(path)):
                used.add(name)
                if kind == 'diffusemap':
                    used |= {name + '_norm', name + '_spec'}
    for path in gone:
        todo.append(os.path.relpath(path, AIRCRAFT))
    if not check:
        for path in gone:
            os.remove(path)
        for name in SHARED:
            for n in (name, name + '_norm', name + '_spec'):
                if n not in used and image(n):
                    os.remove(image(n))

    same = collections.defaultdict(list)
    for path in glob.glob(os.path.join(AIRCRAFT, '*', '*.*')):
        if path.endswith(IMAGES) and not re.search(r'_(norm|spec)\.', path):
            with open(path, 'rb') as f:
                same[hashlib.sha256(f.read()).digest()].append(os.path.relpath(path, AIRCRAFT))
    for paths in sorted(same.values()):
        if len({os.path.dirname(p) for p in paths}) > 1:
            print('the same image:', ' '.join(sorted(paths)))
    print('%d shared materials, %d %s' % (len(COMMON), len(todo), 'to do' if check else 'changes'))
    if check and todo:
        print('\n'.join(todo[:40]))
        sys.exit(1)


if __name__ == '__main__':
    main()
