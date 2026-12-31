"""The flow's commands for Cappy and Verdun against what `make -n -B <map>` prints for them (tests/golden), run in src/aces/maps of aces-data with
TOOLS=../../../../quetoo/src/tools PYTHON=python3. The order of the steps is not compared, only what each is: the Makefile orders them by what each needs."""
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


def golden(name):
    """The pipelines in a `make -n` listing, as lists of (program, args): shared textures (`--paint`), mkdir, touch, cp and the rest left out."""
    out = []
    with open(os.path.join(HERE, "golden", name + "-make-n.txt")) as f:
        text = f.read().replace("\\\n", " ")
    for line in text.split("\n"):
        line = line.strip()
        if line.startswith("set -o pipefail; "):
            line = line[len("set -o pipefail; "):]
        if "python3" not in line.split(" ")[0:2] and not line.startswith("PYTHONPATH="):
            continue
        tokens = shlex.split(line)
        if tokens[:2] == ["python3", "-c"]:
            # the manifest of the buildings' ruins alone
            out.append([("acemap", ["ruins", tokens[-2], tokens[-1]])])
            continue
        stages, cur = [], []
        for t in tokens + ["|"]:
            if t == "|":
                if cur and cur[0].startswith("PYTHONPATH="):
                    cur = cur[1:]
                assert cur[0] == "python3", cur
                if cur[1] == "-m":
                    stages.append((cur[2], cur[3:]))
                else:
                    stages.append((os.path.basename(cur[1])[:-3], cur[2:]))
                cur = []
            else:
                cur.append(t)
        if stages[0][1][:1] == ["--paint"]:
            continue
        out.append([(p, a) for p, a in stages])
    return out


def ours(name):
    s = json.load(open(os.path.join(MAPS, name + ".json")))
    s.pop("layers", None)  # the old Makefile has no such step
    if name == "verdun":
        # its water, rails and bridges are the painting's layers now; the old Makefile read the planner's, `terrainfu railgrade` and the bridges file
        s.pop("xcf", None)
        s["bridges"], s["rails_grade"] = True, True
        s["terrain"] = dict(s["terrain"], water_river_depth=5)
        s["terrain"].pop("water_depth")
    if name == "cappy":
        # the same: its water (two layers, one scale), bridges and the cuttings at its viaduct are the painting's layers now; the old Makefile read the planner's and the
        # bridges file, at a heightmap of 1024 pixels
        s["xcf"] = {"heightmap_pixels": 1024}
        s["bridges"] = True
        s.pop("rails_grade")
        s["water_streams"] = True
        s["terrain"] = {k: v for k, v in s["terrain"].items() if k != "water_depth"}
    if name in ("argonne", "vosges"):
        # its water and bridges are the painting's layers too: the old Makefile read the planner's, and the bridges file
        s["xcf"] = {"heightmap_pixels": 4096}
        s["bridges"] = True
        s["terrain"] = dict({k: v for k, v in s["terrain"].items() if k != "water_depth"}, water_river_depth=5)
    game = os.path.join(MAPS, DIRS.game)
    roughness = None
    mat = os.path.join(game, "textures", name, "ground.mat")
    for line in open(mat):
        f = line.split()
        if len(f) > 1 and f[0] == "roughness":
            roughness = f[1]
    steps = flow.build(name, s, DIRS, exists=lambda p: os.path.exists(os.path.join(MAPS, p)), roughness=roughness, tiled=False)
    return [[(st.program, without_new(without_bridges(st.args))) for st in step.stages] for step in steps]


def without_bridges(args):
    # the old Makefile's chart didn't draw the bridges, so its golden steps don't name them
    if args[0] != "chart" or "--bridges" not in args:
        return args
    i = args.index("--bridges")
    return args[:i] + args[i + 2:]


def without_new(args):
    # the detail map and the borders' lines are the painter's new outputs, which the old Makefile did not make, and the bridges' file is what it clears the roads' paint
    # from under them by
    out, skip = [], False
    for a in args:
        if skip:
            skip = False
        elif a in ("--detail-image", "--borders-dat") or (a == "--bridges" and args[0] == "ground"):
            skip = True
        else:
            out.append(a)
    return out


def flat(pipelines):
    # the stages of a pipeline in any order: acemap runs the stand-ins right after the buildings, where the old Makefile ran them after the bridges and rails;
    # that the .map is byte for byte the same is proved by making it, not by this test
    return sorted(repr(sorted(p, key=repr)) for p in pipelines)


class FlowTest(unittest.TestCase):
    def check(self, name):
        want, got = golden(name), ours(name)
        # the .map's pipeline names terrainfu's subcommand first, as make does
        self.assertEqual(len(want), len(got), "steps")
        for w, g in zip(flat(want), flat(got)):
            self.assertEqual(w, g)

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
