#!/usr/bin/env python3
"""
Tints the Caudrons' linen cream in the clean skin, src/aces/aircraft/<name>/texture.jpg, between
`acsurfaces.py build`, which writes that skin afresh from the source's, and `acdetail.py build`, which weathers it:

    cream.py [caudron-g3 | caudron-g4]

The source's linen is a grey white. The clear-doped linen of the RAF Museum's G.3, no. 3066, and of the Musée de
l'Air's G.4, C1720, is a warm cream, in the photographs noted in the surfaces recipes. The linen is the texels that
acdetail.py classes as fabric (texture_class.png) and that are pale and unsaturated, which leaves the
cockades and the rudders' stripes as they are.

Run with Python's -I, after `acdetail.py classes`. It is rebuild.sh's to run, once for each build of the skin.
"""
import os, sys
import numpy as np
from PIL import Image
from scipy import ndimage

SCRIPTS = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CREAM = (1.04, 1.0, 0.84)                       # what the linen's red, green and blue are multiplied by
LINEN = ((230, 200, 60),)                       # the class's colour in texture_class.png: acdetail.py's fabric


def main():
    name = sys.argv[1] if len(sys.argv) > 1 else 'caudron-g3'
    folder = os.path.join(SCRIPTS, '..', '..', 'src', 'aces', 'aircraft', name)
    path = os.path.join(folder, 'texture.jpg')
    skin = np.asarray(Image.open(path).convert('RGB')).astype(float)
    classes = np.asarray(Image.open(os.path.join(folder, 'texture_class.png')).convert('RGB')
                         .resize(skin.shape[1::-1], Image.NEAREST)).astype(int)
    linen = np.zeros(skin.shape[:2], bool)
    for colour in LINEN:
        linen |= np.abs(classes - colour).sum(2) < 30
    pale = (skin.max(2) - skin.min(2) < 45) & (skin.mean(2) > 110)
    amount = ndimage.gaussian_filter((linen & pale).astype(float), 1.5)[..., None]
    out = skin * (1 + amount * (np.array(CREAM) - 1))
    Image.fromarray(np.clip(out, 0, 255).round().astype(np.uint8)).save(path, quality=95)
    print('%s: %d texels of linen tinted cream' % (name, int((linen & pale).sum())))


if __name__ == '__main__':
    main()
