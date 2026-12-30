"""acesmap's runner: stages of a step are a pipeline of in-process mains, and a stage that fails stops the build."""
import os
import sys
import types
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))

import acesmap  # noqa: E402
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
        acesmap.run_step(flow.Step("t", [flow.Stage("fakea", ["x"]), flow.Stage("fakeb", []), flow.Stage("fakec", [])]), sys.stderr)
        self.assertEqual(seen, ["ONE X two\n"])

    def test_a_stage_that_ends_badly_stops_the_step_and_standard_streams_are_back(self):
        out, inn = sys.stdout, sys.stdin
        module("fakea", lambda args: 3)
        module("fakeb", lambda args: self.fail("ran"))
        with self.assertRaises(acesmap.BuildError):
            acesmap.run_step(flow.Step("t", [flow.Stage("fakea", []), flow.Stage("fakeb", [])]), sys.stderr)
        self.assertIs(sys.stdout, out)
        self.assertIs(sys.stdin, inn)

    def test_a_stage_that_exits_is_a_failure(self):
        def quit_(args):
            raise SystemExit(2)
        module("fakea", quit_)
        with self.assertRaises(acesmap.BuildError):
            acesmap.run_step(flow.Step("t", [flow.Stage("fakea", [])]), sys.stderr)


if __name__ == "__main__":
    unittest.main()
