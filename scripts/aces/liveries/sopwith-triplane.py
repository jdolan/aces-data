"""The Sopwith Triplane's liveries: see aclivery.py. The default is a plain machine of the Royal Naval Air Service:
no name, no flight letter, a serial of the Sopwith-built batch, a bare cowl and a khaki fin and wheel covers. The
source's own paint is Raymond Collishaw's 'Black Maria' of 10 Naval Squadron's B Flight, the Black Flight, in 1917:
its name in a swatch of the fuselage's palette, which both sides of the fuselage sample, its letter C and its
serial. That is the livery black-maria, and the flight's other four, which differed from it only by their names,
are liveries too, each with its own serial and its pilot's initial for a letter, as the sources below have them.
Their black cowlings, fins and wheel covers are materials that their .skin files swap
(aircraft/sopwith-triplane/finishes.py).

The Black Flight's serials and letters. Collishaw flew several machines as 'Black Maria' (N5490 to 7 June 1917, then
N5492, then the twin-gun N533 in July): the source's N533 and C stay. Alexander's 'Black Prince' was N5487, lettered
A, and Reid's 'Black Roger' N5483, lettered R (the Museum of Flight for N5487; the RAF Museum's Walker record of
individual machines for both, and for the letters). Sharman was killed in N6307 on 22 July 1917, the machine of seven
of his eight victories: no source found gives its letter, so 'Black Death' wears none. Nash's 'Black Sheep' is N5376
here, the machine he was shot down in on 25 June 1917 by most accounts, lettered N; the Walker record gives it as
N5492, which the others give to Collishaw: that serial is not settled."""

import os, tempfile

AIRCRAFT = 'sopwith-triplane'

NAME = '/System/Library/Fonts/Supplemental/Times New Roman Bold.ttf'


KHAKI = (68, 61, 33)            # the clean skins' khaki, fuselage and wings alike
SERIAL = '/System/Library/Fonts/Supplemental/Arial Bold.ttf'
LETTER = (850, 595, 1080, 838)  # the flight letter's swatch in fuselage.jpg


def lettered(letter):
    """The fuselage's sheet with one flight letter on its swatch, as large as the source's C and where it is; the
    step that lays it. (aclivery.py's `text` fits a word to a rectangle's width, which a lone letter overfills.)"""
    from PIL import Image, ImageDraw, ImageFont
    x0, y0, x1, y1 = LETTER
    tall, wide = 206, 186                               # the C's height and width, in texels
    font = next(f for f in (ImageFont.truetype(SERIAL, size) for size in range(400, 20, -1))
                if f.getbbox(letter)[3] - f.getbbox(letter)[1] <= tall)
    box = font.getbbox(letter)
    one = Image.new('RGB', (wide + 40, tall + 40), KHAKI)
    ImageDraw.Draw(one).text(((wide + 40 - box[0] - box[2]) / 2, (tall + 40 - box[1] - box[3]) / 2), letter, font=font,
                             fill=(240, 238, 230))
    sheet = Image.new('RGB', (2048, 2048), KHAKI)
    sheet.paste(one, ((x0 + x1 - one.size[0]) // 2 + 3, (y0 + y1 - one.size[1]) // 2))
    path = os.path.join(tempfile.gettempdir(), 'aces-sopwith-triplane-letter-%s.png' % letter)
    sheet.save(path)
    return dict(op='image', image=path, texels=lambda x, y: (x >= x0) & (x < x1) & (y >= y0) & (y < y1))


def named(name, serial=None, letter='C'):
    """One of the Black Flight: its name in the name's swatch, painted over in its olive and written in small capitals
    as tall as the source's; its own serial; and its letter, or none, where it is not Collishaw's C. (The tailplane's
    letter is painted out of every livery: UNDER.)"""
    steps = [dict(op='text', rect=(150, 556, 732, 642), ground=KHAKI, font=NAME, smallcaps=True, cap=51,
                  text='\u2018%s\u2019' % name)]
    if serial:
        steps.append(dict(op='text', rect=(296, 744, 586, 882), ground=(255, 255, 255), colour=(0, 0, 0), font=SERIAL,
                          text=serial, fill=0.9, cap=84))
    if letter != 'C':
        steps.append(lettered(letter) if letter else dict(op='text', rect=LETTER, ground=KHAKI, font=NAME, text=' '))
    return {'fuselage': steps}


def plain(rect):
    """A rectangle of a clean skin painted over in its khaki."""
    return dict(op='text', rect=rect, ground=KHAKI, font=NAME, text=' ')


# The default: the name and the letter painted out, and a serial of its own. The wings' sheet has the letter too,
# which the tailplane's top samples (and shows in a mirror on one half).
DEFAULT = {
    'fuselage': [plain((140, 540, 750, 660)), plain((850, 595, 1080, 838)),
                 dict(op='text', rect=(296, 744, 586, 882), ground=(255, 255, 255), colour=(0, 0, 0), font=SERIAL,
                      text='N5454', fill=0.9, cap=84)],
    'wings': [plain((1270, 1015, 1505, 1260))],
}

# What of the clean skins is one man's marking: painted out before the wear is laid (acdetail.py), or the wear's
# shadows and shine draw the name, the letter and the serial's plate under every livery that has none there.
UNDER = {
    'fuselage': [plain((140, 540, 750, 660)), plain((850, 595, 1080, 838)), plain((280, 728, 602, 898))],
    'wings': [plain((1270, 1015, 1505, 1260))],
}

BLOCK = '/System/Library/Fonts/Supplemental/Arial Black.ttf'

# N6290 'Dixie II' of 8 Naval Squadron, as the Shuttleworth Collection's flying reproduction wears it: the name in
# white block capitals with its numeral beside it (beneath, on the real one, where it was too small to read
# here), no flight letter, and its own serial. The name's panel is the
# whole of the swatch that the two sides sample behind the cowl (texels 155 to 745 by 502 to 692, 55 cm by 17 on
# the model), so the name is as large as that holds, about a third of the real one's. Its white band edged in red
# round the rear fuselage and its white fin with a triangle are not here: the sides are one swatch that every
# panel samples, and the fin is a plain paint. Its cowl and wheel covers are black, its fin is not.
DIXIE = {'fuselage': [dict(op='text', rect=(150, 498, 752, 696), ground=KHAKI, font=BLOCK, cap=116, text='DIXIE II'),
                      plain((850, 595, 1080, 838)),
                      dict(op='text', rect=(296, 744, 586, 882), ground=(255, 255, 255), colour=(0, 0, 0),
                           font=SERIAL, text='N6290', fill=0.9, cap=84)]}

ABOUT = {
    'black-maria': "10 Naval Squadron's 'Black Maria', Raymond Collishaw's, who led the Black Flight, 1917.",
    'black-prince': "10 Naval Squadron's 'Black Prince', Marcus Alexander's, of Collishaw's Black Flight, 1917.",
    'black-roger': "10 Naval Squadron's 'Black Roger', Ellis Reid's (some say 'Black George'), of the Black Flight, 1917.",
    'black-death': "10 Naval Squadron's 'Black Death', John Sharman's, of the Black Flight, 1917.",
    'black-sheep': "10 Naval Squadron's 'Black Sheep', Gerald Nash's, of the Black Flight, 1917.",
    'dixie': "8 Naval Squadron's N6290 'Dixie II', as the Shuttleworth Collection's flying reproduction wears it.",
}

LIVERIES = {
    'black-maria': named('Black Maria'),
    'black-prince': named('Black Prince', 'N5487', 'A'),
    'black-roger': named('Black Roger', 'N5483', 'R'),
    'black-death': named('Black Death', 'N6307', None),
    'black-sheep': named('Black Sheep', 'N5376', 'N'),
    'dixie': DIXIE,
}
