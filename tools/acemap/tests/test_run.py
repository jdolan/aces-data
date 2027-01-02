"""acemap's runner: stages of a step are a pipeline of in-process mains, and a stage that fails stops the build."""
import io
import os
import sys
import types
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

import acemap  # noqa: E402
import flow  # noqa: E402
import layers  # noqa: E402


def module(name, main):
    m = types.ModuleType(name)
    m.main = main
    sys.modules[name] = m
    return m


class RunTest(unittest.TestCase):
    def tearDown(self):
        for n in ("fakea", "fakeb", "fakec"):
            sys.modules.pop(n, None)

    def test_a_stage_reads_what_the_one_before_it_wrote(self):
        seen = []
        module("fakea", lambda args: print("one " + " ".join(args)) or 0)
        module("fakeb", lambda args: print(sys.stdin.read().upper().strip() + " two") or 0)

        def last(args):
            seen.append(sys.stdin.read())
            return 0
        module("fakec", last)
        acemap.run_step(flow.Step("t", [flow.Stage("fakea", ["x"]), flow.Stage("fakeb", []), flow.Stage("fakec", [])]), sys.stderr)
        self.assertEqual(seen, ["ONE X two\n"])

    def test_a_stage_that_ends_badly_stops_the_step_and_standard_streams_are_back(self):
        out, inn = sys.stdout, sys.stdin
        module("fakea", lambda args: 3)
        module("fakeb", lambda args: self.fail("ran"))
        with self.assertRaises(acemap.BuildError):
            acemap.run_step(flow.Step("t", [flow.Stage("fakea", []), flow.Stage("fakeb", [])]), sys.stderr)
        self.assertIs(sys.stdout, out)
        self.assertIs(sys.stdin, inn)

    def test_a_stage_that_exits_is_a_failure(self):
        def quit_(args):
            raise SystemExit(2)
        module("fakea", quit_)
        with self.assertRaises(acemap.BuildError):
            acemap.run_step(flow.Step("t", [flow.Stage("fakea", [])]), sys.stderr)


if __name__ == "__main__":
    unittest.main()


TOOLS = acemap.DEFAULT_TOOLS


@unittest.skipUnless(os.path.exists(os.path.join(TOOLS, "terrainfu")), "quetoo's tools are not beside this repository")
class OptionsTest(unittest.TestCase):
    def setUp(self):
        sys.path.insert(0, TOOLS)
        import options
        self.options = options

    def tearDown(self):
        sys.path.remove(TOOLS)

    def test_a_name_the_tool_has_is_accepted_in_every_form(self):
        self.options.check("m", {"ground": {"cell": 184, "preset": "picardy", "front_relief": 3.55}, "roads": {"road_width": [6, 8]},
                                 "buildings": {"village": [[1, 2], [3, 4]]}, "terrain": {"shore_width": 6}, "keys": {"key": [["a", 1]]}})

    def test_a_name_it_does_not_have_is_refused_with_the_nearest(self):
        with self.assertRaises(self.options.OptionsError) as e:
            self.options.check("m", {"ground": {"cell": 184, "front_relieff": 3}})
        self.assertIn('m.json: "ground" has no option "front_relieff" in terrainfu ground; did you mean "front_relief"?', str(e.exception))

    def test_a_command_line_is_refused(self):
        with self.assertRaises(self.options.OptionsError) as e:
            self.options.check("m", {"ground": "--cell 184"})
        self.assertIn("named values", str(e.exception))

    def test_a_base_above_zero_is_refused_where_the_skin_stands_models_at_zero(self):
        with self.assertRaises(self.options.OptionsError) as e:
            self.options.check("m", {"skin": True, "terrain": {"base": 36}})
        self.assertIn("would leak", str(e.exception))
        self.options.check("m", {"skin": True, "terrain": {"base": -64}})
        self.options.check("m", {"terrain": {"base": 36}})

    def test_every_map_in_the_repository_is_accepted(self):
        import json
        maps = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(HERE))), "src", "aces", "maps")
        for name in ("cappy", "verdun", "argonne", "vosges", "flanders", "st-mihiel", "london", "grappa"):
            self.options.check(name, json.load(open(os.path.join(maps, name + ".json"))))


@unittest.skipUnless(os.path.exists(os.path.join(TOOLS, "terrainfu")), "quetoo's tools are not beside this repository")
class DetailMapTest(unittest.TestCase):
    def test_only_a_ground_painted_in_tiles_has_a_detail_map(self):
        import json
        maps = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(HERE))), "src", "aces", "maps")
        got = {n: flow.paints_detail_map(json.load(open(os.path.join(maps, n + ".json"))), TOOLS) for n in ("cappy", "london")}
        # London's ground is painted in tiles since its quay and shore presets run on a window (its bake writes textures/london/detail.png)
        self.assertEqual(got, {"cappy": True, "london": True})

    def test_a_material_that_names_a_map_that_is_not_there_is_named(self):
        import tempfile
        mat = "{\n\tdiffusemap m/ground\n\t{\n\t\ttexture aces/detail_ground\n\t\tdetail m/detail 1000\n\t}\n}\n"
        with tempfile.TemporaryDirectory() as t:
            self.assertEqual(flow.missing_detail_map(mat, "m", t), os.path.join(t, "m", "detail.png"))
            os.makedirs(os.path.join(t, "m"))
            open(os.path.join(t, "m", "detail.png"), "wb").close()
            self.assertIsNone(flow.missing_detail_map(mat, "m", t))
        self.assertIsNone(flow.missing_detail_map("{\n\tdiffusemap m/ground\n}\n", "m", "/nonexistent"))


class LayersTest(unittest.TestCase):
    MAP = ('// Game: Quetoo\n// Format: Quake3 (Valve)\n// entity 0\n{\n"classname" "worldspawn"\n"message" "m"\n'
           '// brush 0\n{\n( 0 0 0 ) ( 1 0 0 ) ( 0 1 0 ) m/ground [ 1 0 0 0 ] [ 0 -1 0 0 ] 0 1 1\n}\n'
           '// brush 1\n{\n( 0 0 0 ) ( 1 0 0 ) ( 0 1 0 ) aces/buildings-standin [ 1 0 0 0 ] [ 0 -1 0 0 ] 0 1 1\n}\n'
           '// brush 2\n{\n( 0 0 0 ) ( 1 0 0 ) ( 0 1 0 ) common/caulk [ 1 0 0 0 ] [ 0 -1 0 0 ] 0 1 1\n( 0 0 0 ) ( 1 0 0 ) ( 0 1 0 ) m/ring [ 1 0 0 0 ] [ 0 -1 0 0 ] 0 1 1\n}\n}\n'
           '// entity 1\n{\n"classname" "info_null"\n}\n'
           '// entity 2\n{\n"classname" "misc_model"\n"model" "models/mapobjects/buildings/shed/shed.obj"\n}\n'
           '// entity 3\n{\n"classname" "func_wall"\n// brush 0\n{\n( 0 0 0 ) ( 1 0 0 ) ( 0 1 0 ) aces/bridge-road [ 1 0 0 0 ] [ 0 -1 0 0 ] 0 1 1\n}\n}\n'
           '// entity 4\n{\n"classname" "misc_model"\n"model" "models/mapobjects/rails/m/a.obj"\n}\n')

    def marks(self):
        """What the stages of the pipeline would have left: each made the map as far as its own, so the text is cut short."""
        marks = layers.Marks()
        brush = lambda n: self.MAP.split("// brush %d\n" % n)[1].split("\n}\n")[0] + "\n}\n"
        head = self.MAP[:self.MAP.index("// brush 0")]

        def upto(brushes, entities):
            text = head + "".join("// brush %d\n%s" % (n, brush(n)) for n in range(brushes)) + "}\n"
            chunks = self.MAP.split("// entity ")
            return text + "".join("// entity " + chunks[1 + n] for n in range(1, entities))
        for layer, brushes, entities in [("terrain", 1, 2), ("buildings", 2, 3), ("bridges", 2, 4), ("rails", 2, 5), ("ring", 3, 5)]:
            marks.stage(layer, upto(brushes, entities))
        return marks

    def test_brushes_go_to_their_layers_in_the_order_they_were_in_and_entities_say_theirs(self):
        text = layers.apply(self.MAP, "m", self.marks())
        entities, _ = layers.split(text.splitlines(keepends=True))
        names = [(layers.value(k, "classname"), layers.value(k, "_tb_name"), len(b)) for _, k, b in entities]
        self.assertEqual(names[:4], [("worldspawn", None, 0), ("func_group", "terrain", 1), ("func_group", "buildings", 1), ("func_group", "ring", 1)])
        self.assertEqual([n for n in names[4:] if n[0] == "func_group"], [("func_group", "bridges", 0), ("func_group", "rails", 0)])
        by = {layers.value(k, "classname") + (layers.value(k, "model") or ""): layers.value(k, "_tb_layer") for _, k, _ in entities[1:] if layers.value(k, "_tb_layer")}
        self.assertEqual(by["misc_modelmodels/mapobjects/buildings/shed/shed.obj"], layers.ID["buildings"])
        self.assertEqual(by["misc_modelmodels/mapobjects/rails/m/a.obj"], layers.ID["rails"])
        self.assertEqual(by["func_wall"], layers.ID["bridges"])
        self.assertEqual(by["info_null"], layers.ID["terrain"])

    def test_the_files_own_comments_are_kept(self):
        self.assertTrue(layers.apply(self.MAP, "m", self.marks()).startswith("// Game: Quetoo\n// Format: Quake3 (Valve)\n// entity 0\n"))

    def test_it_is_done_once(self):
        once = layers.apply(self.MAP, "m", self.marks())
        self.assertEqual(layers.apply(once, "m", self.marks()), once)


class BspTest(unittest.TestCase):
    """quemap's BSP, beside the pictures: when it may start, and what it refuses."""

    def make(self, pixels=8, ring=8, sizes=None):
        import bsp
        import tempfile
        from PIL import Image
        base = tempfile.mkdtemp()
        os.makedirs(os.path.join(base, "textures", "m"))
        os.makedirs(os.path.join(base, "build", "aces", "maps"))
        for picture, size in (sizes or {}).items():
            Image.new("RGB", (size, size)).save(os.path.join(base, "textures", "m", picture))
        return bsp.Bsp("m", os.path.join(base, "target", "aces"), os.path.join(base, "build", "aces", "maps"), pixels, ring, os.path.join(base, "textures"))

    def test_it_starts_when_the_pictures_of_summer_are_there_at_the_size_that_will_be_painted(self):
        self.assertTrue(self.make(sizes={"ground-summer.jpg": 8, "ring-summer.jpg": 8}).ready())
        self.assertFalse(self.make(sizes={"ground-summer.jpg": 8}).ready())
        self.assertFalse(self.make(sizes={"ground-summer.jpg": 8, "ring-summer.jpg": 4}).ready())

    def test_otherwise_it_starts_when_both_are_painted(self):
        b = self.make()
        self.assertFalse(b.painted_now("ground-summer.jpg"))
        self.assertTrue(b.painted_now("ring-summer.jpg"))

    def test_an_empty_map_or_an_error_in_its_log_is_refused(self):
        import bsp
        import subprocess
        b = self.make()
        for line in ("Empty map: no point entity in the air", "ERROR: broke"):
            with open(b.log, "w") as f:
                f.write("fine\n" + line + "\n")
            b.process = subprocess.Popen(["/usr/bin/true"])
            with self.assertRaises(bsp.BspError):
                b.finish(io.StringIO())

    def test_a_failed_quemap_is_reported(self):
        import bsp
        import subprocess
        b = self.make()
        b.process = subprocess.Popen(["/usr/bin/false"])
        b.process.wait()
        with self.assertRaises(bsp.BspError):
            b.failed()
