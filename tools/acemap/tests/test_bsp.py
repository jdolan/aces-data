"""quemap's log: a ground that it could not load makes a BSP that is refused."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

import bsp  # noqa: E402


class MissingGroundTest(unittest.TestCase):
    def test_the_maps_own_ground_or_ring_that_failed_to_load_is_named(self):
        log = "Adding path x\nWARNING: LoadMaterial: Failed to resolve test/ground\nWARNING: AddMaterial: Failed to add test/ground\n"
        self.assertEqual(bsp.missing_ground(log, "test"), "test/ground")
        self.assertEqual(bsp.missing_ground("WARNING: Failed to resolve cappy/ring\n", "cappy"), "cappy/ring")

    def test_another_material_or_another_map_is_not(self):
        self.assertIsNone(bsp.missing_ground("WARNING: Failed to resolve test/ground\n", "cappy"))
        self.assertIsNone(bsp.missing_ground("WARNING: Failed to resolve test/ground_height\nFailed to resolve aces/foo\n", "test"))
        self.assertIsNone(bsp.missing_ground("Loaded textures/test/ground-summer.jpg\n", "test"))


if __name__ == "__main__":
    unittest.main()


class DetailWaitTest(unittest.TestCase):
    def setUp(self):
        import tempfile
        self.dir = tempfile.mkdtemp()
        os.makedirs(os.path.join(self.dir, "m"))

    def material(self, text):
        with open(os.path.join(self.dir, "m", "ground.mat"), "w") as f:
            f.write(text)

    def test_a_detail_stage_is_found_by_its_map(self):
        self.material("{\n\tdiffusemap m/ground\n\t{\n\t\ttexture aces/detail_ground\n\t\tdetail m/detail 4056\n\t}\n}\n")
        self.assertTrue(bsp.has_detail(os.path.join(self.dir, "m", "ground.mat"), "m"))
        self.assertFalse(bsp.has_detail(os.path.join(self.dir, "m", "ground.mat"), "other"))
        self.assertFalse(bsp.has_detail(os.path.join(self.dir, "none.mat"), "m"))

    def test_quemap_waits_for_the_detail_map_this_run_paints(self):
        self.material("{\n\t{\n\t\tdetail m/detail 4056\n\t}\n}\n")
        b = bsp.Bsp("m", self.dir, self.dir, 2, 2, self.dir)
        self.assertFalse(b.painted_now("ground-summer.jpg"))
        self.assertFalse(b.painted_now("ring-summer.jpg"))
        self.assertTrue(b.painted_now("detail.png"))

    def test_a_map_without_one_waits_for_the_summer_pair_alone(self):
        self.material("{\n}\n")
        b = bsp.Bsp("m", self.dir, self.dir, 2, 2, self.dir)
        self.assertFalse(b.painted_now("ground-summer.jpg"))
        self.assertTrue(b.painted_now("ring-summer.jpg"))
