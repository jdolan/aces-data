"""aircraftfu --import SETTINGS: an original in any of the formats, one small settings file, an aircraft that loads. The shared steps, in
order: read the pieces, find the parts, convert, the hinges and the wheels, the maps (matfu), aircraft.json, the checks, one short report.
It does not do grime, leather, wood, liveries or borrowed parts: those are the finished aircraft's recipes.

    run.py SETTINGS.json [--out FOLDER]       FOLDER defaults to build/general/NAME beside this checkout's build/
"""
import json, math, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))

import numpy as np
from importer import importer_for, parts, hinges, maps, settings as S, checks


def strip(text):
    return S.strip_comments(text)


def like_figures(name):
    path = os.path.join(ROOT, 'target', 'aces', 'models', 'aircraft', name, 'aircraft.json')
    if not os.path.exists(path):
        raise SystemExit('aircraftfu: `like` names %s, which has no aircraft.json in target/aces/models/aircraft' % name)
    return json.loads(strip(open(path).read()))


def guess_scale(pieces, span):
    """-> (scale, how). The wings' extent along y, against the told span; snapped to a unit when within 3% of one."""
    ys = max(p.hi[1] for p in pieces) - min(p.lo[1] for p in pieces)
    if not span:
        return 1.0, 'default: metres, no span told to check it by'
    s = span / ys
    for unit, label in ((1.0, 'metres'), (0.01, 'centimetres'), (0.001, 'millimetres'), (0.0254, 'inches'), (0.3048, 'feet')):
        if abs(s / unit - 1) < 0.06:
            return unit, 'guessed: %s (the model is %.2f m across, the span told is %g m)' % (label, ys * unit, span)
    return s, 'guessed from the span alone: the model is %.4g across, scaled by %.5g to span %g m' % (ys, s, span)


def main(argv):
    out = None
    args = list(argv)
    if '--out' in args:
        i = args.index('--out'); out = args[i + 1]; del args[i:i + 2]
    if not args:
        print(__doc__); return 2
    set_path = os.path.abspath(args[0])
    cfg = S.load(set_path)
    S.check(cfg)
    name = os.path.splitext(os.path.basename(set_path))[0]            # the aircraft's name is its folder's: the game finds the OBJ and the materials by it
    original = os.path.expanduser(cfg['original'])
    original = original if os.path.isabs(original) else os.path.join(ROOT, original)
    out = os.path.abspath(out or os.path.join(ROOT, 'build', 'general', name))
    name = os.path.basename(out)
    os.makedirs(out, exist_ok=True)
    told, guessed, defaulted, failed, missing = [], [], [], [], []
    told += [k for k in S.KEYS if k in cfg]

    imp = importer_for(original)
    pieces = imp.pieces(original, cfg)
    drops = [re.compile(r) for r in cfg.get('drop', [])]
    kept = [p for p in pieces if not any(d.search(p.path) for d in drops)]
    scale, how = guess_scale(kept, cfg.get('span')) if not getattr(imp, 'SCALED', False) else (1.0, 'told: the importer scaled the model to the span')
    (told if cfg.get('scale') or 'told' in how else guessed if 'guessed' in how else defaulted).append('scale: ' + how)
    cfg['scale'] = scale
    anims = imp.animations(original, cfg)
    assign, notes, absent = parts.find(kept, anims, cfg)
    for stem, how in notes:
        guessed.append('%s found by %s' % (stem, how))
    for stem in absent:
        missing.append(stem)
    missing.append('wings and tail as parts of their own (they stay in the airframe and cannot break off)')
    if absent:
        print('aircraftfu: not found, so the aircraft has no %s (name them in the settings, "parts": {"%s": ["regex"]}). The pieces:' % (', '.join(absent), absent[0]))
        print('\n'.join(parts.listing(kept)[:40]))
    # the airframe's centre, as the converter takes it: the middle of everything kept; the hub in those coordinates
    lo = [min(p.lo[k] for p in kept) * scale for k in range(3)]
    hi = [max(p.hi[k] for p in kept) * scale for k in range(3)]
    centre = [(lo[k] + hi[k]) / 2 for k in range(3)]
    prop = [p for p in kept if re.search(assign.get('propeller', '$^'), p.path)] if 'propeller' in assign else []
    hub = None
    if prop:
        plo = [min(p.lo[k] for p in prop) * scale for k in range(3)]
        phi = [max(p.hi[k] for p in prop) * scale for k in range(3)]
        hub = [(plo[k] + phi[k]) / 2 - centre[k] for k in range(3)]
    seatp = [p for p in kept if re.search(r'seat', p.name, re.I)]
    if seatp and 'seat' not in cfg:
        cfg['_seat_piece'] = [[(p.lo[k] + p.hi[k]) / 2 * scale - centre[k] for k in range(3)] + [p.lo[2] * scale - centre[2], p.hi[2] * scale - centre[2]] for p in seatp][0]
    conv = dict(cfg)
    if scale != 1.0:
        conv['scale'] = scale
    imp.convert(original, out, name, assign, conv)
    cfg['_extra_parts'] = conv.get('extra_parts', [])
    if conv.get('hub_printed'):
        hub = conv['hub_printed']                                  # the converter's own: where the propeller's mesh has its hub in the airframe's coordinates
        guessed.append('propeller hub %s: the converter\'s' % hub)
    guessed += conv.get('notes', [])

    for stem in list(absent):
        if os.path.exists(os.path.join(out, stem + '.obj')):
            absent.remove(stem); missing.remove(stem)
            guessed.append('%s found by the format\'s animation, inside the airframe\'s mesh, and lifted out of it' % stem)
    if 'wheels' in assign and not os.path.exists(os.path.join(out, 'wheels.obj')):
        missing.append('wheels as a part of their own (%s found, but the converter left them in the airframe: acwheels.py lifts them)' % assign['wheels'])
    res = {}
    airframe = os.path.join(out, name + '.obj')
    for stem in ('aileron-left', 'aileron-right', 'elevator', 'rudder'):
        path = os.path.join(out, stem + '.obj')
        if os.path.exists(path):
            res[stem] = hinges.hinge(stem, path)
            gap, resid = checks.hinge_on_part(stem, res[stem], path, airframe)
            ok = gap < 0.2
            (failed if not ok else guessed).append('%s hinge: edge %.3f m from the airframe, fit %.3f m%s' % (stem, gap, resid, '' if ok else ' (a surface hanging in the air?)'))
    wheel = None
    if os.path.exists(os.path.join(out, 'wheels.obj')):
        wheel = hinges.wheels(os.path.join(out, 'wheels.obj'))
        stray = checks.wheels_clean(os.path.join(out, 'wheels.obj'), wheel)
        if stray:
            failed.append('wheels: %d vertices lie beyond the tyre\'s radius from the axle (a strut or a fork taken with a wheel turns with it): tighten the box' % stray)
        low, aflow = checks.wheels_on_ground(os.path.join(out, 'wheels.obj'), airframe)
        if low > aflow + 0.05:
            failed.append('wheels: the lowest point of the airframe is %.2f m below the tyres' % (low - aflow))
    maps.make(out, guessed)
    sizes = [(f, checks.loose_parts(os.path.join(out, f))) for f in sorted(os.listdir(out)) if f.endswith('.obj')]
    tris = 0
    for f, s in sizes:
        tris += sum(s)
    # aircraft.json
    from importer import aircraftjson
    text, notes2 = aircraftjson.build(name, cfg, out, res, wheel, hub, centre, assign, like_figures(cfg['like']) if cfg.get('like') else None)
    open(os.path.join(out, 'aircraft.json'), 'w').write(text)
    defaulted += notes2['defaulted']; guessed += notes2['guessed']; failed += notes2['failed']
    from importer import weld
    moved, largest = weld.weld(os.path.join(out, name + '.obj'))
    guessed.append('welded: %d vertices of open edges within 3 mm of each other moved to their middle (the most %.1f mm): hairline cracks; hinge gaps are left open' % (moved, largest * 1000))
    h, o = checks.hairlines(os.path.join(out, name + '.obj'))
    (failed if h > 0.02 * max(o, 1) and h > 20 else guessed).append('%s.obj: %d of %d open-edge vertices have another within 3 mm (hairline cracks)' % (name, h, o))
    for f, s in sizes:
        loose = checks.floating(os.path.join(out, f), [os.path.join(out, g) for g, _ in sizes if g != f]) if f == name + '.obj' else []     # a wheel pair or a propeller's blades are apart by design
        if loose:
            failed.append('%s: %d loose pieces clear of the rest by over 10 cm: %s' % (f, len(loose), '; '.join('%d tris, %.2f m clear, at %s' % x for x in loose[:6])))
    faults = checks.loads(os.path.join(out, 'aircraft.json'), os.path.join(ROOT, 'target', 'aces', 'engines'), out)
    failed += ['aircraft.json: ' + x for x in faults]
    if not faults:
        guessed.append('aircraft.json has every key the game requires and passes its ordering checks (not yet loaded by the game itself)')
    sx = json.loads(strip(open(os.path.join(out, 'aircraft.json')).read()))['seats'][0]['origin']
    head = [sx[0] - 0.0, sx[1], sx[2] + 0.62]                     # the pilot's head, over the origin
    share = checks.seat_open(head, airframe, [os.path.join(out, g) for g, _ in sizes if g != name + '.obj' and g != 'wheels.obj'])
    (guessed if 0.15 < share < 0.85 else failed).append('seat check: %.0f%% of the directions from the pilot\'s head are open sky (a cockpit open at the top, 15 to 80%%)' % (100 * share))
    pc = checks.propeller_centred(out)
    if pc > 0.05:
        failed.append('propeller.obj: its middle is %.2f m from its origin: the hub is not at the OBJ\'s origin' % pc)
    for part, gap in checks.assembled_clear(out):
        failed.append('assembled: %s stands %.2f m clear of the rest of the aircraft' % (part, gap))
    from importer import picture
    png, drawn = picture.make(out)
    guessed.append('assembled picture %s: %s' % (os.path.basename(png), ', '.join(drawn)))
    if "--no-finish" not in argv:
        from importer import finish
        fn, ff = finish.run(out, name, sys.executable)
        guessed.extend(fn)
        failed.extend(ff)
        after = sum(sum(checks.loose_parts(os.path.join(out, f))) for f in sorted(os.listdir(out)) if f.endswith('.obj'))
        guessed.append('triangles %d before thinning, %d after' % (tris, after))
        tris = after
    print('\naircraftfu report: %s' % name)
    for label, lines in (('told', told), ('guessed', guessed), ('defaulted', defaulted), ('FAILED a check', failed), ('missing', missing)):
        print('  %s:' % label)
        for l in lines:
            print('    - ' + l)
    print('  triangles: %d in %d OBJs' % (tris, len(sizes)))
    if tris > 250000:
        print('  WARNING: %d triangles is %d over the 250,000 an aircraft may have (thinning takes out only what is never seen; more than that is a decimation, which is a person\'s choice)' % (tris, tris - 250000))
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
