"""quemap's BSP of a map, started beside the pictures. It needs the .map and the dimensions of the ground's and the ring's diffuse pictures (quemap divides a face's
texture coordinates by them, face.c and patch.c, and uses nothing else of the picture), so it can run while the pictures are painted, once the .map and the chart are
made and the two pictures of summer, which it loads, are on disk at the size that this run paints them: those of the last build, or these, painted. The painter writes
a picture under another name and renames it, so that quemap reads a whole one or none. `quemap -zip` is the pk3's, and is the root Makefile's."""
import os
import re
import subprocess
import sys

from PIL import Image


class BspError(Exception):
    pass


def size_of(path):
    """The (width, height) of the picture at `path`, from its header alone, or None where there is none."""
    try:
        with Image.open(path) as image:
            return image.size
    except (OSError, ValueError):
        return None


def has_detail(path, name):
    """Whether the ground material at `path` has a detail stage, `detail <name>/detail SIZE`."""
    try:
        with open(path) as f:
            return re.search(r"^\s*detail\s+%s/detail\b" % re.escape(name), f.read(), re.M) is not None
    except OSError:
        return False


def missing_ground(text, name):
    """The map's own ground or ring material, if quemap's log says it failed to load it, else None: its faces' texture coordinates are then made for the wrong picture."""
    found = re.search(r"Failed to (?:resolve|add) (%s/(?:ground|ring))\b" % re.escape(name), text)
    return found.group(1) if found else None


class Bsp:
    """The compile of one map by quemap, run in the background by `start` and waited for by `finish`."""

    def __init__(self, name, game, maps, pixels, ring_pixels, textures, clean=None):
        self.name, self.game, self.maps, self.textures = name, game, maps, textures
        self.wanted = {"ground-summer.jpg": (pixels, pixels), "ring-summer.jpg": (ring_pixels, ring_pixels)}
        # a ground material with a detail stage names the detail map `<map>/detail`, which quemap lists in the BSP's assets: the painter writes it early in the run, and quemap must
        # not read the folder before it has, or the map's .mf and its pk3 leave it out. It is painted by this run, not the last: whatever is on disk is stale
        self.needs = {"detail.png"} if has_detail(os.path.join(textures, name, "ground.mat"), name) else set()
        self.clean = clean
        self.process = None
        self.painted = set()
        self.log = os.path.join(maps, name + ".log")

    def ready(self):
        """Whether the two pictures of summer are there at the size that this run paints them, and what this run paints first is painted."""
        return self.painted >= self.needs and all(size_of(os.path.join(self.textures, self.name, f)) == size for f, size in self.wanted.items())

    def painted_now(self, picture):
        """Notes that the run has painted `picture`, a file name of summer's: they are then of the size that was wanted."""
        self.painted.add(picture)
        return not self.process and self.painted >= set(self.wanted) | self.needs

    def start(self, log):
        """Starts quemap on the .map, unless it is started. Cleans the .map's rounding first, as the root Makefile did."""
        if self.process:
            return
        if self.clean:
            self.clean(os.path.join(self.maps, self.name + ".map"))
        root = os.path.dirname(self.game)
        work = os.path.dirname(self.maps)
        out = open(self.log, "w")
        command = "ulimit -s 65520; exec quemap -g %s -p %s -w %s -bsp maps/%s.map" % (os.path.basename(self.game), root, work, self.name)
        self.process = subprocess.Popen(["/bin/sh", "-c", command], stdout=out, stderr=subprocess.STDOUT)
        print("acemap %s: quemap -bsp started beside the pictures (pid %d), its log %s" % (self.name, self.process.pid, self.log), file=log)

    def failed(self):
        """Raises where quemap has already ended in failure; says nothing while it runs."""
        if self.process and self.process.poll() not in (None, 0):
            raise BspError("quemap ended with %d: see %s" % (self.process.returncode, self.log))

    def stop(self):
        """Ends the quemap that this run started, if it is still running."""
        if self.process and self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(30)
            except subprocess.TimeoutExpired:
                self.process.kill()

    def finish(self, log):
        """Waits for quemap, and refuses a BSP that it said was empty or that it ended with an error."""
        if not self.process:
            return
        print("acemap %s: waiting for quemap" % self.name, file=log)
        self.process.wait()
        self.failed()
        with open(self.log, errors="replace") as f:
            text = f.read()
        found = re.search(r"Empty map.*|ERROR.*", text)
        if found:
            raise BspError("quemap said %r: see %s" % (found.group(0)[:80], self.log))
        lost = missing_ground(text, self.name)
        if lost:
            raise BspError("quemap could not load %s, so it divided the ground's texture coordinates by a stand-in picture's size and not the ground's: see %s "
                           "(the map's ground.mat must be in the game's textures/%s/ before the compile)" % (lost, self.log, self.name))
