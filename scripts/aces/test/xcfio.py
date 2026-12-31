#!/usr/bin/env python3
"""xcfio.py: every layer of an .xcf as u16 RGBA arrays, and the reverse.
  dump(xcf, directory) -> [(name, mode, opacity)] top of the stack first; files <directory>/<name>.rgba16 (a layer's mask is applied)
  pack(layers, n, out, directory): a new n x n 16-bit image of `layers` (names top first), each read from <directory>/<name>.rgba16"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.expanduser("~/Coding/quetoo-paint/src/tools"))
from terrainfu.xcf import run_gimp

DUMP = r'''
import os
import gi
gi.require_version("Gimp", "3.0")
gi.require_version("Gegl", "0.4")
from gi.repository import Gegl, Gimp, Gio
out = os.environ["X_OUT"]
image = Gimp.file_load(Gimp.RunMode.NONINTERACTIVE, Gio.File.new_for_path(os.environ["X_XCF"]))
lines = ["%d %s" % (image.get_width(), image.get_precision().value_nick)]
for layer in image.get_layers():
  if layer.get_mask() is not None:
    layer.remove_mask(Gimp.MaskApplyMode.APPLY)
  rect = layer.get_buffer().get_extent()
  if (rect.width, rect.height) != (image.get_width(), image.get_height()):
    raise RuntimeError("layer %s is not the whole image" % layer.get_name())
  data = layer.get_buffer().get(rect, 1.0, "R'G'B'A u16", Gegl.AbyssPolicy.NONE)
  with open(os.path.join(out, layer.get_name() + ".rgba16"), "wb") as f:
    f.write(bytes(data))
  lines.append("%s %s %.1f" % (layer.get_name(), layer.get_mode().value_nick, layer.get_opacity()))
with open(os.path.join(out, "layers.txt"), "w") as f:
  f.write("\n".join(lines) + "\n")
with open(os.path.join(out, "done"), "w") as f:
  f.write("done")
Gimp.quit()
'''

PACK = r'''
import os
import gi
gi.require_version("Gimp", "3.0")
gi.require_version("Gegl", "0.4")
from gi.repository import Gegl, Gimp, Gio
n = int(os.environ["X_N"])
names = os.environ["X_LAYERS"].split(",")   # top first
directory = os.environ["X_DIR"]
image = Gimp.Image.new(n, n, Gimp.ImageBaseType.RGB)
image.convert_precision(Gimp.Precision.U16_NON_LINEAR)
for name in reversed(names):
  layer = Gimp.Layer.new(image, name, n, n, Gimp.ImageType.RGBA_IMAGE, 100.0, Gimp.LayerMode.NORMAL)
  image.insert_layer(layer, None, 0)
  with open(os.path.join(directory, name + ".rgba16"), "rb") as f:
    data = f.read()
  buffer = layer.get_buffer()
  buffer.set(Gegl.Rectangle.new(0, 0, n, n), "R'G'B'A u16", data)
  buffer.flush()
  layer.update(0, 0, n, n)
Gimp.file_save(Gimp.RunMode.NONINTERACTIVE, image, Gio.File.new_for_path(os.environ["X_OUT"]), None)
with open(os.path.join(directory, "done"), "w") as f:
  f.write("done")
Gimp.quit()
'''


def dump(xcf, directory):
    os.makedirs(directory, exist_ok=True)
    for f in ("done", "layers.txt"):
        p = os.path.join(directory, f)
        if os.path.exists(p):
            os.remove(p)
    run_gimp(DUMP, dict(X_XCF=os.path.abspath(xcf), X_OUT=os.path.abspath(directory)), directory, 1800)
    lines = open(os.path.join(directory, "layers.txt")).read().strip().split("\n")
    n, precision = lines[0].split()
    return int(n), precision, [tuple(l.split()) for l in lines[1:]]


def load(directory, name, n):
    return np.fromfile(os.path.join(directory, name + ".rgba16"), np.uint16).reshape(n, n, 4)


def save(directory, name, array):
    np.ascontiguousarray(array, np.uint16).tofile(os.path.join(directory, name + ".rgba16"))


def pack(names, n, out, directory):
    p = os.path.join(directory, "done")
    if os.path.exists(p):
        os.remove(p)
    run_gimp(PACK, dict(X_N=str(n), X_LAYERS=",".join(names), X_DIR=os.path.abspath(directory), X_OUT=os.path.abspath(out)), directory, 1800)
