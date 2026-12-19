"""Upscale a texture 4x with Upscayl, seamlessly, capped at 4096 px per side.

The image is padded by wrapping before upscaling and cropped after, so that a tiling texture stays
seamless and an atlas's edges see the same context the GPU's repeat sampler does. Alpha, if any, is
carried through by upscayl-bin. Usage: upscale.py IN OUT MODEL [split_row:MODEL2]
With split_row:MODEL2, the rows from split_row (in source pixels) down are taken from MODEL2's run.
"""
import os, subprocess, sys, tempfile
import numpy as np
from PIL import Image

UPSCAYL = os.environ.get('UPSCAYL', '/Applications/Upscayl.app/Contents/Resources')
BIN = UPSCAYL + '/bin/upscayl-bin'
MODELS = UPSCAYL + '/models'
# Video memory: a material is four RGBA8 layers at its diffuse's size, so 2048 px at most.
CAP = 2048


def run(src, model, tmp, pad):
    a = np.asarray(src)
    padded = np.pad(a, ((pad, pad), (pad, pad)) + ((0, 0),) * (a.ndim - 2), mode='wrap')
    pin = os.path.join(tmp, 'in.png')
    pout = os.path.join(tmp, 'out_%s.png' % model)
    Image.fromarray(padded).save(pin)
    r = subprocess.run([BIN, '-i', pin, '-o', pout, '-m', MODELS, '-n', model, '-s', '4', '-x',
                        '-f', 'png'], capture_output=True, text=True)
    if r.returncode != 0 or not os.path.exists(pout):
        sys.exit('upscayl-bin failed for %s: %s %s' % (model, r.stdout[-2000:], r.stderr[-2000:]))
    out = Image.open(pout)
    out.load()
    if out.mode != src.mode:
        out = out.convert(src.mode)
    p = pad * 4
    return out.crop((p, p, out.width - p, out.height - p))


def main():
    src_path, dst_path, model = sys.argv[1:4]
    split = sys.argv[4] if len(sys.argv) > 4 else None
    src = Image.open(src_path)
    src.load()
    mode = 'RGBA' if 'A' in src.getbands() else 'RGB'
    src = src.convert(mode)
    if max(src.width, src.height) >= CAP:
        # Already at the cap: kept as it is.
        src.save(dst_path, optimize=True)
        print('%s %dx%d kept: already at the %d px cap' % (os.path.basename(src_path), src.width,
                                                          src.height, CAP))
        return
    pad = max(8, min(32, src.width // 16))
    with tempfile.TemporaryDirectory() as tmp:
        out = run(src, model, tmp, pad)
        if split:
            row, model2 = split.split(':')
            other = run(src, model2, tmp, pad)
            a = np.array(out)
            a[int(row) * 4:] = np.asarray(other)[int(row) * 4:]
            out = Image.fromarray(a)
    if out.width > CAP or out.height > CAP:
        s = CAP / max(out.width, out.height)
        out = out.resize((round(out.width * s), round(out.height * s)), Image.LANCZOS)
    out.save(dst_path, optimize=True)
    print('%s %dx%d -> %dx%d %s%s' % (os.path.basename(src_path), src.width, src.height, out.width,
                                     out.height, model, (' + ' + split) if split else ''))


main()
