"""acemap's runner: stages of a step are a pipeline of in-process mains, and a stage that fails stops the build."""
import os
import sys
import types
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

import acemap  # noqa: E402
import flow  # noqa: E402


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

    def test_every_map_in_the_repository_is_accepted(self):
        import json
        maps = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(HERE))), "src", "aces", "maps")
        for name in ("cappy", "verdun", "argonne", "vosges", "flanders", "st-mihiel", "london", "grappa"):
            self.options.check(name, json.load(open(os.path.join(maps, name + ".json"))))
