"""The checksum of a map's inputs: its contents, not its dates."""
import os
import shutil
import sys
import tempfile
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

import inputs  # noqa: E402


class InputsTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.src = os.path.join(self.dir, "src")
        self.game = os.path.join(self.dir, "game")
        os.makedirs(self.src)
        os.makedirs(os.path.join(self.game, "scenarios", "m"))
        for name, text in (("m.xcf", "paint"), ("m.json", '{"survey": "$(SRC)/m-survey.png"}'), ("m-survey.png", "survey"),
                           ("m-bridges.json", "{}")):
            open(os.path.join(self.src, name), "w").write(text)
        open(os.path.join(self.game, "scenarios", "m", "_rails.ent"), "w").write("rails")

    def tearDown(self):
        shutil.rmtree(self.dir)

    def sum(self):
        return inputs.lines("m", src=self.src, game=self.game)

    def test_the_files_are_the_paintings_the_settings_what_they_name_and_the_scenario_parts_that_there_are(self):
        names = [os.path.basename(p) for p in inputs.files("m", src=self.src, game=self.game)]
        self.assertEqual(names, ["m.xcf", "m.json", "m-bridges.json", "m-survey.png", "_rails.ent"])

    def test_a_touch_changes_nothing_and_a_changed_byte_changes_it(self):
        before = self.sum()
        later = time.time() + 1000
        for p in inputs.files("m", src=self.src, game=self.game):
            os.utime(p, (later, later))
        self.assertEqual(self.sum(), before)
        open(os.path.join(self.src, "m.xcf"), "w").write("painted")
        self.assertNotEqual(self.sum(), before)

    def test_what_differs_is_named(self):
        locked = self.sum()
        self.assertEqual(inputs.differences("m", locked, src=self.src, game=self.game), "")
        open(os.path.join(self.src, "m.json"), "w").write('{"survey": "$(SRC)/m-survey.png", "x": 1}')
        os.rename(os.path.join(self.src, "m-bridges.json"), os.path.join(self.dir, "elsewhere"))
        open(os.path.join(self.game, "scenarios", "m", "_roads.ent"), "w").write("roads")
        self.assertEqual(inputs.differences("m", locked, src=self.src, game=self.game),
                         "m: m.json changed, _roads.ent is new, m-bridges.json is gone")

    def test_a_scenario_part_changes_it_and_a_missing_one_is_left_out(self):
        before = self.sum()
        open(os.path.join(self.game, "scenarios", "m", "_roads.ent"), "w").write("roads")
        self.assertNotEqual(self.sum(), before)


if __name__ == "__main__":
    unittest.main()
