"""The Sopwith Triplane's liveries: see aclivery.py; acdetail.py build paints them over the clean skins and wears
them as it wears the default. The default is the clean skin's, a plain machine of the Royal Naval Air Service: PC10
over clear-doped linen, a bare cowl, a khaki fin and wheel covers, and the serial that the model wears on its
plate, N5912's, the Royal Air Force Museum's.

The liveries are 10 Naval Squadron's B Flight of 1917, the Black Flight, which Raymond Collishaw led: each machine's
name in white under the cockpit, its own serial on the plate, and a black cowl, fin and wheel covers; and 8 Naval
Squadron's 'Dixie II'. Every mark is drawn from each texel's place on the model. The cowl and the wheel covers are
materials of the conversion's own (aircraft/sopwith-triplane/finishes.py), which a livery's .skin swaps for its
black: SWAPS, which finishes.py writes into each .skin after acdetail.py has written it.

The Black Flight's serials. Collishaw flew several machines as 'Black Maria' (N5490 to 7 June 1917, then N5492, then
the twin-gun N533 in July): N5492 here, the single-gun machine of his June. Alexander's 'Black Prince' was N5487 and
Reid's 'Black Roger' N5483 (the Museum of Flight for N5487; the RAF Museum's Walker record of individual machines
for both). Sharman was killed in N6307 on 22 July 1917, the machine of seven of his eight victories. Nash's 'Black
Sheep' is N5376 here, the machine he was shot down in on 25 June 1917 by most accounts; the Walker record gives it
as N5492, which the others give to Collishaw: that serial is not settled. The flight's machines also wore a letter
aft of the roundel, which is not drawn."""
import numpy as np
import marks

AIRCRAFT = 'sopwith-triplane'

SERIF = '/System/Library/Fonts/Supplemental/Times New Roman Bold.ttf'
SANS = '/System/Library/Fonts/Supplemental/Arial Bold.ttf'
BLOCK = '/System/Library/Fonts/Supplemental/Arial Black.ttf'

WHITE = (234, 233, 227)                         # the conversion's white, the roundels' and the plate's
INK = (19, 21, 23)                              # and its serial's black
BLACK = (40, 41, 44)                            # the flight's black paint, as finishes.py's black is

# The serial's plate on each side of the rear fuselage, in the OBJ's axes: along x, and up; and the middle of
# the serial that the model wears on it, whose digits stand 5.5 cm tall.
PLATE = (-1.6645, -1.3241, -0.0861, 0.0451)
SERIAL = (-1.4947, -0.0316, 0.055)
NAME = (0.95, 0.20)                             # the middle of a name, under the cockpit


def plate(P, N):
    """The plate and all that stands on it, the model's own digits too, in the plate's white."""
    x, y = P['x'], P['y']
    inside = (x > PLATE[0] - 0.001) & (x < PLATE[1] + 0.001) & (y > PLATE[2] - 0.001) & (y < PLATE[3] + 0.001)
    return marks.colours(WHITE, x.shape), (inside & (np.abs(P['z']) > 0.12)).astype(np.float32)


def serial(text):
    """The plate with another machine's serial, as large as the model's own and where it is."""
    def draw(P, N):
        return marks.layers(plate(P, N), marks.lettered(text, SANS, SERIAL[0], SERIAL[1], SERIAL[2], P, N,
                                                        colour=INK + (255,)))
    return draw


def name(text, font=SERIF, height=0.075):
    """A machine's name in white capitals on each side, under the cockpit."""
    def draw(P, N):
        return marks.lettered(text, font, NAME[0], NAME[1], height, P, N, colour=WHITE + (255,))
    return draw


def fin(P, N):
    """The fin: the tail's upright surface ahead of the rudder's hinge, above the tailplane."""
    return (P['x'] > -2.335) & (P['x'] < -1.55) & (P['y'] > 0.32) & (np.abs(P['z']) < 0.04)


def black_flight(called, number):
    return {'fuselage': [dict(op='draw', draw=name(called)), dict(op='draw', draw=serial(number))],
            'tail': [dict(op='fill', to=BLACK, where=fin)]}


LIVERIES = {
    'black-maria': black_flight('BLACK MARIA', 'N5492'),
    'black-prince': black_flight('BLACK PRINCE', 'N5487'),
    'black-roger': black_flight('BLACK ROGER', 'N5483'),
    'black-death': black_flight('BLACK DEATH', 'N6307'),
    'black-sheep': black_flight('BLACK SHEEP', 'N5376'),
    # N6290 'Dixie II' of 8 Naval Squadron, as the Shuttleworth Collection's flying reproduction wears it: the name
    # in white block capitals, its own serial, a black cowl and wheel covers and a khaki fin. Its white band edged
    # in red round the rear fuselage and its fin's triangle are not drawn.
    'dixie': {'fuselage': [dict(op='draw', draw=name('DIXIE II', BLOCK, 0.11)), dict(op='draw', draw=serial('N6290'))]},
}

# The materials a livery swaps that are no skin of the detail recipe, each for another of the aircraft's: the cowl
# and the nose's sheet metal, and the wheels' covers, in black.
SWAPS = {livery: {'cowl': 'black', 'disc': 'black'} for livery in LIVERIES}

# What of the clean skins is one machine's marking, painted out before the wear is laid (acdetail.py): the serial's
# digits, or the wear's shadows and shine would draw them under every livery's own.
UNDER = {'fuselage': [dict(op='draw', draw=plate)]}

ABOUT = {
    'black-maria': "10 Naval Squadron's 'Black Maria', Raymond Collishaw's, who led the Black Flight, 1917.",
    'black-prince': "10 Naval Squadron's 'Black Prince', Marcus Alexander's, of Collishaw's Black Flight, 1917.",
    'black-roger': "10 Naval Squadron's 'Black Roger', Ellis Reid's (some say 'Black George'), of the Black Flight, 1917.",
    'black-death': "10 Naval Squadron's 'Black Death', John Sharman's, of the Black Flight, 1917.",
    'black-sheep': "10 Naval Squadron's 'Black Sheep', Gerald Nash's, of the Black Flight, 1917.",
    'dixie': "8 Naval Squadron's N6290 'Dixie II', as the Shuttleworth Collection's flying reproduction wears it.",
}
