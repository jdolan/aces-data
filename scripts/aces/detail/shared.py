"""What the detail recipes share: colour tests and the cockpit's leather. See acdetail.py.

Places are in the OBJ's own axes, as the surfaces and livery recipes take them: x toward the nose, y
up, z toward the left wing, in metres."""
import numpy as np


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
