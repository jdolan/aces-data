"""Finding the parts, from any importer's pieces and animations: control surfaces by name or by the format's animation, nothing cleverer;
wheels and the propeller by name, then by shape. A surface that neither finds is listed with the model's pieces and their bounds, and the
settings file names it. A missing surface or wheel does not stop the import."""
import re

SURFACES = {
    'aileron-left': r'(left.*ail|ail.*left|ail.*[_.-]l$|^l[_.-]?ail)',
    'aileron-right': r'(right.*ail|ail.*right|ail.*[_.-]r$|^r[_.-]?ail)',
    'elevator': r'elevator',
    'rudder': r'rudder',
}
NOT_A_SURFACE = re.compile(r'yoke|stick|pedal|bar|cable|wire|horn|trim|linkage|rod|crank', re.I)
WHEELS = re.compile(r'wheel|tire|tyre', re.I)
NOT_A_WHEEL = re.compile(r'axle|strut|spreader|gear$|fork|cover|hub', re.I)
PROPELLER = re.compile(r'^(prop|propeller|airscrew|spinner|propellor)', re.I)
NOT_A_PROPELLER = re.compile(r'fast|blur|disc|disk|shaft', re.I)


def anchored(names):
    return '/(' + '|'.join(re.escape(n) for n in names) + r')(#\d+)?$'


def find(pieces, animations, settings):
    """-> (assign {stem: regex over the piece paths}, notes [(what, how)], missing [what]); how is 'told', 'name', 'animation' or 'shape'."""
    told = settings.get('parts', {})
    assign, notes, missing, used = {}, [], [], set()

    def take(stem, names, how):
        if names:
            assign[stem] = anchored(names)
            used.update(names)
            notes.append((stem, '%s: %s' % (how, ', '.join(names))))
            return True
        return False

    for stem, pattern in SURFACES.items():
        if stem in told:
            if take(stem, [p.name for p in pieces if any(re.search(r, p.name) for r in told[stem])], 'told'):
                continue
        by_name = [p.name for p in pieces if p.name not in used and re.search(pattern, p.name, re.I) and not NOT_A_SURFACE.search(p.name)]
        if take(stem, by_name, 'name'):
            continue
        driver = stem.split('-')[0]
        by_animation = []
        for a in animations:
            if a.driver != driver:
                continue
            for n in a.names:
                piece = next((p for p in pieces if p.name == n), None)
                if piece is None or n in used or NOT_A_SURFACE.search(n):
                    continue
                if driver == 'aileron' and (piece.centre[1] > 0) != (stem == 'aileron-left'):
                    continue
                by_animation.append(n)
        if not take(stem, by_animation, 'animation'):
            missing.append(stem)
    # The wings and the tail stay in the airframe: a part of their own is a structure that breaks off (a pivot, a rest height, a reach),
    # which the tool does not guess, and an OBJ that aircraft.json does not list is not drawn.
    # wheels
    names = [p.name for p in pieces if WHEELS.search(p.name) and not NOT_A_WHEEL.search(p.name) and p.name not in used]
    if not take('wheels', names, 'name'):
        low = min((p.lo[2] for p in pieces), default=0.0)
        round_ = [p.name for p in pieces if p.name not in used and 0.3 < max(p.size[0], p.size[2]) < 1.6 and p.size[1] < 0.45 * max(p.size[0], p.size[2])
                  and abs(p.size[0] - p.size[2]) < 0.2 * max(p.size[0], p.size[2]) and p.lo[2] < low + 0.1]
        if not take('wheels', round_, 'shape'):
            missing.append('wheels')
    # propeller
    names = [p.name for p in pieces if PROPELLER.search(p.name) and not NOT_A_PROPELLER.search(p.name) and p.name not in used]
    spun = [n for a in animations if a.driver == 'spin' for n in a.names if n not in used]
    if not take('propeller', names or spun, 'name' if names else 'animation'):
        nose = max((p.hi[0] for p in pieces), default=0.0)
        blades = [p.name for p in pieces if p.name not in used and p.hi[0] > nose - 0.6 and p.size[0] < 0.2 and 0.8 < max(p.size[1], p.size[2]) < 4.0]
        if not take('propeller', blades, 'shape'):
            missing.append('propeller')
    return assign, notes, missing


def listing(pieces):
    """The model's pieces with their bounds, for a surface nothing found."""
    return ['  %-40s %6d tris  x %6.2f..%6.2f  y %6.2f..%6.2f  z %6.2f..%6.2f' % (p.path[-40:], p.tris, p.lo[0], p.hi[0], p.lo[1], p.hi[1], p.lo[2], p.hi[2])
            for p in sorted(pieces, key=lambda p: -p.tris)]
