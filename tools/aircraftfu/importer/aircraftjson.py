"""aircraft.json for an imported aircraft: the geometry measured from the OBJs, the figures told, and a first estimate of the rest copied from
`like` (a finished aircraft) and marked estimated. The Flight agent proves and tunes what is estimated. -> (text, notes)."""
import json, math
import numpy as np
from importer import hinges, checks, settings


def fmt(v):
    return json.dumps(v)


def build(name, cfg, out, res, wheel, hub, centre, assign, like):
    import os
    notes = dict(defaulted=[], guessed=[], failed=[])
    airframe = hinges.read_vertices(os.path.join(out, name + '.obj'))
    every = [airframe]
    for stem in list(res) + ['wheels']:
        p = os.path.join(out, stem + '.obj')
        if os.path.exists(p):
            every.append(hinges.read_vertices(p))
    prop_path = os.path.join(out, 'propeller.obj')
    allv = np.concatenate(every)
    lo, hi = allv.min(axis=0), allv.max(axis=0)
    length = hi[0] - lo[0]
    # the wing area: the up-facing faces outside the fuselage and ahead of the tail, projected on the ground
    v, f = checks.read_obj(os.path.join(out, name + '.obj'))
    tri = v[f]
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    area_z = n[:, 2] / 2
    mid = tri.mean(axis=1)
    sel = (area_z > 0) & (np.abs(mid[:, 1]) > 0.5) & (mid[:, 0] > lo[0] + 0.3 * length)
    # a two-sided surface is written twice, facing each way: the up-facing copies are counted once
    wing_area = float(area_z[sel].sum())
    for stem in ('aileron-left', 'aileron-right'):
        if stem in res:
            av, af = checks.read_obj(os.path.join(out, stem + '.obj'))
            t = av[af]
            az = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])[:, 2] / 2
            wing_area += float(az[az > 0].sum())
    wing_area = round(wing_area, 1)
    notes['guessed'].append('wingArea %.1f m^2 from the up-facing surface outside the fuselage' % wing_area)
    d = {}
    d['title'] = cfg.get('title', name)
    d['nations'] = cfg.get('nations', [])
    # the figures: copied from `like` at the same wing loading unless told
    lk = like or {}
    loading = lk.get('mass', 0) / lk.get('wingArea', 1) if lk else None
    if 'mass' in cfg:
        mass = cfg['mass']
        speed = math.sqrt((mass / wing_area) / loading) if loading else 1.0
        notes['guessed'].append('speeds scaled by %.3f, the root of the wing-loading ratio, for the told mass' % speed)
    else:
        mass = round(loading * wing_area) if loading else 800
        speed = 1.0
        notes['defaulted'].append('mass %d kg: %s\'s wing loading (%.1f kg/m^2) times the wing area; the speeds carry over unchanged' % (mass, cfg.get('like'), loading or 0))
    empty = cfg.get('emptyMass', round(mass * lk.get('emptyMass', 0.8 * mass) / lk.get('mass', mass)) if lk else round(0.8 * mass))
    if 'emptyMass' not in cfg:
        notes['defaulted'].append('emptyMass %d kg: the same share of the mass as %s' % (empty, cfg.get('like')))
    est = '(estimated: copied from %s)' % cfg.get('like')

    def figure(key, default=None, scaled=False):
        """-> (value, comment) of a figure. Told in the settings: as told, never scaled. Else copied from `like` (scaled when it is a speed), else the default."""
        if key in cfg:
            return cfg[key], 'told'
        if key in lk:
            return (round(lk[key] * speed, 2) if scaled else lk[key]), est
        return default, est
    seat = cfg.get('seat') or (cfg['seats'][0] if cfg.get('seats') else None)
    seat = seat['origin'] if isinstance(seat, dict) else seat
    seatwhy = 'told'
    if not seat:
        seat, seatwhy = guess_seat(out, name, hub, centre, cfg)
        notes['guessed'].append('seat %s' % seatwhy)
    # geometry
    wheels_pos = [wheel['pivot'][0], 0, round(wheel['lowest'], 4)] if wheel else [0, 0, round(float(lo[2]), 4)]
    track = round(float(wheel_track(os.path.join(out, 'wheels.obj'))), 3) if wheel else 0.0
    rear = airframe[airframe[:, 0] < lo[0] + 0.25 * length]
    skid_pt = rear[rear[:, 2].argmin()] if len(rear) else lo
    skid = [round(float(skid_pt[0]), 4), 0, round(float(skid_pt[2]), 4)]
    if abs(skid[0] - wheels_pos[0]) < 0.1:
        notes['failed'].append('wheels and skid at the same x (the game refuses it)')
    radius = 0.0
    if os.path.exists(prop_path):
        pv = hinges.read_vertices(prop_path)
        radius = float(np.sqrt(pv[:, 1] ** 2 + pv[:, 2] ** 2).max())
    props = [dict(model='propeller', hub=[round(float(x), 4) for x in hub] if hub else [0, 0, 0], spin=1, radius=round(radius, 3))]
    notes['defaulted'].append('propeller spin +1 (turns as a right-hand screw: look at the first flight)')
    half = max(hi[0] - lo[0], hi[1] - lo[1]) / 2
    bounds = dict(mins=[round(float(-length / 2), 2), round(float(-length / 2), 2), round(float(lo[2]), 2)],
                  maxs=[round(float(length / 2), 2), round(float(length / 2), 2), round(float(hi[2]), 2)])
    sx, sy, sz = seat
    boxes = [dict(zone='pilot', mins=[round(sx - 0.45, 3), -0.27, round(sz - 0.25, 3)], maxs=[round(sx + 0.65, 3), 0.27, round(sz + 0.85, 3)])]
    if hub:
        boxes.append(dict(zone='engine', mins=[round(hub[0] - 1.45, 3), -0.42, round(hub[2] - 0.45, 3)], maxs=[round(hub[0] - 0.1, 3), 0.42, round(hub[2] + 0.85, 3)]))
    for stem, zone in (('elevator', 'elevator'), ('rudder', 'rudder'), ('aileron-left', 'ailerons'), ('aileron-right', 'ailerons')):
        p = os.path.join(out, stem + '.obj')
        if os.path.exists(p):
            pv = hinges.read_vertices(p)
            mn, mx = pv.min(axis=0), pv.max(axis=0)
            pad = np.maximum(0, 0.2 - (mx - mn)) / 2                     # a flat surface still has a body to hit
            boxes.append(dict(zone=zone, mins=[round(float(x), 3) for x in mn - pad], maxs=[round(float(x), 3) for x in mx + pad]))
    for part in cfg.get('_extra_parts', []):                        # the surfaces on a second wing and the ribs that turn with a surface have a hit box too
        zone = {'aileron': 'ailerons', 'elevator': 'elevator', 'rudder': 'rudder'}.get(part.get('driver'))
        if zone and os.path.exists(os.path.join(out, part['model'])):
            pv = hinges.read_vertices(os.path.join(out, part['model']))
            mn, mx = pv.min(axis=0), pv.max(axis=0)
            pad = np.maximum(0, 0.2 - (mx - mn)) / 2
            boxes.append(dict(zone=zone, mins=[round(float(x), 3) for x in mn - pad], maxs=[round(float(x), 3) for x in mx + pad]))
    boxes.append(dict(zone='airframe', mins=[round(float(lo[0]), 3), -0.45, round(float(lo[2] + 0.9), 3)], maxs=[round(float(hi[0] - 1.6), 3), 0.45, round(float(hi[2]), 3)]))
    boxes.append(dict(zone='airframe', mins=[round(float(lo[0] + 0.45 * length), 3), round(float(lo[1]), 3), round(float(lo[2] + 0.9), 3)],
                      maxs=[round(float(hi[0] - 0.3), 3), round(float(hi[1]), 3), round(float(hi[2]), 3)]))
    plist = []
    for stem in ('aileron-left', 'aileron-right', 'rudder', 'elevator'):
        if stem in res:
            h = res[stem]
            e = dict(name=stem, model=stem + '.obj', driver=h['driver'], pivot=h['pivot'], axis=h['axis'], travel=h['travel'])
            plist.append(e)
    plist += cfg.get('_extra_parts', [])
    if wheel:
        plist.append(dict(name='wheels', model='wheels.obj', driver='wheels', pivot=wheel['pivot'], axis=wheel['axis'], radius=wheel['radius']))
    lines = ['{']
    lines.append('  // %s, imported by aircraftfu from %s.' % (d['title'], os.path.basename(cfg['original'])))
    written = [k for k in settings.KEYS if k in cfg and k not in ('original', 'span', 'like', 'drop', 'cut', 'nose', 'parts', 'xml')]
    lines.append('  // TOLD: ' + ', '.join(written) + '; the span and `like` also. MEASURED from the model: bounds, wingArea,')
    lines.append('  // wheels, skid, track, propellers (hub, radius), hit boxes, and each part\'s pivot and axis. GUESSED: seat (weakest), the propeller\'s spin, travel.')
    lines.append('  // ESTIMATED, copied from %s and marked so: every figure of the flight that is not told. The Flight agent proves them and tunes them.' % cfg.get('like', '(no like given)'))
    lines.append('  "title": %s,' % fmt(d['title']))
    lines.append('  "nations": %s,' % fmt(d['nations']))
    lines.append('  "mass": %s,  // %s' % (fmt(mass), 'told' if 'mass' in cfg else 'estimated: ' + str(cfg.get('like')) + '\'s wing loading'))
    lines.append('  "emptyMass": %s,  // %s' % (fmt(empty), 'told' if 'emptyMass' in cfg else 'estimated: the share of the mass that ' + str(cfg.get('like')) + ' has'))
    for k in ('crew', 'bullets'):
        v, why = figure(k, 1)
        lines.append('  "%s": %s,  // %s' % (k, fmt(v), why))
    lines.append('  "wingArea": %s,' % fmt(wing_area))
    lines.append('  "bounds": %s,' % fmt(bounds))
    v, why = figure('engine')
    lines.append('  "engine": %s,  // %s' % (fmt(v), why))
    for k in ('power', 'fuel'):
        v, why = figure(k, 0)
        lines.append('  "%s": %s,  // %s' % (k, fmt(v), why))
    for k in ('stallSpeed', 'maxSpeed', 'vne', 'climbRate', 'climbSpeed', 'ceiling'):
        v, why = figure(k, scaled=k in ('stallSpeed', 'maxSpeed', 'vne'))
        if v is not None:
            lines.append('  "%s": %s,  // %s' % (k, fmt(v), why))
    for k in ('rollRate', 'pitchRate', 'yawRate', 'gLimit', 'crashSpeed', 'robustness'):
        v, why = figure(k, 1)
        lines.append('  "%s": %s,  // %s' % (k, fmt(v), why))
    lines.append('  "wheels": %s,' % fmt(wheels_pos))
    lines.append('  "skid": %s,' % fmt(skid))
    lines.append('  "track": %s,' % fmt(track))
    lines.append('  "propellers": %s,' % fmt(props))
    if cfg.get('guns'):
        lines.append('  "guns": %s,' % fmt(cfg['guns']))
    for mi, mt in enumerate(cfg.get('mounts') or []):
        if 'hitBoxes' not in mt and cfg.get('seats') and len(cfg['seats']) > 1:
            sx2, _, sz2 = (cfg['seats'][1]['origin'] if isinstance(cfg['seats'][1], dict) else cfg['seats'][1])
            mt['hitBoxes'] = [{'mins': [round(sx2 - 0.4, 2), -0.3, round(sz2 + 0.05, 2)], 'maxs': [round(sx2 + 0.4, 2), 0.3, round(sz2 + 1.0, 2)]}]
            notes['guessed'].append('mount %d: a gunner hit box 0.8 x 0.6 x 0.95 m over the second seat' % mi)
    if cfg.get('mounts'):
        arcs = all('bearing' in m and 'elevation' in m for m in cfg['mounts'])
        lines.append('  "mounts": %s,  // told%s' % (fmt(cfg['mounts']), ', arcs too (check_Aces_MountArcs proves them; acarcs.py writes them from a model)' if arcs else ', but not their arcs: acarcs.py writes them from a model'))
    if cfg.get('seats'):
        entries = []
        for i, sd in enumerate(cfg['seats']):
            sd = sd if isinstance(sd, dict) else {'origin': sd}
            if i and 'stance' not in sd:
                sd = dict(sd, stance='standing')                   # an observer or gunner stands to his gun, as the Strutter's does
            entries.append(fmt(sd))
        lines.append('  "seats": [ %s ],  // told' % ', '.join(entries))
    else:
        lines.append('  "seats": [ { "origin": %s } ],  // %s' % (fmt([round(float(x), 4) for x in seat]), seatwhy))
    lines.append('  "hitBoxes": [')
    lines += ['    %s%s' % (fmt(b), ',' if i < len(boxes) - 1 else '') for i, b in enumerate(boxes)]
    lines.append('  ],')
    lines.append('  "parts": [')
    lines += ['    %s%s' % (fmt(p), ',' if i < len(plist) - 1 else '') for i, p in enumerate(plist)]
    lines.append('  ]')
    lines.append('}')
    # model.cfg: the eye
    ex = [round(float(seat[0]) - 0.33, 3), 0, round(float(seat[2]) + 0.72, 3)]
    cfgtxt = '{\n"type" "eye"\n"origin" "%g %g %g"\n}\n' % tuple(ex)
    if os.path.exists(os.path.join(out, 'instruments.mat')):
        cfgtxt += '{\n"type" "internal"\n"face" "instruments"\n}\n'
    open(os.path.join(out, 'model.cfg'), 'w').write(cfgtxt)
    notes['guessed'].append('eye origin %s: the seat, 0.33 m aft and 0.72 m up, as the D.III has it' % ex)
    return '\n'.join(lines) + '\n', notes


def wheel_track(path):
    v = hinges.read_vertices(path)
    left, right = v[v[:, 1] > 0], v[v[:, 1] < 0]
    if not len(left) or not len(right):
        return 0.0
    return (left[:, 1].min() + left[:, 1].max()) / 2 - (right[:, 1].min() + right[:, 1].max()) / 2


def guess_seat(out, name, hub, centre, cfg):
    """The weakest guess, in two parts. Its height: the bottom of the piece named like a seat, else the hub's height less 3 cm. Its place fore and aft:
    under the middle of the cockpit's opening, found by dropping a ray straight down the centreline from just under the wings at every 5 cm
    along the aircraft: where it falls to the seat's height and not to the skin is the opening. -> (origin, how)."""
    import os
    v, f = checks.read_obj(os.path.join(out, name + '.obj'))
    T = v[f]
    sel = cfg.get('_seat_piece')
    seatz = sel[3] if sel else (hub[2] - 0.03 if hub else 0.0)
    lo, hi = T.min(axis=1), T.max(axis=1)

    def first_down(x, z0):
        near = (lo[:, 0] <= x) & (hi[:, 0] >= x) & (lo[:, 1] <= 0) & (hi[:, 1] >= 0) & (lo[:, 2] <= z0)
        t0 = T[near]
        if not len(t0):
            return None
        e1, e2 = t0[:, 1] - t0[:, 0], t0[:, 2] - t0[:, 0]
        d = np.array([0.0, 0.0, -1.0])
        p = np.cross(d, e2)
        det = np.einsum('ij,ij->i', e1, p)
        ok = np.abs(det) > 1e-12
        inv = np.where(ok, 1 / np.where(ok, det, 1), 0)
        tv = np.array([x, 0.0, z0]) - t0[:, 0]
        u = np.einsum('ij,ij->i', tv, p) * inv
        q = np.cross(tv, e1)
        w = (q @ d) * inv
        t = np.einsum('ij,ij->i', e2, q) * inv
        m = ok & (u >= 0) & (w >= 0) & (u + w <= 1) & (t > 1e-4)
        return z0 - t[m].min() if m.any() else None
    xs = np.arange(v[:, 0].min(), v[:, 0].max(), 0.05)
    open_ = [x for x in xs if (z := first_down(x, seatz + 0.75)) is not None and z < seatz + 0.4]
    if open_:
        # the longest run of open positions is the cockpit
        runs, run = [], [open_[0]]
        for x in open_[1:]:
            if x - run[-1] < 0.08:
                run.append(x)
            else:
                runs.append(run); run = [x]
        runs.append(run)
        def bounded(r):                       # skin higher on both sides: a hole in the deck, and not the tail's thin end
            a_, b_ = first_down(r[0] - 0.1, seatz + 0.75), first_down(r[-1] + 0.1, seatz + 0.75)
            return a_ is not None and b_ is not None and a_ > seatz + 0.4 and b_ > seatz + 0.4
        runs = [r for r in runs if bounded(r)] or runs
        best = max(runs, key=len)
        return [(best[0] + best[-1]) / 2, 0.0, seatz], 'guessed: under the middle of the cockpit opening (x %.2f to %.2f), at the height of %s' % (
            best[0], best[-1], 'the seat piece\'s bottom' if sel else 'the hub less 3 cm')
    if sel:
        return [sel[0], 0.0, sel[3]], 'guessed from the piece named like a seat: its middle fore and aft, at its bottom (no opening found)'
    x = hub[0] - 0.28 * (v[:, 0].max() - v[:, 0].min()) if hub else 0.0
    return [x, 0.0, seatz], 'guessed: no seat piece and no opening found: 28% of the length aft of the hub; name the seat in the settings'
