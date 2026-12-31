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
