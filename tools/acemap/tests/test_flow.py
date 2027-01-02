"""The flow's commands for each of the eight maps, as the map's own settings make them, against tests/golden/<map>-flow.json. The goldens began as what the old Makefile's
`make -n -B <map>` printed, which proved that acemap made what it made; the Makefile is gone, and the maps' settings and the tools have changed since, each change on purpose, so
the goldens are now the flow's own: a change to a map's .json or to flow.py shows here, and `ACEMAP_UPDATE_GOLDEN=1 python3 -m unittest test_flow` writes the new ones, for a
diff to be read before it is committed."""
import json
import os
import shlex
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

import flow  # noqa: E402

MAPS = os.path.join(HERE, "..", "..", "..", "src", "aces", "maps")
DIRS = flow.Dirs("../../../target/aces", "../../../build/aces/images", "../../../build/aces/maps")


def ours(name):
    """The flow's steps for a map, each a list of (program, args), from the map's settings as they are."""
    s = json.load(open(os.path.join(MAPS, name + ".json")))
    game = os.path.join(MAPS, DIRS.game)
    roughness = None
    mat = os.path.join(game, "textures", name, "ground.mat")
    for line in open(mat):
        f = line.split()
        if len(f) > 1 and f[0] == "roughness":
            roughness = f[1]
    steps = flow.build(name, s, DIRS, exists=lambda p: os.path.exists(os.path.join(MAPS, p)), roughness=roughness, tiled=False)
    return [[[st.program, st.args] for st in step.stages] for step in steps]


class FlowTest(unittest.TestCase):
    def check(self, name):
        path = os.path.join(HERE, "golden", name + "-flow.json")
        got = ours(name)
        if os.environ.get("ACEMAP_UPDATE_GOLDEN"):
            with open(path, "w") as f:
                json.dump(got, f, indent=1)
                f.write("\n")
        self.assertEqual(json.load(open(path)), got)

    def test_each_of_the_eight_maps(self):
        for name in ("cappy", "verdun", "argonne", "vosges", "flanders", "st-mihiel", "london", "grappa"):
            with self.subTest(name):
                self.check(name)

    def test_a_map_that_needs_what_the_flow_has_not_is_refused(self):
        with self.assertRaises(ValueError):
            flow.build("x", {"name": "X", "size": 1, "half": 1, "z": "0 1", "nonsense": "--x"}, DIRS)


if __name__ == "__main__":
    unittest.main()


class TiledGroundsTest(unittest.TestCase):

    def test_the_grounds_are_one_step_that_a_process_paints_in_tiles(self):
        s = json.load(open(os.path.join(MAPS, "cappy.json")))
        steps = flow.build("cappy", s, DIRS, exists=lambda p: True)
        names = [st.name for st in steps]
        self.assertIn("grounds", names)
        self.assertEqual([n for n in names if n.startswith("ground-") or n in ["ring-" + season for season in flow.SEASONS]], [])
        args = [st for st in steps if st.name == "grounds"][0].stages[0].args
        self.assertEqual(args[:2], ["--tile", str(flow.TILE)])
        self.assertEqual(args.count("--"), 8)
        self.assertEqual(sum(1 for w in args if w == "--season"), 8)

    def test_one_picture_is_a_step_of_its_own_when_it_is_asked_for(self):
        s = json.load(open(os.path.join(MAPS, "cappy.json")))
        steps = flow.build("cappy", s, DIRS, exists=lambda p: True, tiled=False)
        self.assertIn("ground-summer", [st.name for st in steps])
        self.assertNotIn("grounds", [st.name for st in steps])


class WantsTilesTest(unittest.TestCase):
    def test_the_rings_other_steps_do_not_make_the_grounds_whole(self):
        self.assertTrue(flow.wants_tiles(None))
        self.assertTrue(flow.wants_tiles(["images", "ring-heights", "map", "ring-world", "treeline", "grounds"]))
        self.assertFalse(flow.wants_tiles(["ground-summer"]))
        self.assertFalse(flow.wants_tiles(["ring-world", "ring-winter"]))


class BridgesLayerTest(unittest.TestCase):

    def test_the_chart_draws_the_same_bridges_that_bridgefu_builds(self):
        for how in ("layer", True):
            s = json.load(open(os.path.join(MAPS, "verdun.json")))
            s["bridges"] = how
            steps = {st.name: st for st in flow.build("verdun", s, DIRS, exists=lambda p: True)}
            bridgefu = [st for st in steps["map"].stages if st.program == "bridgefu"][0].args
            drawn = steps["chart"].stages[0].args
            self.assertEqual(drawn[drawn.index("--bridges") + 1], bridgefu[bridgefu.index("--bridges") + 1])

    def test_bridges_from_the_layer_are_made_after_the_painting_is_read_and_read_by_bridgefu(self):
        s = json.load(open(os.path.join(MAPS, "verdun.json")))
        s["bridges"] = "layer"
        steps = {st.name: st for st in flow.build("verdun", s, DIRS, exists=lambda p: True)}
        made = [st for st in steps["images"].stages if st.args[0] == "bridges"]
        self.assertEqual(len(made), 1)
        self.assertIn("--strokes", made[0].args)
        self.assertIn("--rails-mask", made[0].args)
        self.assertIn("--road-width", made[0].args)
        bridgefu = [st for st in steps["map"].stages if st.program == "bridgefu"][0]
        self.assertEqual(bridgefu.args[1], made[0].args[2])


class DetailStageTest(unittest.TestCase):
    MAT = "{\n\tdiffusemap m/ground\n\t{\n\t\ttexture aces/aerial_grass_detail\n\t\tscale.s 1\n\t}\n}\n"

    def test_a_material_without_one_gets_the_detail_stage_at_its_end(self):
        got = flow.with_detail_stage(self.MAT, "m", 4056)
        self.assertIn("\t\tdetail m/detail 4056\n", got)
        self.assertTrue(got.startswith(self.MAT[:-2]) and got.endswith("\t}\n}\n"))
        self.assertEqual(got.count("{"), 3)

    def test_a_material_with_its_own_is_left_and_the_stage_is_added_once(self):
        own = self.MAT[:-2] + "\t{\n\t\ttexture x\n\t\tdetail m/detail 99\n\t}\n}\n"
        self.assertEqual(flow.with_detail_stage(own, "m", 4056), own)
        once = flow.with_detail_stage(self.MAT, "m", 4056)
        self.assertEqual(flow.with_detail_stage(once, "m", 4056), once)
