"""Writes the Aces icon's masters: aces-icon.svg, the icon at full bleed, which the game loads as its
window icon (target/aces/icons/aces.svg), and aces-icon-macos.svg, inset on Apple's icon grid with a
soft shadow, from which the app bundle's aces.icns is rendered.

The mark is the two teams in one disc, half an Entente roundel and half a Central Powers cross, parted
by a varnished propeller with brass-sheathed tips and hub that stands a little past the disc (#1228).

Every shape is a plain path, polygon or circle, and every gradient is in user space, because the game
loads SVG through SDL_image's nanosvg, which draws no <use>, <symbol>, clip path, pattern or filter,
and draws gradients in a shape's bounding box unlike a browser does. The brass tips are cut from the
blade's curve where the sheathing begins, by splitting its Bezier there. The macOS master's shadow is a
filter, for its raster only.

Usage: python3 -I scripts/aces/aces_icon.py src/aces/icons
Then: cp src/aces/icons/aces-icon.svg target/aces/icons/aces.svg, and render the rasters (the .icns
and .ico in quetoo) from the masters with a browser, e.g. headless Chrome, which matches nanosvg.
"""
import sys
D = sys.argv[1]

def lerp(a, b, t): return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
def split(p0, p1, p2, p3, t):
    a, b, c = lerp(p0, p1, t), lerp(p1, p2, t), lerp(p2, p3, t)
    d, e = lerp(a, b, t), lerp(b, c, t)
    f = lerp(d, e, t)
    return (p0, a, d, f), (f, e, c, p3)
def y_at(p, t):
    return (1-t)**3*p[0][1] + 3*(1-t)**2*t*p[1][1] + 3*(1-t)*t**2*p[2][1] + t**3*p[3][1]

# the blade's right edge, from its root up to the tip's shoulder, and where the brass begins
right = ((0, -12), (11, -40), (10, -70), (3, -93))
lo, hi = 0.0, 1.0
for _ in range(60):
    mid = (lo + hi) / 2
    if y_at(right, mid) > -74: lo = mid
    else: hi = mid
_, tail = split(*right, lo)
f = lambda p: f"{p[0]:.3f} {p[1]:.3f}"
(q0, q1, q2, q3) = tail
tip = (f"M{f(q0)} C{f(q1)} {f(q2)} {f(q3)} C1 -96 -1 -96 -3 -93 "
       f"C{f((-q2[0], q2[1]))} {f((-q1[0], q1[1]))} {f((-q0[0], q0[1]))} Z")
blade = "M0 -12 C11 -40 10 -70 3 -93 C1 -96 -1 -96 -3 -93 C-10 -70 -11 -40 0 -12 Z"

s = 1.07
def poly(pts): return " ".join(f"{x*s:.3f},{y*s:.3f}" for x, y in pts)
cross = [
    poly([(0, -10), (10, -10), (10, 10), (0, 10)]),
    poly([(0, -8), (9, -8), (31, -82), (0, -82)]),
    poly([(0, 8), (9, 8), (31, 82), (0, 82)]),
    poly([(8, -9), (8, 9), (82, 31), (82, -31)]),
]

def half(r, side, fill):
    sweep = 0 if side == 'L' else 1
    return f'<path d="M0 {-r} A{r} {r} 0 0 {sweep} 0 {r} Z" fill="{fill}"/>'

both = lambda attrs, d: (f'<path d="{d}" {attrs}/>\n        <path d="{d}" transform="rotate(180)" {attrs}/>')

mark = f'''  <rect width="100" height="100" rx="22" fill="#1c2227"/>
  <g transform="translate(50 50) scale(.379)">
    {half(96, 'L', '#26499a')}
    {half(64, 'L', '#f4f1ea')}
    {half(32, 'L', '#c3272f')}
    {half(96, 'R', '#f4f1ea')}
    {''.join(f'<polygon points="{p}" fill="#15171a"/>' for p in cross)}
    <circle r="96" fill="none" stroke="#f4f1ea" stroke-width="4"/>
    <g transform="scale(1.28)">
        {both('fill="none" stroke="#f4f1ea" stroke-width="7" stroke-linejoin="round"', blade)}
        {both('fill="url(#honey)" stroke="#3b210e" stroke-width="1.5"', blade)}
        {both('fill="url(#brass)" stroke="#5c4514" stroke-width="1.5" stroke-linejoin="round"', tip)}
        <path d="M-1.5 -20 C2 -45 2 -62 0.5 -72" fill="none" stroke="#fff4dc" stroke-opacity=".7" stroke-width="2" stroke-linecap="round"/>
        <path d="M1.5 20 C-2 45 -2 62 -0.5 72" fill="none" stroke="#fff4dc" stroke-opacity=".7" stroke-width="2" stroke-linecap="round"/>
        <circle r="15" fill="#f4f1ea"/>
        <circle r="13" fill="url(#brass-hub)" stroke="#5c4514" stroke-width="2"/>
        <circle cx="0" cy="-7" r="2" fill="#5c4514"/><circle cx="7" cy="0" r="2" fill="#5c4514"/>
        <circle cx="0" cy="7" r="2" fill="#5c4514"/><circle cx="-7" cy="0" r="2" fill="#5c4514"/>
    </g>
  </g>'''

defs = '''  <defs>
    <linearGradient id="honey" gradientUnits="userSpaceOnUse" x1="-11" y1="0" x2="11" y2="0">
      <stop offset="0" stop-color="#6e3d17"/><stop offset=".45" stop-color="#e2a95c"/><stop offset=".6" stop-color="#d99a4c"/><stop offset="1" stop-color="#7d461b"/>
    </linearGradient>
    <linearGradient id="brass" gradientUnits="userSpaceOnUse" x1="-8" y1="0" x2="8" y2="0">
      <stop offset="0" stop-color="#8a6a22"/><stop offset=".45" stop-color="#f5dd8a"/><stop offset="1" stop-color="#9b7a2c"/>
    </linearGradient>
    <radialGradient id="brass-hub" gradientUnits="userSpaceOnUse" cx="-2.6" cy="-3.9" r="19.5">
      <stop offset="0" stop-color="#fbe9a6"/><stop offset=".55" stop-color="#d8b55a"/><stop offset="1" stop-color="#8a6a22"/>
    </radialGradient>
SHADOW  </defs>'''

head = '<svg xmlns="http://www.w3.org/2000/svg" width="1024" height="1024" viewBox="{vb}">\n  <title>Aces: Wind in the Wires</title>\n'
open(f'{D}/aces-icon.svg', 'w').write(head.format(vb='0 0 100 100') + defs.replace('SHADOW', '') + '\n' + mark + '\n</svg>\n')
shadow = '    <filter id="shadow" x="-10%" y="-10%" width="120%" height="130%"><feDropShadow dx="0" dy="10" stdDeviation="14" flood-color="#000" flood-opacity=".35"/></filter>\n'
open(f'{D}/aces-icon-macos.svg', 'w').write(head.format(vb='0 0 1024 1024') + defs.replace('SHADOW', shadow) + '\n  <g transform="translate(100 100) scale(8.24)" filter="url(#shadow)">\n' + mark + '\n  </g>\n</svg>\n')
print('tip starts at t=%.4f, x=%.3f' % (lo, q0[0]))
