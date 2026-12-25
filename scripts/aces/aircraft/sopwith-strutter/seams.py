#!/usr/bin/env python3
"""
Softens the thin dark lines of the Sopwith 1 1/2 Strutter's clean skins: the frames, stitching and rib lines that its
conversion draws into the paint cross into a tartan on the fuselage and under the wings. Each line keeps a third of
its darkness: the fabric about it is found by closing the picture over anything dark and under SPAN texels wide, so
the markings' edges and the broad shading stay.

    seams.py

Run it once after mgg8.py, which writes the clean skins afresh, and before acsurfaces.py build. It records what it
softened (in build/aircraft/sopwith-strutter.work), so run again on the same skins it changes nothing. Run with
Python's -I; needs numpy, scipy and Pillow.
"""
import hashlib, json, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'scripts', 'aces'))
import acmaterials as am

CLEAN = os.path.join(ROOT, 'src', 'aces', 'aircraft', 'sopwith-strutter')
DONE = os.path.join(os.environ.get('ACES_OUT', os.path.join(ROOT, 'build', 'aircraft')), 'sopwith-strutter.work',
                    'seams.json')
KEEP = 0.33                                             # how much of a line's darkness stays
SPAN = {'fuselage': 13, 'wings': 21, 'tail': 9}         # texels: a dark line narrower than this is softened


def digest(path):
    return hashlib.sha1(open(path, 'rb').read()).hexdigest()


LILAC = np.array((58.0, 61.0, 96.0))        # the wings' and tail's roundels' blue, grey and violet in the sun
BLUE = np.array((42.0, 63.0, 121.0))        # the fuselage's, as the photographs have it


def roundels(image):
    """Pulls the lilac blue of the wings' roundels toward the fuselage's blue, texel by texel, keeping their grain."""
    pixels = image.astype(np.float32)
    near = np.exp(-((pixels - LILAC) ** 2).sum(-1) / (2 * 18.0 ** 2))
    gain = 1 + near[..., None] * (BLUE / LILAC - 1)
    return np.clip(pixels * gain, 0, 255).round().astype(np.uint8)


def main():
    done = json.load(open(DONE)) if os.path.exists(DONE) else {}
    for skin, span in SPAN.items():
        path = os.path.join(CLEAN, skin + '.jpg')
        if done.get(skin) == digest(path):
            print('%s: softened already' % skin)
            continue
        image = np.asarray(Image.open(path).convert('RGB')).astype(np.float32)
        light = image.mean(-1)
        closed = ndimage.grey_closing(light, size=(span, span))
        gain = (light + (1 - KEEP) * (closed - light)) / np.maximum(light, 1.0)
        r, g, b = image[..., 0], image[..., 1], image[..., 2]
        gain[(r > 1.7 * g) | (b > r)] = 1.0                 # the markings' red and blue, and the serial, as they are
        out = np.clip(image * gain[..., None], 0, 255).round().astype(np.uint8)
        if skin != 'fuselage':
            out = roundels(out)
        am.save_jpeg(Image.fromarray(out), path)
        done[skin] = digest(path)
        print('%s: lines softened, %.1f levels on average' % (skin, float((closed - light).mean() * (1 - KEEP))))
    os.makedirs(os.path.dirname(DONE), exist_ok=True)
    json.dump(done, open(DONE, 'w'))


if __name__ == '__main__':
    main()
