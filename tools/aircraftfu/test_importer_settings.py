"""The importer's settings: a told figure wins and is not scaled, a missing one is copied, an unknown key is refused."""
import os, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from importer import aircraftjson, settings

LIKE = dict(mass=1000, wingArea=30, emptyMass=600, crew=1, bullets=500, engine='x', power=100, fuel=100, stallSpeed=20, maxSpeed=50, vne=70,
            climbRate=4, climbSpeed=28, ceiling=4000, rollRate=6, pitchRate=1, yawRate=1, gLimit=5, crashSpeed=10, robustness=1)


def build(cfg, like=LIKE):
    d = tempfile.mkdtemp()
    open(os.path.join(d, 'a.obj'), 'w').write('')
    import numpy as np
    from unittest import mock
    pts = np.array([[-4, -5, 0], [4, 5, 2], [4, -5, 0], [-4, 5, 2]], float)
    quad = (pts, np.array([[0, 2, 1], [0, 1, 3]]))
    with mock.patch.object(aircraftjson.hinges, 'read_vertices', return_value=pts), mock.patch.object(aircraftjson.checks, 'read_obj', return_value=quad), \
            mock.patch.object(aircraftjson, 'wheel_track', return_value=1.5):
        text, _ = aircraftjson.build('a', dict(cfg, original='x.glb', like='l', seats=[[0, 0, 1]]), d, {}, None, None, [0, 0, 0], {}, like)
    return text


def line(text, key):
    return [l for l in text.splitlines() if l.strip().startswith('"%s":' % key)][0]


class Settings(unittest.TestCase):
    def test_told_wins_and_is_not_scaled(self):
        t = build(dict(mass=2000, maxSpeed=61, power=205))
        self.assertIn('"maxSpeed": 61,', line(t, 'maxSpeed'))
        self.assertIn('told', line(t, 'maxSpeed'))
        self.assertIn('"power": 205,', line(t, 'power'))

    def test_missing_is_copied_and_marked(self):
        t = build(dict())
        self.assertIn('"stallSpeed": 20', line(t, 'stallSpeed'))
        self.assertIn('estimated', line(t, 'stallSpeed'))
        self.assertIn('estimated', line(t, 'robustness'))

    def test_copied_speed_is_scaled_for_a_told_mass(self):
        t = build(dict(mass=4000))
        self.assertNotIn('"stallSpeed": 20,', line(t, 'stallSpeed'))

    def test_unknown_key_is_refused_with_its_nearest(self):
        with self.assertRaises(SystemExit) as e:
            settings.check(dict(original='x', maxSpeeed=60))
        self.assertIn('maxSpeed', str(e.exception))

    def test_known_keys_pass(self):
        settings.check({k: 1 for k in settings.KEYS})


if __name__ == '__main__':
    unittest.main()
