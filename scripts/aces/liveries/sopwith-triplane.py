"""The Sopwith Triplane's liveries: see aclivery.py. The default is a plain machine of the Royal Naval Air Service:
no name, no flight letter, a serial of the Sopwith-built batch, a bare cowl and a khaki fin and wheel covers. The
source's own paint is Raymond Collishaw's 'Black Maria' of 10 Naval Squadron's B Flight, the Black Flight, in 1917:
its name in a swatch of the fuselage's palette, which both sides of the fuselage sample, its letter C and its
serial. That is the livery black-maria, and the flight's other four, which differed from it only by their names,
are liveries too. Their serials are not agreed, so each keeps Collishaw's. Their black cowlings, fins and wheel
covers are materials that their .skin files swap (aircraft/sopwith-triplane/finishes.py)."""

AIRCRAFT = 'sopwith-triplane'

NAME = '/System/Library/Fonts/Supplemental/Times New Roman Bold.ttf'


def named(name):
    # The name's swatch in fuselage.jpg, painted over in its olive and written in small capitals as
    # tall as the default's.
    return {'fuselage': [dict(op='text', rect=(150, 556, 732, 642), ground=(68, 61, 33), font=NAME,
                              smallcaps=True, cap=51, text='\u2018%s\u2019' % name)]}


KHAKI = (68, 61, 33)            # the clean skins' khaki, fuselage and wings alike
SERIAL = '/System/Library/Fonts/Supplemental/Arial Bold.ttf'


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

ABOUT = {
    'black-maria': "10 Naval Squadron's 'Black Maria', Raymond Collishaw's, who led the Black Flight, 1917.",
    'black-prince': "10 Naval Squadron's 'Black Prince', Marcus Alexander's, of Collishaw's Black Flight, 1917.",
    'black-roger': "10 Naval Squadron's 'Black Roger', Ellis Reid's (some say 'Black George'), of the Black Flight, 1917.",
    'black-death': "10 Naval Squadron's 'Black Death', John Sharman's, of the Black Flight, 1917.",
    'black-sheep': "10 Naval Squadron's 'Black Sheep', Gerald Nash's, of the Black Flight, 1917.",
}

LIVERIES = {
    'black-maria': named('Black Maria'),
    'black-prince': named('Black Prince'),
    'black-roger': named('Black Roger'),
    'black-death': named('Black Death'),
    'black-sheep': named('Black Sheep'),
}
