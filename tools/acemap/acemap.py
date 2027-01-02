#!/usr/bin/env python3
"""acemap MAP.xcf: a map's whole build, from its painting to its .map, its pictures and its charts, in one process.

    acemap src/aces/maps/cappy.xcf -o build/aces/maps/cappy.map

The settings are the .json beside the .xcf. The steps are flow.py's, in its order: each is today's tool, its module's own main(), called here with
the map text that the step before it wrote on its standard input, as a pipe does. The .xcf is only read. The images that the steps make for one
another live in a folder of the run's own, which is removed at the end (--keep leaves it, for looking into a fault).
Step 1 of docs/acemap: the tools are quetoo's, found by --tools, and nothing else about them has changed.
"""
import argparse
import importlib
import importlib.util
import io
import os
import re
import shutil
import sys
import tempfile
import time
import json

import threading
painted_lock = threading.Lock()

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import flow  # noqa: E402
import bsp as bspmod  # noqa: E402
import layers  # noqa: E402
import options  # noqa: E402

ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
def default_tools():
    """quetoo's src/tools beside this tree: a worktree `aces-data-<x>` finds `quetoo-<x>`, the twin made for it, and any other tree finds `quetoo`; ACEMAP_TOOLS overrides."""
    if os.environ.get("ACEMAP_TOOLS"):
        return os.path.abspath(os.environ["ACEMAP_TOOLS"])
    twin = os.path.basename(ROOT).replace("aces-data", "quetoo", 1) if os.path.basename(ROOT).startswith("aces-data-") else "quetoo"
    return os.path.normpath(os.path.join(ROOT, "..", twin, "src", "tools"))


DEFAULT_TOOLS = default_tools()


class BuildError(Exception):
    pass


def clean_map(path):
    """The root Makefile cleaned a .map's rounding (scripts/map-fu) before quemap read it; so does the compile that starts here."""
    spec = importlib.util.spec_from_file_location("map_fu", os.path.join(ROOT, "scripts", "map-fu", "map_fu.py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.clean_map(path)


def roughness(game, name):
    """The `roughness` of the map's ground material: the ground's canopy is painted that much shallower, so the two agree."""
    path = os.path.join(game, "textures", name, "ground.mat")
    if os.path.exists(path):
        for line in open(path):
            f = line.split()
            if len(f) > 1 and f[0] == "roughness":
                return f[1]
    return None


def own(args):
    """The few things that the Makefile did with a line of Python: `ruins SOURCE OUT` writes the manifest of the buildings' ruins alone."""
    if args[0] == "ruins":
        manifest = json.load(open(args[1]))
        manifest["buildings"] = [b for b in manifest["buildings"] if b["category"] == "ruin"]
        json.dump(manifest, open(args[2], "w"))
        return
    raise BuildError("acemap has no %r" % args[0])


RING_WATER_ALLOWED = 40.0  # the hectares of painted water in a border that no water brush is over, that a build lets pass (ringcheck.py); the tails of tapering rivers, which thin to a line that no box holds, are some 25 of Cappy's 40
PAINTED = None  # told of each picture of the grounds the moment it is in place: set by main, for quemap's early start


def tiles(args):
    """The map's grounds, in tiles: `args` are `--tile N`, then each picture's `terrainfu ground` arguments after a `--`.

    It is a program of its own, a fresh interpreter: the painter forks its workers, and a fork of this process, which has run other steps and so has threads
    of numpy's, scipy's and the painter's own about, may inherit a lock held for ever. It prints `written PATH` as each picture is in place."""
    import subprocess
    import terrainfu
    tools = os.path.dirname(os.path.dirname(os.path.abspath(terrainfu.__file__)))
    env = dict(os.environ, PYTHONPATH=os.pathsep.join([tools] + ([os.environ["PYTHONPATH"]] if os.environ.get("PYTHONPATH") else [])))
    proc = subprocess.Popen([sys.executable, "-m", "terrainfu", "tiles"] + list(args), stdout=subprocess.PIPE, text=True, env=env)
    for line in proc.stdout:
        if line.startswith("written "):
            if PAINTED:
                PAINTED(line[len("written "):].strip())
        else:
            sys.stderr.write(line)
            # the painter writes the detail map while it plans, and says only how long it took
            if PAINTED and re.search(r": detail map [0-9.]+ s", line):
                PAINTED("detail.png")
    rc = proc.wait()
    if rc:
        raise BuildError("terrainfu tiles ended with %r" % rc)


def call(program, args):
    """Runs one stage in this process, as its own program would run: its module's main, with `args`."""
    if program == "acemap":
        return own(args)
    if program == "tiles":
        return tiles(args)
    module = importlib.import_module(program)
    try:
        rc = module.main(args)
    except SystemExit as e:
        rc = e.code
    if rc not in (0, None):
        raise BuildError("%s %s ended with %r" % (program, " ".join(args[:1]) if program == "terrainfu" else "", rc))


def run_step(step, log, name=None):
    """A step's stages as a pipeline: each stage but the last writes the map text that the next reads. Where the step's map is to be in layers, the
    map that each stage left is shown to `layers.Marks` as it goes, and the layers are made of what it saw."""
    text = None
    marks = layers.Marks()
    stdin, stdout = sys.stdin, sys.stdout
    try:
        for i, stage in enumerate(step.stages):
            last = i == len(step.stages) - 1
            if i:
                sys.stdin = io.StringIO(text)
            if not last:
                sys.stdout = io.StringIO()
            started = time.time()
            try:
                call(stage.program, stage.args)
            finally:
                if len(step.stages) > 1:
                    print("acemap: %s: %s %s took %.1f s" % (step.name, stage.program, stage.args[0] if stage.program == "terrainfu" else "",
                                                          time.time() - started), file=log)
                if not last:
                    text = sys.stdout.getvalue()
                    sys.stdout = stdout
                sys.stdin = stdin
            if step.layers:
                if last:
                    with open(step.output) as f:
                        text = f.read()
                marks.stage(stage.layer, text)
    finally:
        sys.stdin, sys.stdout = stdin, stdout
    if step.layers:
        layers.apply_file(step.output, name, marks)


def main(argv=None):
    p = argparse.ArgumentParser(prog="acemap", description=__doc__.split("\n\n")[0])
    p.add_argument("xcf", help="the map's painting, <name>.xcf, with <name>.json beside it")
    p.add_argument("-o", "--output", help="the .map to write (default: build/aces/maps/<name>.map)")
    p.add_argument("--tools", default=DEFAULT_TOOLS, help="quetoo's src/tools, where terrainfu and the rest are (default: %(default)s)")
    p.add_argument("--game", default=os.path.join(ROOT, "target", "aces"), help="the game's folder, where the scenarios, models and textures are")
    p.add_argument("--steps", help="only these steps, a comma-separated list of their names")
    p.add_argument("--work", help="the folder for the run's images (default: a new temporary one, removed at the end)")
    p.add_argument("--keep", action="store_true", help="keep the run's folder")
    p.add_argument("--out", help="write the charts and the textures under this folder, as <out>/charts and <out>/textures, and not into the game's")
    p.add_argument("--pixels", type=int, default=None, help="the size of the map's ground, for a try (default: the map's `ground_pixels`, or %d); the ring's is not changed" % flow.GROUND_PIXELS)
    p.add_argument("--ring-pixels", type=int, default=flow.RING_PIXELS, help="the size of the ring's ground, for a try (default: %(default)s)")
    p.add_argument("--dry-run", action="store_true", help="print the steps and stop")
    a = p.parse_args(argv)

    xcf = os.path.abspath(a.xcf)
    name = os.path.splitext(os.path.basename(xcf))[0]
    src = os.path.dirname(xcf)
    settings = json.load(open(os.path.join(src, name + ".json")))
    game = os.path.abspath(a.game)
    a.pixels = a.pixels or settings.get("ground_pixels") or flow.GROUND_PIXELS
    if not a.dry_run and os.path.exists(os.path.join(game, "textures", name, "ground.mat")):
        # the painter writes the detail map for every map, so its ground material draws it: before the grounds and the BSP, which read the material
        mat = os.path.join(game, "textures", name, "ground.mat")
        old = open(mat).read()
        # only a ground painted in tiles writes the map: a stage named for a map that is never written draws nothing, and the check at the end refuses it
        new = flow.with_detail_stage(old, name, settings["size"]) if flow.paints_detail_map(settings, os.path.abspath(a.tools)) else old
        if new != old:
            with open(mat, "w") as f:
                f.write(new)
            print("acemap %s: the ground material had no detail stage; added one (texture aces/detail_ground, %s/detail %s)" % (name, name, settings["size"]), file=sys.stderr)
    os.environ.setdefault("MAP_MODEL_ROOT", game)  # mapfile.write_map gives each misc_model its model's bounds, mins and maxs
    output = os.path.abspath(a.output or os.path.join(ROOT, "build", "aces", "maps", name + ".map"))
    if os.path.basename(output) != name + ".map":
        p.error("the .map is named for the map: %s.map" % name)
    work = os.path.abspath(a.work) if a.work else tempfile.mkdtemp(prefix="acemap-")
    os.makedirs(work, exist_ok=True)
    out = os.path.abspath(a.out) if a.out else None
    dirs = flow.Dirs(game, work, os.path.dirname(output), src, os.path.join(out, "charts") if out else None,
                     os.path.join(out, "textures") if out else None)
    wanted = a.steps.split(",") if a.steps else None

    sys.path.insert(0, os.path.abspath(a.tools))
    try:
        options.check(name, settings)
        steps = flow.build(name, settings, dirs, roughness=roughness(game, name), pixels=a.pixels, ring_pixels=a.ring_pixels,
                           tiled=flow.wants_tiles(wanted))
    except ValueError as e:  # a setting that names nothing, or is not as it is to be written
        p.error(str(e))
    if wanted:
        unknown = set(wanted) - set(s.name for s in steps)
        if unknown:
            p.error("no such step: %s (the steps are %s)" % (", ".join(sorted(unknown)), ", ".join(s.name for s in steps)))
        # the map's pipeline reads the town image and the ruins' manifest, which are steps of their own
        if "map" in wanted:
            wanted += [n for n in ("town", "ruins") if n not in wanted]
        steps = [s for s in steps if s.name in wanted]
    if a.dry_run:
        for s in steps:
            print(s.name + ":", " | ".join(st.program + " " + " ".join(st.args[:1]) for st in s.stages))
        return 0

    os.makedirs(dirs.maps, exist_ok=True)
    for sub in (dirs.charts, dirs.textures):
        os.makedirs(os.path.join(sub, name), exist_ok=True)
    started = time.time()
    # the whole build into the game's own folders also compiles the map's BSP, beside the pictures: see bsp.py
    bsp = None
    if wanted is None and not out:
        bsp = bspmod.Bsp(name, game, dirs.maps, a.pixels, a.ring_pixels, dirs.textures, clean=clean_map)
    ok = False
    if bsp:
        def painted(path):
            """A picture of the grounds is in place: quemap may start once both summer pictures are."""
            if os.path.basename(path) in ("ground-summer.jpg", "ring-summer.jpg", "detail.png") and bsp.painted_now(os.path.basename(path)):
                with painted_lock:
                    bsp.start(sys.stderr)
        global PAINTED
        PAINTED = painted
    try:
        for step in steps:
            t, cpu = time.time(), sum(os.times()[:2])
            print("acemap %s: %s" % (name, step.name), file=sys.stderr)
            run_step(step, sys.stderr, name)
            wall = time.time() - t
            # the cores a step kept busy, on average: its processor seconds (this process's threads) over its wall seconds
            print("acemap %s: %s took %.0f s, %.1f cores" % (name, step.name, wall, (sum(os.times()[:2]) - cpu) / wall if wall > 0 else 0), file=sys.stderr)
            if bsp:
                try:
                    bsp.failed()
                except bspmod.BspError as e:
                    raise BuildError("%s: stopping the pictures" % e)
                if step.name == "chart" and bsp.ready():
                    bsp.start(sys.stderr)
                elif step.name in ("ground-summer", "ring-summer") and bsp.painted_now(step.name.split("-")[0] + "-summer.jpg"):
                    bsp.start(sys.stderr)
            if step.name == "map":
                atlas = os.path.join(work, "%s-standin.png" % name)
                shared = os.path.join(game, "textures", "aces", "buildings-standin.png")
                if os.path.exists(atlas) and not (os.path.exists(shared) and open(atlas, "rb").read() == open(shared, "rb").read()):
                    shutil.copyfile(atlas, shared)
        if bsp:
            bsp.start(sys.stderr)  # a run that was never to paint the summer pair compiles at its end
            bsp.finish(sys.stderr)
        if wanted is None and settings.get("ring_water") and os.path.exists(os.path.join(work, name + "-world-terrain.png")):
            # no water painted in the border without a water brush over it (ringcheck.py)
            import ringcheck
            total, found = ringcheck.check(output, os.path.join(work, name + "-world-terrain.png"), name, settings["size"], flow.RING_SIZE,
                                           settings.get("water") or "aces/water", os.path.join(work, name + "-ringcheck.png"))
            print("acemap %s: ringcheck: %.0f ha of painted water in the border with no water over it" % (name, total), file=sys.stderr)
            for ha, x0, x1, y0, y1 in found[:8]:
                print("acemap %s:   %4.0f ha  x %d .. %d  y %d .. %d" % (name, ha, x0, x1, y0, y1), file=sys.stderr)
            if total > RING_WATER_ALLOWED or (found and found[0][0] > max(RING_WATER_ALLOWED / 5.0, 1.0)):
                raise BuildError("water is painted in the border without a water brush over it: see above and %s-ringcheck.png in the run's folder" % name)
        if not wanted or any(n == "grounds" or n.startswith("ground-") for n in wanted):
            mat = os.path.join(dirs.textures or os.path.join(game, "textures"), name, "ground.mat")
            absent = flow.missing_detail_map(open(mat).read(), name, dirs.textures or os.path.join(game, "textures")) if os.path.exists(mat) else None
            if absent:
                raise BuildError("the ground material names the detail map %s, which the painter did not write" % absent)
        ok = True
    except (BuildError, bspmod.BspError) as e:
        print("acemap %s: %s" % (name, e), file=sys.stderr)
        return 1
    finally:
        if bsp and not ok:
            if bsp.process and bsp.process.poll() is None:
                print("acemap %s: stopping quemap (pid %d), as the build has failed" % (name, bsp.process.pid), file=sys.stderr)
            bsp.stop()
        if not a.keep and not a.work:
            shutil.rmtree(work, ignore_errors=True)
    print("acemap %s: done in %.0f s" % (name, time.time() - started), file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
