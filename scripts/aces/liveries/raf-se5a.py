"""The S.E.5a's liveries: see aclivery.py. The default is the model's own: khaki-green doped linen over
its wings and fuselage, RFC roundels on the wings and a tricolour rudder."""
import numpy as np
from PIL import ImageFont
import marks

AIRCRAFT = 'raf-se5a'
FONT = '/System/Library/Fonts/Supplemental/Arial Bold.ttf'

WHITE, BLUE, RED = (236, 234, 228), (40, 54, 108), (215, 53, 46)
ROUNDEL_WHITE = (225, 225, 225)

G = marks.lettering('G', 900, FONT)


def mccudden_marks(P, N):
    """McCudden's B4863 of 56 Squadron: the RFC roundel on each side of the fuselage, the machine's letter G
    in white forward of it, and the squadron's white band about the fuselage ahead of the tailplane."""
    x, y = P['x'], P['y']
    fuselage = np.ones(x.shape, np.float32)
    # The band: 0.30 m, all the way round, just forward of the tail.
    band = marks.cover(0.15 - np.abs(x - (-2.05)))
    items = [(marks.colours(WHITE, x.shape), band)]
    cx, cy, R = -1.40, 0.11, 0.205
    for r, rgb in ((R, BLUE), (R * 0.66, ROUNDEL_WHITE), (R * 0.33, RED)):
        c, a = marks.disc(P, N, cx, cy, r, rgb)
        items.append((c, a))
    # The G, 0.33 m tall, on each side, reading as a man standing by it sees it.
    h = 0.33
    w = h * G.width / G.height
    items.append(marks.side(G, -0.62 - w / 2, -0.62 + w / 2, 0.14 - h / 2, 0.14 + h / 2, P, N))
    return marks.layers(*items)


# <<a8898>>
# S.E.5 A8898 of No. 60 Squadron, early summer 1917, after P. Endsleigh Castle's profile of it (looked at, not copied):
# the nose red, the engine bay whole and behind it the decking and the sides above the exhaust pipes, back to the centre
# section's rear struts; the roundel close behind the cockpit, a white ring about it; a red band across the rear
# fuselage, white along both its edges, its top end forward; the fin white above, with a green fern leaf,
# and the serial in white on the drab below. Not drawn: the white line that edges the red's lower step on the engine
# bay, where the profile's panels are not this model's, and the wheel covers, red in the profile (ABOUT says why).
A8898_RED, A8898_WHITE, FERN_GREEN = (186, 40, 36), (232, 229, 220), (50, 110, 56)
BAY = 1.75                                       # the engine bay's metal ends here, in x
LINEN_SHADE, BAY_SHADE = 0.163, 0.137            # the clean skin's brightness where linen and where the bay's metal
ROUNDEL_WAS = [(1352.5, 255.0), (435.9, 635.3)]  # the default's roundels on the sheet, in texels of 2048: 61 in radius
A8898 = marks.lettering('A8898', 400, FONT, colour=A8898_WHITE + (255,))


def fern_picture(w=260, h=520, k=6):
    """A fern frond, its foot at the bottom right and its tip leaning to the upper left: a curved stem and seventeen
    pairs of leaflets, longest a quarter of the way up and tapering to the tip."""
    from PIL import Image, ImageDraw
    im = Image.new('RGBA', (w * k, h * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    green = FERN_GREEN + (255,)
    foot, bend, tip = np.array([0.80 * w, 0.97 * h]), np.array([0.62 * w, 0.45 * h]), np.array([0.22 * w, 0.04 * h])

    def stem(t):
        return ((1 - t) ** 2 * foot + 2 * t * (1 - t) * bend + t * t * tip) * k

    def along(t):
        v = 2 * (1 - t) * (bend - foot) + 2 * t * (tip - bend)
        return v / np.hypot(*v)
    d.line([tuple(stem(t)) for t in np.linspace(0, 1, 60)], fill=green, width=int(0.022 * w * k), joint='curve')
    for t in np.linspace(0.10, 0.96, 17):
        at, fwd = stem(t), along(t)
        reach = 0.40 * w * k * min(1.0, t / 0.22) ** 0.7 * (1 - t) ** 0.75 + 0.03 * w * k
        for hand in (-1, 1):
            out = np.array([-fwd[1], fwd[0]]) * hand
            lean = out * 0.80 + fwd * 0.60                                # a leaflet leans toward the tip
            lean /= np.hypot(*lean)
            across = np.array([-lean[1], lean[0]])
            half = 0.11 * reach + 0.006 * w * k
            leaf = [at - across * half * 0.6, at + lean * reach * 0.45 - across * half, at + lean * reach,
                    at + lean * reach * 0.45 + across * half, at + across * half * 0.6]
            d.polygon([tuple(p) for p in leaf], fill=green)
    return im.resize((w, h), Image.LANCZOS)


FERN = fern_picture()


def a8898_forward(P, N):
    """The red behind the engine bay: the decking and the sides above the exhaust pipes, to the centre section's
    rear struts."""
    x, y = P['x'], P['y']
    edge = marks.soft(P)
    behind = np.minimum(marks.cover(x - 1.06, edge), marks.cover(y - 0.22, edge))
    return marks.colours(A8898_RED, x.shape), np.minimum(behind, marks.cover(BAY - x, edge))


def a8898_bay(P, N):
    """The engine bay's metal, all red."""
    return marks.colours(A8898_RED, P['x'].shape), marks.cover(P['x'] - BAY, marks.soft(P))


def a8898_roundel(P, N):
    """The roundel where the profile has it, close behind the cockpit, with a white ring about it."""
    x, y = P['x'], P['y']
    edge = marks.soft(P)
    r = np.hypot(x - (-0.80), y - 0.03)
    flat = np.abs(N['z']) > 0.7
    return marks.layers(*[(marks.colours(rgb, x.shape), marks.cover(radius - r, edge) * flat)
                          for radius, rgb in ((0.228, A8898_WHITE), (0.205, BLUE), (0.137, ROUNDEL_WHITE), (0.068, RED))])


def a8898_stripe(P, N):
    """The band across the rear fuselage: 0.23 m of red and 0.022 m of white along each edge, measured across it,
    from the decking 1.4 m behind the cockpit down and aft to the belly under the tailplane."""
    x, y = P['x'], P['y']
    edge = marks.soft(P)
    d = np.abs(x - (-1.755 + 1.38 * (y - 0.145))) * 0.587          # across the band, in metres
    return marks.layers((marks.colours(A8898_WHITE, x.shape), marks.cover(0.137 - d, edge)),
                        (marks.colours(A8898_RED, x.shape), marks.cover(0.115 - d, edge)))


def a8898_fin(P, N):
    """The fin: white above 0.47 m, with the fern leaf leaning toward the nose on both sides, and the serial in
    white on the drab below it, 0.155 m tall, from the rudder's post forward."""
    x, y = P['x'], P['y']
    white = (marks.colours(A8898_WHITE, x.shape), marks.cover(y - 0.47, marks.soft(P)))
    hf = 0.34
    wf = hf * FERN.width / FERN.height
    fern = marks.sample(FERN, ((-2.50 + wf / 2) - x) / wf, ((0.71 + hf / 2) - y) / hf)
    hs = 0.155 * A8898.height / (A8898.height - 12)                 # the picture's pad of 6 each side
    ws = hs * A8898.width / A8898.height
    serial = marks.side(A8898, -2.67, -2.67 + ws, 0.35 - hs / 2, 0.35 + hs / 2, P, N)
    return marks.layers(white, fern, serial)


def roundel_was(X, Y):
    return np.any([np.hypot(X - cx, Y - cy) < 66 for cx, cy in ROUNDEL_WAS], axis=0)


ROUNDEL_OUT = dict(op='erase', texels=roundel_was, soften=9, grain=True)
# <</a8898>>

# What of the clean skin is a marking and not the airframe: the wear is laid from a fuselage with no roundel, so
# that a livery that has its roundel elsewhere shows no ring of grime where the default's is.
UNDER = {'texture': [ROUNDEL_OUT]}

ABOUT = {
    'a8898': "S.E.5 A8898 of No. 60 Squadron, early summer 1917 (after P. Endsleigh Castle's profile): a red nose, a "
             "red band edged in white across the rear fuselage, a white fin with a green fern leaf, and the "
             "serial on the fin's base. Its red wheel covers are not drawn: the covers wear the dope that the wings' "
             "edges wear.",
    'mccudden': "Captain James McCudden's S.E.5a B4863 of 56 Squadron, autumn 1917: the RFC roundel and a white "
                "G on the fuselage and the squadron's white band ahead of the tail.",
}

LIVERIES = {
    'a8898': {
        'texture': [ROUNDEL_OUT,
                    dict(op='draw', draw=a8898_forward, parts=r'/fuselage$', shade=LINEN_SHADE, contrast=0.6),
                    dict(op='draw', draw=a8898_bay, parts=r'/fuselage$', shade=BAY_SHADE, contrast=0.6),
                    dict(op='draw', draw=a8898_roundel, parts=r'/fuselage$', shade=LINEN_SHADE, contrast=0.6),
                    dict(op='draw', draw=a8898_stripe, parts=r'/fuselage$', shade=LINEN_SHADE, contrast=0.6),
                    dict(op='draw', draw=a8898_fin, parts=r'/derive$', shade=LINEN_SHADE, contrast=0.6)],
    },
    'mccudden': {
        'texture': [dict(op='draw', draw=mccudden_marks, parts=r'/fuselage$')],
    },
}
