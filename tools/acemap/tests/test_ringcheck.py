"""ringcheck.py: painted water in a border with no water brush over it."""
import os
import sys
import tempfile
import unittest

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import ringcheck  # noqa: E402

RING = 8000.0   # the world, units
SIZE = 2000.0   # the map's square


def tri(a, b, c, tex):
    return "( %g %g %g ) ( %g %g %g ) ( %g %g %g ) %s [ 1 0 0 0 ] [ 0 -1 0 0 ] 0 1 1\n" % (*a, *b, *c, tex)


def ground(x0, y0, x1, y1, z):
    """Two brushes of the ring's ground, a square of it at height z, each a triangle's prism."""
    out = ""
    for i, t in enumerate((((x0, y0, z), (x1, y0, z), (x1, y1, z)), ((x0, y0, z), (x1, y1, z), (x0, y1, z)))):
        out += "// brush %d\n{\n%s}\n" % (i, tri(*t, "t/ring"))
    return out


def water(x0, y0, x1, y1, z, n=10):
    faces = tri((x0, y0, z), (x0, y1, z), (x1, y1, z), "aces/water") + tri((x0, y0, -93), (x1, y0, -93), (x1, y1, -93), "aces/water")
    return "// brush %d\n{\n%s}\n" % (n, faces)


def terrain(path, wet):
    """A world terrain map of 80 px (100 units each), blue where `wet` (x0, y0, x1, y1 in units) is."""
    a = np.zeros((80, 80, 3), np.uint8)
    for x0, y0, x1, y1 in wet:
        c0, c1 = int((x0 + RING / 2) / 100), int((x1 + RING / 2) / 100)
        r0, r1 = int((RING / 2 - y1) / 100), int((RING / 2 - y0) / 100)
        a[r0:r1, c0:c1, 2] = 255
    Image.fromarray(a).save(path)


class RingCheck(unittest.TestCase):
    def run_check(self, map_text, wet):
        with tempfile.TemporaryDirectory() as d:
            m, t = os.path.join(d, "t.map"), os.path.join(d, "t.png")
            open(m, "w").write(map_text)
            terrain(t, wet)
            return ringcheck.check(m, t, "t", SIZE, RING, "aces/water")

    def test_a_painted_river_under_water_passes(self):
        text = ground(1000, -500, 3000, 500, -10) + water(1000, -500, 3000, 500, -3)
        total, found = self.run_check(text, [(1000, -500, 3000, 500)])
        self.assertLess(total, 0.5)

    def test_a_painted_river_with_no_water_fails(self):
        text = ground(1000, -500, 3000, 500, -10) + water(1000, -500, 2000, 500, -3)
        total, found = self.run_check(text, [(1000, -500, 3000, 500)])
        self.assertGreater(total, 50.0)   # the half of it that is not under a box, 1,000 by 1,000 units: 100 ha
        self.assertLess(found[0][1], 2100.0 + 1e-6 + 100)

    def test_ground_standing_over_the_water_fails(self):
        text = ground(1000, -500, 3000, 500, 5) + water(1000, -500, 3000, 500, -3)
        total, found = self.run_check(text, [(1000, -500, 3000, 500)])
        self.assertGreater(total, 150.0)

    def test_painted_water_inside_the_map_is_not_counted(self):
        text = ground(-800, -500, 800, 500, 0)
        total, found = self.run_check(text, [(-800, -500, 800, 500)])
        self.assertEqual(total, 0.0)


if __name__ == "__main__":
    unittest.main()
