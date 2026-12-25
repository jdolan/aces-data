#!/usr/bin/env python3
"""
Repaints the Sopwith Dolphin's nose and forward fuselage, in its clean skin. The source paints the engine's panels,
the decking about the cockpit and the fuselage's sides under it one pale grey, mottled brown: in the game they are
chalk white, stained, from the airscrew to behind the pilot. The RAF Museum's C3988 has them in a smooth light grey
paint (photos/sopwith-dolphin/hendon-nose-cowl-propeller-hub.jpg, hendon-nose-exhaust-radiator-left.jpg): they take that grey, as
the engine's cover has (finishes.py), with no mottle; the source's panel lines, rivets and lacing, which are far
darker than its mottle, are kept.

It also darkens the khaki of all three fabric skins toward the museum's PC10, and fades the source's painted rib,
spar and frame lines, which with the ribs' relief made a tartan of the wings (fabric()), and paints the wings'
edges plain (edges()).

    paint.py

Run it after mgg8.py and before acsurfaces.py build. It changes only texels of that pale grey, which are neither
the underside's cream nor the markings' white: run again it changes nothing. Run with Python's -I; needs numpy,
scipy and Pillow.
"""
import os, sys
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'scripts', 'aces'))
import acmaterials as am
from acmaps import noise

CLEAN = os.path.join(ROOT, 'src', 'aces', 'aircraft', 'sopwith-dolphin')
SHIPPED = os.path.join(ROOT, 'target', 'aces', 'models', 'aircraft', 'sopwith-dolphin')
GREY = (112.0, 118.0, 120.0)       # the nose's paint, as finishes.py's cowl: far darker than it looks, the sun is strong
# PC10 as C3988 wears it, a dark olive brown (hendon-pc10-fabric-strut-closeup.jpg, about 70, 69, 47 in even light):
# a little darker here, as the sun on a wing's top lifts it
PC10 = (64.0, 62.0, 43.0)
LINES = 0.4                     # how much of the source's painted rib, spar and frame lines is kept
# how much of its mottle is kept: where the source's unwrap stretches it, along the wings' leading edges, it is streaks
CLOUD = 0.15
EDGE = 0.7                      # a wing's face whose normal is less upright than this is an edge
UNDER = -0.35                   # and an edge's face that looks less down than this is khaki, as the dope wraps it
LINE = 0.86                     # a texel this much darker than the paint about it is a line, a rivet or a lace


def fabric(name):
    """A skin's doped linen: the khaki of its upper surfaces and sides darker and browner, toward C3988's PC10, and
    the source's rib, spar and frame lines, on the khaki and on the cream underneath, kept at LINES of their
    strength, and its mottle at CLOUD of its own. The markings are left."""
    path = os.path.join(CLEAN, name + '.jpg')
    image = np.array(Image.open(path).convert('RGB')).astype(float)
    mean, warm = image.mean(-1), image[..., 0] - image[..., 2]
    olive = (mean > 40) & (mean < 130) & (warm > 8) & (warm < 45)
    cream = (mean >= 130) & (warm >= 10) & (warm < 60)
    if not olive.any() or np.abs(np.median(image[olive], axis=0) - np.array(PC10)).max() < 4:
        print('%s: its linen is painted already' % name)
        return
    for cloth in (olive, cream):
        def about(sigma):
            weight = ndimage.gaussian_filter(cloth.astype(float), sigma)
            mean = np.dstack([ndimage.gaussian_filter(np.where(cloth, image[..., c], 0.0), sigma) for c in range(3)])
            return mean / np.maximum(weight, 1e-6)[..., None]
        near, far = about(6), about(80)
        image[cloth] = (far + CLOUD * (near - far) + LINES * (image - near))[cloth]
    image[olive] *= np.array(PC10) / np.median(image[olive], axis=0)
    am.save_jpeg(Image.fromarray(np.clip(image, 0, 255).round().astype(np.uint8)), path)
    print('%s: %d texels of khaki, %d of cream' % (name, olive.sum(), cream.sum()))


def edges():
    """The wings' leading and trailing edges and their tips, in plain paint. The source lays them on thin strips of
    its picture, where its khaki, its cream and its shadows run together in bars: stretched along an edge they were
    marbled streaks. Each texel of a face that stands more than it lies takes the khaki, or under the edge the
    cream, of the whole skin, with a faint cloud."""
    sys.path.insert(0, os.path.join(ROOT, 'scripts', 'aces', 'liveries'))
    import acsurfaces
    path = os.path.join(CLEAN, 'wings.jpg')
    image = np.array(Image.open(path).convert('RGB')).astype(float)
    faces = acsurfaces.load_faces(SHIPPED)['aircraft/sopwith-dolphin/wings']
    _, normal, _, count, _, _ = am.rasterize(faces, image.shape[1], image.shape[0])
    used = count > 0
    mean, warm = image.mean(-1), image[..., 0] - image[..., 2]
    flat = used & (np.abs(normal[..., 1]) >= EDGE)
    cream = np.median(image[flat & (normal[..., 1] < 0) & (mean >= 130) & (warm >= 10) & (warm < 60)], axis=0)
    edge = used & (np.abs(normal[..., 1]) < EDGE)
    # and the gutter about them, which the game's smaller pictures draw from
    near = ndimage.distance_transform_edt(~edge, return_indices=True)
    reach = (near[0] <= 4) & ~used
    up = normal[..., 1][near[1][0], near[1][1]]
    edge |= reach
    cloud = (1 + 0.03 * noise(mean.shape, 40, 1921))[..., None]
    image[edge] = (np.where((up > UNDER)[..., None], np.array(PC10), cream) * cloud)[edge]
    am.save_jpeg(Image.fromarray(np.clip(image, 0, 255).round().astype(np.uint8)), path)
    print('wings: %d texels of their edges painted plain' % edge.sum())


def main():
    for name in ('wings', 'tail', 'fuselage'):
        fabric(name)
    edges()
    image = np.array(Image.open(os.path.join(CLEAN, 'fuselage.jpg')).convert('RGB')).astype(float)
    mean = image.mean(-1)
    pale = (np.abs(image[..., 0] - image[..., 2]) < 9) & (mean > 120) & (mean < 216)
    if pale.mean() < 0.01:
        print('the nose is painted already')
        return
    # the paint about each texel, among the pale ones alone
    weight = ndimage.gaussian_filter(pale.astype(float), 10)
    about = ndimage.gaussian_filter(np.where(pale, mean, 0.0), 10) / np.maximum(weight, 1e-6)
    lines = np.clip(mean / np.maximum(about, 1.0), 0.45, 1.0)
    lines = np.where(lines < LINE, lines, 1.0)
    cloud = 1 + 0.035 * noise(mean.shape, 40, 1918) + 0.012 * noise(mean.shape, 5, 1919)
    image[pale] = (np.array(GREY) * (lines * cloud)[..., None])[pale]
    out = Image.fromarray(np.clip(image, 0, 255).round().astype(np.uint8))
    am.save_jpeg(out, os.path.join(CLEAN, 'fuselage.jpg'))
    print('%d texels of the nose and decking painted grey' % pale.sum())


if __name__ == '__main__':
    main()
