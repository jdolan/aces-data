"""What the detail recipes share: colour tests, the cockpit's leather, the classes that the surfaces
recipes' classes become, and the places that an aircraft.json gives. See acdetail.py.

Places are in the OBJ's own axes, as the surfaces and livery recipes take them: x toward the nose, y
up, z toward the left wing, in metres. aircraft.json's are the game's: x, y toward the left wing, z
up."""
import importlib.util, os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))


def hsv(rgb):
    mx, mn = rgb.max(-1), rgb.min(-1)
    d = np.maximum(mx - mn, 1e-6)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    hue = np.where(mx == r, (g - b) / d % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) * 60
    return hue, (mx - mn) / np.maximum(mx, 1e-6), mx


def grey(lo=0.0, hi=1.0, sat=0.15):
    """Unsaturated texels between `lo` and `hi` in value."""
    def test(rgb):
        _, s, v = hsv(rgb)
        return (s < sat) & (v >= lo) & (v <= hi)
    return test


def hue(h0, tol=25, sat=0.3, lo=0.1):
    """Texels of a hue, within `tol` degrees, at least `sat` saturated and `lo` bright."""
    def test(rgb):
        h, s, v = hsv(rgb)
        return (np.abs((h - h0 + 180) % 360 - 180) < tol) & (s >= sat) & (v >= lo)
    return test


def dark(hi=0.3):
    def test(rgb):
        return rgb.max(-1) <= hi
    return test


# The cockpit's rim, in acleather.py's tiling leather, the same for every aircraft.
COAMING = dict(classes=['leather'], positional=False, surfaces=False, relief=0.6, scratches=0.4)


# What each class of the surfaces recipes (surfaces/common.py, and the Camel's and Dr.I's own) is. An
# instrument's face (gauge) in an airframe's skin shares its texels with the linen outside, which wins.
SURFACES = dict(ribbed='linen', fabric='linen', metal='paint', gunmetal='blued', fittings='steel',
                strut='wood', prop='lacquer', interior='wood', gauge='linen', tyre='rubber', plywood='wood',
                varnish='lacquer', alloy='aluminium', cast='steel', leather='leather', fins='iron',
                grimy='paint', cord='steel')

# Bare wood's hue, for struts and plywood that are varnished rather than painted.
WOOD_HUE = (28, 16, 0.35, 0.2)


def from_surfaces(*extra, metal='paint', strut='wood', plywood='wood'):
    """Class rules from the surfaces recipe's classes of a skin: linen by default, each class as
    SURFACES says (`metal`, `strut` and `plywood` as the aircraft's are finished), its grey metal bare
    aluminium and its wood-coloured struts varnished; then `extra` rules over them."""
    rules = ['linen']
    for cls, ours in SURFACES.items():
        ours = dict(metal=metal, strut=strut, plywood=plywood).get(cls, ours)
        rules.append((ours, dict(surf=cls)))
    rules.append(('aluminium', dict(surf='metal', select=grey(0.42, 1.0, 0.12))))
    rules.append(('lacquer', dict(surf='strut', select=hue(*WOOD_HUE))))
    rules.append(('lacquer', dict(surf='plywood', select=hue(*WOOD_HUE))))
    return rules + list(extra)


# FlightGear's (Emmanuel Baranger's) models name their parts in French: an engine `moteur`, its exhausts
# `echap(p)es`, a gun `gun(s)` or `mitrailleuse`.
ENGINE_PARTS = ('iron', dict(any_parts=r'/(moteurs?|moteur[DG]|engine)$'))
EXHAUST_PARTS = ('exhaust', dict(any_parts=r'/(echapp?e?s?|exhaust\w*|pots?)$'))
GUN_PARTS = ('blued', dict(any_parts=r'/(guns?|mitrailleuses?|vickers|spandau|lewis)$'))
FG = (ENGINE_PARTS, EXHAUST_PARTS, GUN_PARTS)


def _craft(aircraft):
    spec = importlib.util.spec_from_file_location('acjson', os.path.join(HERE, '..', '..', '..', 'tools', 'aircraftfu', 'convert', 'acjson.py'))
    acjson = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(acjson)
    return acjson.load(acjson.aircraft_json(os.path.join(acjson.AIRCRAFT, aircraft)))[0]


def _obj(p):
    """The game's axes to the OBJ's."""
    return (float(p[0]), float(p[2]), float(p[1]))


def places(aircraft, rotary=False, exhausts='both', oil=1.0, reach=2.6, exhaust_length=1.4):
    """ENGINES, COCKPITS, WHEELS and EXHAUSTS from an aircraft.json: each engine's hit box (its middle,
    and the propeller's radius nearest it), each seat (the cockpit's rim half a metre above it), the
    wheels' contact point and track, and an exhaust's outlet at the aft top of each engine's box, on
    the `exhausts` side ('both', 'right', 'left', or None for a rotary's, which its oil covers)."""
    c = _craft(aircraft)
    props = c.get('propellers') or []
    out = dict(ENGINES=[], COCKPITS=[], WHEELS=[], EXHAUSTS=[])
    for z in c.get('hitBoxes', []):
        if z['zone'] != 'engine':
            continue
        lo, hi = np.array(z['mins'], float), np.array(z['maxs'], float)
        mid = (lo + hi) / 2
        hubs = [np.array(p['hub'], float) for p in props]
        radius = 1.2
        if hubs:
            k = int(np.argmin([np.linalg.norm(h[1:] - mid[1:]) for h in hubs]))
            radius = float(props[k].get('radius', 1.2))
        out['ENGINES'].append(dict(hub=_obj(mid), radius=radius, rotary=rotary, reach=reach, oil=oil, weep=1.0))
        if exhausts and not rotary:
            half = (hi[1] - lo[1]) / 2
            at = (lo[0] + 0.35 * (hi[0] - lo[0]), hi[2] - 0.15, None)
            for side in (('right', 'left') if exhausts == 'both' else (exhausts,)):
                left = mid[1] + (half if side == 'left' else -half)
                out['EXHAUSTS'].append(dict(at=_obj((at[0], left, at[1])), mirror=False, length=exhaust_length,
                                            spread=0.06, widen=0.09, drop=0.04, side=0.3, amount=1.3))
    for seat in c.get('seats') or []:
        o = np.array(seat['origin'], float)
        out['COCKPITS'].append(dict(at=_obj(o + (0, 0, 0.5)), radius=0.55))
    if c.get('wheels'):
        w = np.array(c['wheels'], float)
        out['WHEELS'].append(dict(at=_obj((w[0], float(c.get('track', 1.6)) / 2, w[2] + 0.3)), reach=1.4))
    return out
