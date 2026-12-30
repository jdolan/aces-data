#!/usr/bin/env python3
"""retrofit.py: the one-time tool that moves a map's earthworks out of the build and into the painting: a map's .xcf is the truth for its ground, and acemap does no earthworks.

    retrofit.py dump  FILE.xcf DIR          every layer of the file as raw 8-bit RGBA, DIR/NN-name.rgba, for comparing two files
    retrofit.py water FILE.xcf WATER.npz OUT.xcf --land LAND.png --size 12000 --z-range 0 400

`water` writes a NEW file (never over the source), 16 bits a channel, in which
  `heightmap`   is the ground as the build has it (LAND.png: the heightmap as `terrainfu xcf` makes it, smoothed, resampled to the layer's pixels), and where there is
                water, the water's surface that `plan_water` found (WATER.npz, from aces-sources/tools/maps/capture_water.py);
  `water`       has its opacity, today's taper, (blue - threshold) / (1 - threshold): the depth below the surface is the opacity times the map's depth;
and every other layer is as it was, pixel for pixel at 8 bits (`dump` both files and compare).
The railways' and the roads' earthworks are not here: they go to layers of their own (`heightmap-rails`, `heightmap-roads`), after the water.
"""
import argparse
import os
import sys
import tempfile

import numpy as np

sys.path.insert(0, os.path.expanduser("~/Coding/quetoo-paint/src/tools"))
from terrainfu.xcf import run_gimp  # noqa: E402

DUMP = r'''
import os
import re
import gi
gi.require_version("Gimp", "3.0")
gi.require_version("Gegl", "0.4")
from gi.repository import Gegl, Gimp, Gio

out = os.environ["RETRO_OUT"]
image = Gimp.file_load(Gimp.RunMode.NONINTERACTIVE, Gio.File.new_for_path(os.environ["RETRO_XCF"]))
lines = ["%d %d %s" % (image.get_width(), image.get_height(), image.get_precision().value_nick)]
for number, layer in enumerate(image.get_layers()):
  buffer = layer.get_buffer()
  rect = buffer.get_extent()
  data = buffer.get(rect, 1.0, "R'G'B'A u8", Gegl.AbyssPolicy.NONE)
  name = "%02d-%s" % (number, re.sub("[^a-z0-9-]", "_", layer.get_name().lower()))
  with open(os.path.join(out, name + ".rgba"), "wb") as f:
    f.write(bytes(data))
  lines.append("%s %d %d %d %d %.1f %s" % (name, rect.width, rect.height, layer.get_offsets()[1], layer.get_offsets()[2], layer.get_opacity(),
                                          layer.get_mode().value_nick))
with open(os.path.join(out, "layers.txt"), "w") as f:
  f.write("\n".join(lines) + "\n")
with open(os.path.join(out, "done"), "w") as f:
  f.write("done")
Gimp.quit()
'''

WRITE = r'''
import os
import gi
gi.require_version("Gimp", "3.0")
gi.require_version("Gegl", "0.4")
from gi.repository import Gegl, Gimp, Gio

directory = os.environ["RETRO_DIR"]
image = Gimp.file_load(Gimp.RunMode.NONINTERACTIVE, Gio.File.new_for_path(os.environ["RETRO_XCF"]))
image.convert_precision(Gimp.Precision.U16_NON_LINEAR)
for layer in image.get_layers():
  name = layer.get_name()
  path = os.path.join(directory, name + ".rgba16")
  if os.path.exists(path):
    rect = layer.get_buffer().get_extent()
    with open(path, "rb") as f:
      data = f.read()
    buffer = layer.get_buffer()
    buffer.set(Gegl.Rectangle.new(0, 0, rect.width, rect.height), "R'G'B'A u16", data)
    buffer.flush()
    layer.update(0, 0, rect.width, rect.height)
# new layers, named in RETRO_NEW, from DIRECTORY/<name>.rgba16: each goes just above `heightmap`, so that the first named lies the lowest
base = [l for l in image.get_layers() if l.get_name() == "heightmap"][0]
for name in [n for n in os.environ.get("RETRO_NEW", "").split(",") if n]:
  width, height = base.get_width(), base.get_height()
  layer = Gimp.Layer.new(image, name, width, height, Gimp.ImageType.RGBA_IMAGE, 100.0, Gimp.LayerMode.NORMAL)
  position = 0 if name == "bridges" else [i for i, l in enumerate(image.get_layers()) if l.get_name() == "heightmap"][0]
  image.insert_layer(layer, None, position)
  with open(os.path.join(directory, name + ".rgba16"), "rb") as f:
    data = f.read()
  buffer = layer.get_buffer()
  buffer.set(Gegl.Rectangle.new(0, 0, width, height), "R'G'B'A u16", data)
  buffer.flush()
  layer.update(0, 0, width, height)
Gimp.file_save(Gimp.RunMode.NONINTERACTIVE, image, Gio.File.new_for_path(os.environ["RETRO_OUT"]), None)
with open(os.path.join(directory, "done"), "w") as f:
  f.write("done")
Gimp.quit()
'''


def dump(xcf, out):
    os.makedirs(out, exist_ok=True)
    run_gimp(DUMP, dict(RETRO_XCF=os.path.abspath(xcf), RETRO_OUT=out), out, 900)
    layers = {}
    with open(os.path.join(out, "layers.txt")) as f:
        head = f.readline().split()
        for line in f:
            name, w, h, ox, oy, opacity, mode = line.split()
            layers[name] = dict(width=int(w), height=int(h), offset=(int(ox), int(oy)), opacity=float(opacity), mode=mode)
    return head, layers


def load_dump(out, name, info):
    return np.fromfile(os.path.join(out, name + ".rgba"), np.uint8).reshape(info["height"], info["width"], 4)


def prepare(plan_file, land_file, z_low, z_high):
    """The pixels of the two layers: the ground with the water's surface in it, as 16-bit values, and the water's opacity, as 16-bit values, with what they were
    made from."""
    from scipy import ndimage
    plan = np.load(plan_file)
    blue, level, threshold = plan["blue"], plan["level"], float(plan["threshold"])
    n = blue.shape[0]
    # the ground as the build makes it from the layer `heightmap`: the mean of each 2 x 2 block, blurred by a pixel of that (the steps that 8 bits leave in a slope),
    # which the airfields' layer above it is then laid over, as it is by the painting itself
    from terrainfu.xcf import smooth
    raw = np.fromfile(land_file, np.uint8).reshape(n, n, 4).astype(np.float64)
    gray = raw[..., :3].mean(axis=-1) / 255.0 * raw[..., 3] / 255.0
    land = np.clip(smooth(gray.reshape(n // 2, 2, n // 2, 2).mean(axis=(1, 3)), 1.0), 0.0, 1.0)
    m = land.shape[0]
    # the corner pixels' centers lie on the extent's edge, as the terrain reads the image: so pixel i of n is at i * (m - 1) / (n - 1) of the smaller
    index = np.arange(n) * (m - 1) / (n - 1)
    rows, cols = np.meshgrid(index, index, indexing="ij")
    ground = ndimage.map_coordinates(land, [rows, cols], order=1, mode="nearest")
    wet = blue > threshold
    surface = np.where(wet, (level - z_low) / (z_high - z_low), ground)
    if (surface[wet] < 0).any() or (surface > 1).any():
        raise SystemExit("retrofit: the water's surface lies outside the z range")
    from toolcommon import blue_depth
    taper = blue_depth(blue, threshold)
    return dict(value=np.round(surface * 65535).astype(np.uint16), alpha=np.round(taper * 65535).astype(np.uint16), wet=wet, ground=ground, taper=taper,
                blue=blue, level=level, threshold=threshold, land=land, bed=plan["bed"], river_depth=float(plan["river_depth"]), fine=float(plan["fine"]))


def layers_of_earthworks(made, rails, size, z_low, z_high):
    """The rails' earthworks as railgrade makes them from the ground that the layers hold, and the roads' ramps apart: {layer: (16-bit value, mask)}, at the layers'
    pixels. `rails` is (the railway's `_rails.ent`, the terrain map's roads as booleans). Each is the graded ground where it differs from the ground, resampled as the
    base was, and a pixel beyond for the bilinear reading."""
    from scipy import ndimage
    from terrainfu import railgrade
    from terrainfu.rails import read
    ent, roads = rails
    n = made["value"].shape[0]
    land = made["land"]
    m = land.shape[0]
    z = z_low + (z_high - z_low) * land
    lines = read(ent, size)
    bed = railgrade.grade(z, size, lines, roads, ramps=False)[0]
    full = railgrade.grade(z, size, lines, roads)[0]
    index = np.arange(n) * (m - 1) / (n - 1)
    rows, cols = np.meshgrid(index, index, indexing="ij")
    near = np.rint(index).astype(int)

    def lift(grid):
        return np.round(np.clip((ndimage.map_coordinates(grid, [rows, cols], order=1, mode="nearest") - z_low) / (z_high - z_low), 0, 1) * 65535).astype(np.uint16)

    def where(moved):
        wide = moved[near][:, near]
        return ndimage.binary_dilation(wide, structure=np.ones((3, 3), dtype=bool))
    rails_moved = bed != z
    roads_moved = (full != bed) & ~rails_moved
    return {"heightmap-rails": (lift(bed), where(rails_moved)), "heightmap-roads": (lift(full), where(roads_moved)),
            "grids": (z, bed, full)}


def quantise(value, step):
    """16-bit values rounded to a multiple of `step`, so that the file's lowest bits are not noise: monotone, so that a surface that ran downhill still does."""
    if step <= 1:
        return value.astype(np.uint16)
    return np.minimum(np.round(value / step) * step, 65535).astype(np.uint16)


def airfield_layer(dump_file, graded_file, n, z_low, z_high, grow=4):
    """The layer `heightmap-airfields` as it is repainted: the ground as the build has it (the graded heightmap, 16 bits, at its own pixels, resampled to the layer's)
    wherever the old layer had any opacity and `grow` pixels beyond, fully opaque, and transparent elsewhere. Returns (16-bit values, mask)."""
    from PIL import Image
    from scipy import ndimage
    old = np.fromfile(dump_file, np.uint8).reshape(n, n, 4)
    mask = ndimage.binary_dilation(old[..., 3] > 0, structure=np.ones((3, 3), dtype=bool), iterations=grow)
    graded = np.asarray(Image.open(graded_file)).astype(np.float64) / 65535.0
    m = graded.shape[0]
    index = np.arange(n) * (m - 1) / (n - 1)
    rows, cols = np.meshgrid(index, index, indexing="ij")
    ground = ndimage.map_coordinates(graded, [rows, cols], order=1, mode="nearest")
    return np.round(ground * 65535).astype(np.uint16), mask


def water(xcf, plan_file, out, land_file, size, z_low, z_high, work, rails=None, airfields=None, step=1, base_step=0, bridges=None):
    """Writes the new .xcf. Returns what it put in the two layers, for the measurements."""
    made = prepare(plan_file, land_file, z_low, z_high)
    value, alpha = made["value"], made["alpha"]
    n = value.shape[0]
    os.makedirs(work, exist_ok=True)
    gray = np.empty((n, n, 4), np.uint16)
    gray[..., 0] = gray[..., 1] = gray[..., 2] = quantise(value, base_step or step)
    gray[..., 3] = 65535
    gray.tofile(os.path.join(work, "heightmap.rgba16"))
    paint = np.zeros((n, n, 4), np.uint16)
    paint[..., 2] = np.where(alpha > 0, 65535, 0)
    paint[..., 3] = alpha
    paint.tofile(os.path.join(work, "water.rgba16"))
    new = []
    if rails:
        made["rails"] = layers_of_earthworks(made, rails, size, z_low, z_high)
        for name in ("heightmap-roads", "heightmap-rails"):  # the one named first lies the lowest, and rails lie above roads
            value, mask = made["rails"][name]
            if mask.any():
                pixels = np.zeros((n, n, 4), np.uint16)
                pixels[..., 0] = pixels[..., 1] = pixels[..., 2] = np.where(mask, quantise(value, step), 0)
                pixels[..., 3] = np.where(mask, 65535, 0)
                pixels.tofile(os.path.join(work, name + ".rgba16"))
                new.append(name)
    if bridges:
        from terrainfu import bridges as bridge_module
        stroke = bridge_module.paint(bridge_module.read(bridges), size, n)
        pixels = np.zeros((n, n, 4), np.uint16)
        pixels[..., 0] = pixels[..., 1] = pixels[..., 2] = 0
        pixels[..., 3] = np.round(stroke * 65535)
        pixels.tofile(os.path.join(work, "bridges.rgba16"))
        new.append("bridges")
    if airfields:
        value, mask = airfield_layer(airfields[0], airfields[1], n, z_low, z_high)
        pixels = np.zeros((n, n, 4), np.uint16)
        pixels[..., 0] = pixels[..., 1] = pixels[..., 2] = np.where(mask, quantise(value, step), 0)
        pixels[..., 3] = np.where(mask, 65535, 0)
        pixels.tofile(os.path.join(work, "heightmap-airfields.rgba16"))
        made["airfields"] = (value, mask)
    run_gimp(WRITE, dict(RETRO_XCF=os.path.abspath(xcf), RETRO_DIR=work, RETRO_OUT=os.path.abspath(out), RETRO_NEW=",".join(new)), work, 1800)
    return made


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="command", required=True)
    d = sub.add_parser("dump")
    d.add_argument("xcf")
    d.add_argument("out")
    w = sub.add_parser("water")
    w.add_argument("xcf")
    w.add_argument("plan")
    w.add_argument("out")
    w.add_argument("--land", required=True, help="the dump of the layer `heightmap`: DIR/NN-heightmap.rgba")
    w.add_argument("--size", type=float, required=True)
    w.add_argument("--z-range", type=float, nargs=2, required=True)
    w.add_argument("--work", default=None)
    w.add_argument("--rails", help="the railway's _rails.ent: its earthworks and the roads' ramps become the layers heightmap-rails and heightmap-roads")
    w.add_argument("--airfields", nargs=2, metavar=("DUMP", "GRADED"), help="repaints the layer heightmap-airfields: its old dump (NN-heightmap-airfields.rgba) and the graded heightmap png")
    w.add_argument("--step", type=int, default=1, help="rounds the heights to a multiple of this many 16-bit counts (3 is 0.018 units over 400)")
    w.add_argument("--base-step", type=float, default=0, help="the same for the layer heightmap alone, whose size in the file is most of it (163.84 is a quarter unit over 400, which a water level is already a multiple of)")
    w.add_argument("--bridges", help="the map's <map>-bridges.json: its decks are painted as strokes into a new layer `bridges`, at the top of the stack")
    w.add_argument("--roads", help="the terrain map (red: the roads), for the ramps")
    a = p.parse_args(argv)
    if a.command == "dump":
        head, layers = dump(a.xcf, a.out)
        print(head)
        for name, info in layers.items():
            print(name, info)
        return 0
    work = a.work or tempfile.mkdtemp(prefix="retrofit-")
    rails = None
    if a.rails:
        from PIL import Image
        rails = (a.rails, np.asarray(Image.open(a.roads).convert("RGB").getchannel("R")) > 127)
    water(a.xcf, a.plan, a.out, a.land, a.size, a.z_range[0], a.z_range[1], work, rails, a.airfields, a.step, a.base_step, a.bridges)
    print("wrote", a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
