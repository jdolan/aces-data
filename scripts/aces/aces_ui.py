"""Writes the pictures of aces's menus, doped linen, and renders them for the game.

- linen.svg, the side of a fuselage behind the menus: the weave of its linen, the tapes over its
  stringers, stitched, the emblem from the Aces icon where a roundel would be, and a data block of
  Barker's serial B6313 and his Camel's weights. The game covers its window with it (object-fit:
  cover), so it keeps its proportions, and what overhangs the window is cropped equally from each
  side. It is drawn 16:10, so that a window of 16:10 or wider shows all of its width, and crops only
  its top and bottom. The menus' pages cover all of a window 1920 points wide but a strip at either
  side, 186 of the linen's 1600 units across: the emblem stands in the left strip and the data block
  in the right, at the middle of the height, which a window as wide as 2.4:1 keeps. A narrower
  window, or a smaller one, hides them behind the pages.
- wordmark.svg, aces's name for the corner where Quetoo's logo stands.
- loading.svg, the logo that the loading and the update screens show, as a watermark at the foot of
  the right, in place of Quetoo's in the middle: aces's name and the emblem, in paper, with a shadow
  that lifts them off whatever map is loading. It is drawn 440 x 170, as aces.css sizes it, its logo
  clear of the window's right edge by 32 and of its foot by 56, above the loading bar, which is 32
  high: the screens align it to their bottom right, and have no margin to keep it clear by.

Both name their faces, Stardos Stencil and Libre Franklin, which the page they are rendered in loads
from target/aces/ui/fonts, and the italic from src/aces/ui. Headless Chrome renders them, as it does
the icon's rasters, and ImageMagick makes a JPEG of the linen, at a third of its PNG's size.

Usage: python3 -I scripts/aces/aces_ui.py
Writes src/aces/ui/linen.svg, wordmark.svg and loading.svg, then target/aces/ui/linen.jpg,
wordmark.png and loading.png, which the client game finds in place of Quetoo's ui/loading.png.
CHROME names the browser, by default Google Chrome's in /Applications, and MAGICK ImageMagick's
magick, by default the one on the PATH.
"""
import os
import pathlib
import re
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[2]
SRC = ROOT / 'src' / 'aces' / 'ui'
TARGET = ROOT / 'target' / 'aces' / 'ui'
ICON = ROOT / 'src' / 'aces' / 'icons' / 'aces-icon.svg'
CHROME = os.environ.get('CHROME', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')
MAGICK = os.environ.get('MAGICK', 'magick')

FACES = {
    'Stardos Stencil': TARGET / 'fonts' / 'StardosStencil-Bold.ttf',
    'Libre Franklin': TARGET / 'fonts' / 'LibreFranklin-Regular.ttf',
    'Libre Franklin Italic': SRC / 'LibreFranklin-Italic.ttf',
}

LINEN, TAPE, STITCH = '#e3d4b1', '#d6c49e', '#b5a079'
INK = '#1e1a15'

# the linen is drawn at 1600 x 1000 and rendered at 3840 x 2400, sharp on a 4K window
W, H, SCALE = 1600, 1000, 2.4


def emblem(cx, cy, r):
    """The Aces icon's disc and propeller, which it draws at radius 96, without its dark tile."""
    svg = ICON.read_text()
    defs = re.search(r'<defs>(.*?)</defs>', svg, re.S).group(1)
    body = re.search(r'<g transform="translate\(50 50\) scale\(\.379\)">(.*)</g>\s*</svg>', svg, re.S).group(1)
    return (f'<defs>{defs}</defs>\n<g transform="translate({cx} {cy}) scale({r / 96:.4f})">{body}</g>\n'
            f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="url(#sheen)"/>')


def linen():
    tapes = [(0, 206, W, 18), (0, 776, W, 18), (300, 0, 18, H), (1282, 0, 18, H)]
    stitches = ''.join(f'<rect x="{x}" y="{y + 8}" width="7" height="3" fill="{STITCH}"/>'
                       for _, y, w, h in tapes if w == W for x in range(4, W, 16))
    stitches += ''.join(f'<rect x="{x + 8}" y="{y}" width="3" height="7" fill="{STITCH}"/>'
                        for x, _, w, h in tapes if h == H for y in range(4, H, 16))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
<title>Aces: doped linen</title>
<defs>
<pattern id="weave" width="4" height="4" patternUnits="userSpaceOnUse"><rect width="4" height="4" fill="{LINEN}"/><rect width="4" height="1" fill="#d9c8a3"/><rect width="1" height="4" fill="#eadcbe"/></pattern>
<linearGradient id="light" x1="0" y1="0" x2="0.3" y2="1"><stop offset="0" stop-color="#fff6dd" stop-opacity=".3"/><stop offset=".55" stop-color="#fff6dd" stop-opacity="0"/><stop offset="1" stop-color="#4a3a22" stop-opacity=".24"/></linearGradient>
<radialGradient id="sheen" cx=".35" cy=".3" r=".8"><stop offset="0" stop-color="#ffffff" stop-opacity=".14"/><stop offset="1" stop-color="#000000" stop-opacity=".12"/></radialGradient>
</defs>
<rect width="{W}" height="{H}" fill="url(#weave)"/>
{''.join(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{TAPE}"/>' for x, y, w, h in tapes)}
{stitches}
{emblem(93, 500, 56)}
<text x="1432" y="502" font-family="Stardos Stencil" font-size="46" fill="{INK}">B6313</text>
<text x="1433" y="528" font-family="Stardos Stencil" font-size="12" fill="#2a231b">WEIGHT EMPTY 929 LB</text>
<text x="1433" y="546" font-family="Stardos Stencil" font-size="12" fill="#2a231b">LOADED 1453 LB</text>
<rect width="{W}" height="{H}" fill="url(#light)"/>
</svg>
'''


def wordmark():
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="400" height="112" viewBox="0 0 400 112">
<title>Aces: Wind in the Wires</title>
<text x="360" y="68" text-anchor="end" font-family="Stardos Stencil" font-size="64" fill="{INK}">ACES</text>
<text x="360" y="94" text-anchor="end" font-family="Libre Franklin Italic" font-size="19" fill="#2a231b">Wind in the Wires</text>
</svg>
'''


def loading():
    paper = '#f4f1ea'
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="440" height="170" viewBox="0 0 440 170">
<title>Aces: Wind in the Wires</title>
<filter id="lift" x="-20%" y="-20%" width="140%" height="160%"><feDropShadow dx="0" dy="2" stdDeviation="3" flood-color="#000000" flood-opacity=".55"/></filter>
<g opacity=".8" filter="url(#lift)">
{emblem(358, 58, 50)}
<text x="294" y="72" text-anchor="end" font-family="Stardos Stencil" font-size="72" fill="{paper}">ACES</text>
<text x="294" y="100" text-anchor="end" font-family="Libre Franklin Italic" font-size="22" fill="{paper}">Wind in the Wires</text>
</g>
</svg>
'''


def render(svg, png, width, height, scale):
    faces = ''.join(f"@font-face{{font-family:'{name}';src:url('{path.as_uri()}')}}" for name, path in FACES.items())
    page = f'<!doctype html><style>{faces}html,body{{margin:0;background:transparent}}svg{{display:block}}</style>{svg.read_text()}'
    with tempfile.TemporaryDirectory() as tmp:
        html = pathlib.Path(tmp) / 'page.html'
        html.write_text(page)
        subprocess.run([CHROME, '--headless=new', '--disable-gpu', '--hide-scrollbars',
                        '--allow-file-access-from-files', '--default-background-color=00000000',
                        f'--force-device-scale-factor={scale}', f'--window-size={width},{height}',
                        '--virtual-time-budget=3000', f'--screenshot={png}', html.as_uri()],
                       check=True, capture_output=True)
    print(png)


def main():
    SRC.mkdir(parents=True, exist_ok=True)
    (SRC / 'linen.svg').write_text(linen())
    (SRC / 'wordmark.svg').write_text(wordmark())
    (SRC / 'loading.svg').write_text(loading())
    with tempfile.TemporaryDirectory() as tmp:
        png = pathlib.Path(tmp) / 'linen.png'
        render(SRC / 'linen.svg', png, W, H, SCALE)
        subprocess.run([MAGICK, png, '-quality', '90', '-sampling-factor', '4:4:4', TARGET / 'linen.jpg'], check=True)
        print(TARGET / 'linen.jpg')
    render(SRC / 'wordmark.svg', TARGET / 'wordmark.png', 400, 112, 3)
    render(SRC / 'loading.svg', TARGET / 'loading.png', 440, 170, 3)


if __name__ == '__main__':
    sys.exit(main())
