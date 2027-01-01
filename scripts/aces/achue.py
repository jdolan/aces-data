#!/usr/bin/env python3
"""Compares textures with those of an earlier commit by their hue: for a recipe that changes a livery's colour
(takes a pattern out from under its paint, lays a coat anew), to show that no paint changed its colour.

    python3 -I -B scripts/aces/achue.py [--against REV] [--sheet out.jpg] [--hue 0.10] [--light 0.25] files...

Each file (a .jpg or .png in the work tree) is set against itself at REV (default HEAD, which compares what is not
yet committed; give the commit before the recipe's to compare what is). Both are smoothed over three texels. A
texel's hue is its colour less its own mean, so that light and dark alone move nothing; where that moved by more
than --hue in any channel, the texels are counted and gathered in patches, and the largest of each file are listed
by their place. Texels whose light moved by more than --light are counted too. With --sheet, the listed patches
are cut out, the old beside the new, 120 texels square: look at every one. A removed line, speck or ghost is what
a recipe is for; a marking that changed its colour is a fault.

Prints a line a file, and returns 0 always: it judges nothing. Needs numpy, scipy, Pillow, and git.
"""
import argparse, io, os, subprocess, sys
import numpy as np
from PIL import Image
from scipy import ndimage

CUT = 120


def rgb(data):
    return np.asarray(Image.open(data).convert('RGB')).astype(np.float32) / 255


def earlier(path, rev):
    top = subprocess.check_output(['git', '-C', os.path.dirname(os.path.abspath(path)), 'rev-parse', '--show-toplevel'],
                                  text=True).strip()
    name = os.path.relpath(os.path.abspath(path), top)
    try:
        return rgb(io.BytesIO(subprocess.check_output(['git', '-C', top, 'show', '%s:%s' % (rev, name)],
                                                      stderr=subprocess.DEVNULL)))
    except subprocess.CalledProcessError:
        return None


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--against', default='HEAD')
    ap.add_argument('--sheet')
    ap.add_argument('--hue', type=float, default=0.10)
    ap.add_argument('--light', type=float, default=0.25)
    ap.add_argument('--least', type=int, default=12, help='the fewest texels that make a patch')
    ap.add_argument('--most', type=int, default=6, help='the patches listed of each file')
    ap.add_argument('files', nargs='+')
    args = ap.parse_args()
    cuts = []
    for path in args.files:
        old = earlier(path, args.against)
        if old is None:
            print('%-28s not in %s' % (os.path.basename(path), args.against))
            continue
        new = rgb(path)
        if old.shape != new.shape:
            print('%-28s was %dx%d, is %dx%d' % ((os.path.basename(path), ) + old.shape[1::-1] + new.shape[1::-1]))
            continue
        a, b = ndimage.uniform_filter(old, (3, 3, 1)), ndimage.uniform_filter(new, (3, 3, 1))
        moved = np.abs((a - a.mean(2, keepdims=True)) - (b - b.mean(2, keepdims=True))).max(2)
        m = moved > args.hue
        lab, n = ndimage.label(m)
        sizes = np.bincount(lab.ravel())[1:]
        big = [i + 1 for i in np.argsort(-sizes) if sizes[i] >= args.least]
        print('%-28s hue moved: %7d texels, %3d patches, greatest %.2f; light moved: %d texels'
              % (os.path.basename(path), m.sum(), len(big), moved.max(),
                 (np.abs(a.mean(2) - b.mean(2)) > args.light).sum()))
        for i in big[:args.most]:
            ys, xs = np.nonzero(lab == i)
            cy, cx = int(ys.mean()), int(xs.mean())
            print('        at %4d,%4d  %6d texels' % (cx, cy, sizes[i - 1]))
            y0 = min(max(cy - CUT // 2, 0), max(a.shape[0] - CUT, 0))
            x0 = min(max(cx - CUT // 2, 0), max(a.shape[1] - CUT, 0))
            cuts.append(np.concatenate([old[y0:y0 + CUT, x0:x0 + CUT], new[y0:y0 + CUT, x0:x0 + CUT]], 1))
    if args.sheet and cuts:
        across = 6
        sheet = Image.new('RGB', (across * (2 * CUT + 5), ((len(cuts) + across - 1) // across) * (CUT + 5)))
        for k, c in enumerate(cuts):
            sheet.paste(Image.fromarray((c * 255).astype(np.uint8)), ((k % across) * (2 * CUT + 5), (k // across) * (CUT + 5)))
        sheet.save(args.sheet, quality=90)
        print('%d patches in %s' % (len(cuts), args.sheet))
    return 0


if __name__ == '__main__':
    sys.exit(main())
