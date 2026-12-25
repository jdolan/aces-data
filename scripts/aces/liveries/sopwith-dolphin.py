"""The Sopwith Dolphin's liveries: see aclivery.py. The default is the clean skin's: PC10 over the fuselage's linen,
the roundel on each side and a tricolour rudder, with no unit's marks. acdetail.py build paints these over the clean
skins and wears them as it wears the default."""
import numpy as np
import marks

AIRCRAFT = 'sopwith-dolphin'
SANS = '/System/Library/Fonts/Supplemental/Arial Bold.ttf'

WHITE = (232, 230, 222)

def sides(P, N):
    """The fuselage's two flat sides aft of the roundel, where the marks lie."""
    return (np.abs(N['z']) > 0.7) & (P['x'] < -0.25)


def squadron_marks(P, N):
    """A Dolphin of 19 Squadron: aft of the roundel on each side the machine's white letter T, 0.36 m tall, then
    the squadron's white dumbbell, two discs joined by a bar, clear of the serial's plate, which is a part of the
    model and keeps the default's serial."""
    x, y = P['x'], P['y']
    flat = np.abs(N['z']) > 0.7
    white = marks.colours(WHITE, x.shape)
    items = [marks.lettered('T', SANS, -0.72, 0.15, 0.36, P, N, colour=WHITE + (255,))]
    cx, cy, r, half = -1.24, 0.13, 0.085, 0.15
    d = np.maximum(r - np.hypot(np.abs(x - cx) - half, y - cy),
                   np.minimum(0.028 - np.abs(y - cy), half - np.abs(x - cx)))
    items.append((white, np.where(flat, marks.cover(d), 0).astype(np.float32)))
    return marks.layers(*items)


ABOUT = {
    'no19': "A Sopwith Dolphin of 19 Squadron, 1918, as Major A. D. Carter's T was marked: on the default's PC10 "
            "the machine's white letter and the squadron's white dumbbell aft of the roundel.",
}

LIVERIES = {
    'no19': {
        'fuselage': [dict(op='draw', draw=squadron_marks, where=sides)],
    },
}
