"""The settings file: JSON as the game reads it, with // and /* */ comments. Read from NAME.json beside the original or named on the command line."""
import json


def strip_comments(text):
    out, i, n, in_str = [], 0, len(text), False
    while i < n:
        c = text[i]
        if in_str:
            out.append(c)
            if c == '\\':
                out.append(text[i + 1]); i += 1
            elif c == '"':
                in_str = False
        elif c == '"':
            in_str = True; out.append(c)
        elif text.startswith('//', i):
            while i < n and text[i] != '\n':
                i += 1
            continue
        elif text.startswith('/*', i):
            i = text.index('*/', i) + 2
            continue
        else:
            out.append(c)
        i += 1
    return ''.join(out)


def load(path):
    return json.loads(strip_comments(open(path).read()))


# Every key the importer reads, with what it means and its unit. A key that is not here is refused: a told setting must never be ignored without a word.
KEYS = {
    'original': 'the file to import (a path, `~` allowed; its ending says the format)',
    'title': 'the name shown in the game',
    'nations': 'list of nations, builder first',
    'like': 'a finished aircraft whose figures are copied and marked estimated',
    'span': 'wing span in metres; scales a model that is not in metres',
    'mass': 'loaded mass in kg; the copied speeds are scaled by the root of the wing-loading ratio',
    'emptyMass': 'mass in kg less crew, fuel and bullets',
    'crew': 'number of crew',
    'bullets': 'rounds carried',
    'engine': 'the engine\'s name, as in target/aces/engines',
    'power': 'engine power in kW (not hp: 1 hp is 0.7457 kW)',
    'fuel': 'fuel in litres',
    'stallSpeed': 'm/s; told, it is not scaled',
    'maxSpeed': 'm/s, level flight at the best altitude; told, it is not scaled',
    'vne': 'm/s, never exceed; the engine must stay within rpmMax at it',
    'climbRate': 'm/s at climbSpeed',
    'climbSpeed': 'm/s, the speed that climbRate is flown at',
    'ceiling': 'metres, the service ceiling (climb of 0.5 m/s)',
    'rollRate': 'rolls 360 degrees in this many seconds at full stick, as the game reads it',
    'pitchRate': 'as the game reads it (see the aircraft.json it copies)',
    'yawRate': 'as the game reads it (see the aircraft.json it copies)',
    'gLimit': 'g the airframe survives',
    'crashSpeed': 'm/s an impact may have without wrecking the aircraft',
    'robustness': 'the damage the airframe takes, as the game reads it',
    'guns': 'fixed guns: [{"gun": name, "muzzle": [ahead, left, up] metres}]',
    'mounts': 'gunner mounts: [{"gun", "muzzle", "seat", "bearing", "elevation" in degrees, ...}], as aircraft.json has them',
    'seat': 'the pilot\'s seat: [ahead, left, up] metres from the centre',
    'seats': 'every seat: [[ahead, left, up] or {"origin", "stance"}], the pilot first',
    'drop': 'list of regexes over piece names that are not the aircraft',
    'cut': 'boxes that cut a part out of a piece: [{"box": [[x,y,z],[x,y,z]], "in": regex}]',
    'nose': 'which way the model\'s nose points, when the guess is wrong',
    'parts': 'which pieces make each part: {stem: regex over the piece paths}',
    'xplane': 'an X-Plane original: a list of xp2obj.py options for what the defaults do not cover, e.g. ["--flatten", "--panel", "FILE"]',
    'xml': 'the .ac file\'s animation XML, when it is not beside it',
}


def check(cfg):
    """Refuse a key that nothing reads, naming the nearest known one and the list: -> None, or raises SystemExit."""
    import difflib
    bad = [k for k in cfg if k not in KEYS]
    if bad:
        lines = []
        for k in bad:
            near = difflib.get_close_matches(k, list(KEYS), 1, 0.5)
            lines.append('  "%s" is not a setting%s' % (k, ' (did you mean "%s": %s?)' % (near[0], KEYS[near[0]]) if near else ''))
        raise SystemExit('aircraftfu: the settings hold keys that nothing reads, which would be ignored in silence:\n%s\nknown: %s' % ('\n'.join(lines), ', '.join(sorted(KEYS))))
