"""Writes the parts and the scenarios of one of the maps built from surveys: vosges, argonne, flanders, st-mihiel or grappa.

Each map's parts are the sun (_world), the trees and the grass (_vegetation), the eight ground fields that its heightmap
levels (_aerodromes), and the guns along its front (_guns); its scenarios import them. Grappa has as yet its sun, its trees and grass and
its fields alone, its heights those in the table below. Flanders keeps the trees and the
grass that it has, and has the villages that the chart names besides (_landmarks). The fields are on the flats painted
into the map's xcf; the front is a polyline read off its front.png. Ground heights are read from the 16-bit heightmap
that the map's build exports from the xcf, `make <map>` in src/aces/maps. The script needs Pillow and numpy.

The shipped parts have been edited since this wrote them, so DO NOT RUN IT OVER THEM: vosges's and st-mihiel's `_vegetation.ent` have two more kinds of
tree than this writes (a beech and an elm, seeds 31 and 32, each of the map's `charts/<map>/trees` mask), and argonne's `_world.ent`, `_vegetation.ent` and
`_aerodromes.ent` begin "The argonne's" where this writes "The Argonne's". Flanders's and grappa's `_world`, `_vegetation` and `_aerodromes` are what this
writes without a heightmap, as of 2026-12-29. What it writes with one, the guns and the scenarios, is not checked here: the heightmaps are made by
`make <map>` and are not kept.

A map whose terrain is not yet built is given no heightmap, or `-`: it gets its sun, its trees and grass and its fields alone,
whose heights the table below has, which is what its build needs of a sortie.

A map with a ring (see `terrainfu ring`) has blocks of 4096 units, so that its trees would be grouped, for drawing, by blocks four times
as large as before: `--vegetation-cell 1024` gives each tree's misc_vegetation a "cell" of that many units, which the client groups them
by instead of by the map's blocks.

Usage: python3.14 scripts/aces/ign_scenarios.py <map> [build/aces/images/<map>-heightmap.png|-] [target/aces] [--vegetation-cell UNITS]
"""
import math, os, sys

CELL = None
if '--vegetation-cell' in sys.argv:
    at = sys.argv.index('--vegetation-cell')
    CELL = int(sys.argv[at + 1])
    del sys.argv[at:at + 2]

MAP = sys.argv[1]
HM = None
if len(sys.argv) > 2 and sys.argv[2] != '-':
    import numpy as np
    from PIL import Image
    HM = np.array(Image.open(sys.argv[2])).astype(float)
ROOT = sys.argv[3] if len(sys.argv) > 3 else 'target/aces'
D = '%s/scenarios/%s' % (ROOT, MAP)
os.makedirs(D, exist_ok=True)

# the heights, in metres, of the heightmap's black and white, as the Makefile in src/aces/maps gives them
LOW, HIGH = {'vosges': (200, 1450), 'argonne': (100, 400), 'flanders': (0, 100), 'st-mihiel': (150, 450),
             'grappa': (0, 2000)}[MAP]
# and the half of the map's side, in metres
HALF = {'vosges': 9000, 'argonne': 9000, 'flanders': 8112, 'st-mihiel': 9000, 'grappa': 10000}[MAP]
N = 0 if HM is None else HM.shape[0]


def ground(x, y):
    px = min(N - 1, max(0, int((x + HALF) / (2 * HALF) * (N - 1))))
    py = min(N - 1, max(0, int((HALF - y) / (2 * HALF) * (N - 1))))
    return HM[py, px] / 65535 * (HIGH - LOW) + LOW


def g(v):
    return ('%.2f' % v).rstrip('0').rstrip('.')


# F1..F4 for the Entente (French), G1..G4 for the Central Powers: id, team, x, y, z, yaw, name
FIELDS = {
    'vosges': [
        ('f1', 1, 2625, -4125, 299.92, 20, 'Thann'), ('f2', 1, 0, -3187.5, 319.46, 20, 'Masevaux'),
        ('f3', 1, -1312.5, -7312.5, 322.44, 10, 'Dannemarie'), ('f4', 1, -5062.5, -7125, 362.06, 8, 'Belfort'),
        ('g1', 2, 5625, -6750, 282.32, 160, 'Cernay'), ('g2', 2, 6937.5, -1312.5, 272.22, 195, 'Bollwiller'),
        ('g3', 2, 6750, 2062.5, 265.77, 186, 'Ensisheim'), ('g4', 2, 7500, 5625, 249.2, 198, 'Colmar')],
    'argonne': [
        ('f1', 1, 937.5, -2437.5, 184.07, 110, 'Les Islettes'), ('f2', 1, 3375, -4687.5, 217.88, 110, 'Sainte-Menehould'),
        ('f3', 1, 6562.5, -5062.5, 248.57, 110, 'Clermont-en-Argonne'), ('f4', 1, 5062.5, -7687.5, 238.59, 110, 'Vadelaincourt'),
        ('g1', 2, -750, 1687.5, 180.66, 287, 'Binarville'), ('g2', 2, 3750, 4875, 233.58, 277, 'Grandpre'),
        ('g3', 2, 1312.5, 6187.5, 217.02, 280, 'Vouziers'), ('g4', 2, -4125, 7312.5, 176.37, 271, 'Buzancy')],
    'flanders': [
        ('f1', 1, -6375, 1312.5, 17.54, 350, 'Brielen'), ('f2', 1, -3562.5, -2812.5, 22.82, 15, 'Kruisstraat'),
        ('f3', 1, -6000, -2062.5, 23.56, 8, 'Vlamertinge'), ('f4', 1, -7500, -3937.5, 24.09, 15, 'Dikkebus'),
        ('g1', 2, -1687.5, -6562.5, 56.27, 165, 'Hollebeke'), ('g2', 2, -4500, 4312.5, 18.77, 190, 'Pilckem'),
        ('g3', 2, 3562.5, -6750, 21.48, 165, 'Zandvoorde'), ('g4', 2, 2062.5, 6187.5, 25.29, 195, 'Poelcappelle')],
    'st-mihiel': [
        ('f1', 1, 1312.5, -8062.5, 242.92, 99, 'Saint-Agnant'), ('f2', 1, -7687.5, 5812.5, 217.35, 340, 'Lacroix'),
        ('f3', 1, 8250, -6937.5, 229.32, 160, 'Bouconville'), ('f4', 1, -8062.5, -7312.5, 224.18, 20, 'Han-sur-Meuse'),
        ('g1', 2, 7687.5, -4125, 228.56, 200, 'Richecourt'), ('g2', 2, -3750, 6375, 283.35, 169, 'Spada'),
        ('g3', 2, 4500, -750, 233.19, 200, 'Buxieres'), ('g4', 2, 7125, 1875, 228.78, 200, 'Nonsard')],
    # Italy's to the south, with Casoni where the box can hold it, and Austria-Hungary's up the valleys behind Grappa
    'grappa': [
        ('f1', 1, -5450, -7965, 157.35, 90, 'Casoni'), ('f2', 1, 2100, -9200, 96.71, 90, 'Asolo'),
        ('f3', 1, 9000, -8100, 124.18, 90, 'Cornuda'), ('f4', 1, 2875, -2195, 207.16, 90, 'Cavaso'),
        ('g1', 2, -3675, 9250, 429.48, 270, 'Feltre'), ('g2', 2, 4415, 4655, 250.22, 270, 'Quero'),
        ('g3', 2, 7025, 1935, 165.59, 270, 'Segusino'), ('g4', 2, 1665, 3455, 337.53, 270, 'Alano')],
}[MAP]
# the fields whose long axis runs north and south
NS = {'argonne': [f[0] for f in FIELDS], 'st-mihiel': ['f1'], 'grappa': [f[0] for f in FIELDS]}.get(MAP, [])

# the front, from the side of the Entente to the other's: a polyline, and the unit vector that points to the Central Powers
FRONT = {
    'vosges': [(500, 7500), (2000, 6000), (2860, 4500), (2975, 3000), (2915, 1500), (2610, 0), (2780, -1500), (3370, -3000),
               (3670, -4500), (3735, -6000), (3480, -7500)],
    'argonne': [(-7500, -134), (-6000, -413), (-4500, -680), (-3000, -1070), (-1500, -1150), (0, -850), (1500, -300),
                (3000, 380), (4500, 830), (6000, 1350), (7500, 1970)],
    'flanders': [(-7313, 6346), (-6331, 4565), (-5558, 3229), (-4081, 2560), (-2745, 1336), (-1126, 1001), (0, -334),
                 (634, -1780), (211, -3337), (-564, -4450), (-2044, -5451), (-3524, -6228), (-4794, -7117)],
    # the salient, from the north edge round its tip by the Meuse to the east edge
    'st-mihiel': [(-3873, 9000), (-4393, 7230), (-6227, 3340), (-8431, -1105), (-7555, -3664), (-4402, -5113), (0, -6116),
                  (4401, -5447), (8070, -5332), (9000, -5095)],
    # from the Brenta over Grappa's northern ridges and Monte Tomba to the Piave, and down it
    'grappa': [(-10262, 2065), (-8985, 2711), (-6577, 1654), (-3070, 2680), (-870, 2390), (1299, 1430), (4244, 526),
               (6453, 128), (8625, -830), (10000, -1300)],
}.get(MAP)
# St-Mihiel's front curves about, and no one bearing points across it: the Central Powers are on its left
TOWARD = {'argonne': (0, 1), 'st-mihiel': None, 'grappa': (0, 1)}.get(MAP, (1, 0))

TITLE = {'vosges': 'Vosges', 'argonne': 'the Argonne', 'flanders': 'Flanders', 'st-mihiel': 'St-Mihiel', 'grappa': 'Grappa'}[MAP]


def front_at(f):
    seg = [math.dist(FRONT[i], FRONT[i + 1]) for i in range(len(FRONT) - 1)]
    d = f * sum(seg)
    for i, s in enumerate(seg):
        if d <= s or i == len(seg) - 1:
            t = min(d / s, 1)
            a, b = FRONT[i], FRONT[i + 1]
            tx, ty = (b[0] - a[0]) / s, (b[1] - a[1]) / s
            return a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, tx, ty
        d -= s


def normal(tx, ty):
    if TOWARD is None:
        return -ty, tx
    nx, ny = ty, -tx
    return (nx, ny) if nx * TOWARD[0] + ny * TOWARD[1] > 0 else (-nx, -ny)


def side(team, f, back, along=0):
    """A place on the front at f, back metres behind it on its team's side."""
    x, y, tx, ty = front_at(f)
    nx, ny = normal(tx, ty)
    s = 1 if team == 2 else -1
    return x + s * nx * back + tx * along, y + s * ny * back + ty * along, tx, ty, nx, ny


# ---------------------------------------------------------------------------------------------------------- the parts
def write(name, text):
    open('%s/%s' % (D, name), 'w').write(text)


# the sun's strength at noon: Italy's, where snow would else be lit no brighter than the haze
SUN = {'grappa': '1.4'}.get(MAP, '1.0')

write('_world.ent', '''// %s's sun, a part for the scenario editor to import: the sun's light and the target that it shines at.

{
	"intensity" "%s"
	"color" "1 0.95 0.85"
	"target" "sun"
	"origin" "0 0 4000"
	"classname" "light_sun"
}

{
	"targetname" "sun"
	"origin" "0 0 0"
	"classname" "info_null"
}
''' % (TITLE[0].upper() + TITLE[1:], SUN))

# The trees, to the hectare of the forest that the terrain map paints (a pixel whose green is half or more): Verdun's, which its
# four hundred and fifty thousand trees a map were converted to, halved here, as this map has a hundred and fifty times its forest
# and a player sees far less of each tree on it. The Vosges' conifers are doubled, as the mountain's are fir and beech.
TREES = [('oak1', 5.3), ('oak2', 5.3), ('oak3', 5.3), ('oak4', 5.3), ('elm1', 4.0), ('elm2', 4.0),
         ('beech1', 5.1), ('beech2', 5.1), ('beech3', 5.1), ('poplar1', 4.7)] + \
        [('pine%d' % i, 1.6) for i in range(1, 9)] + [('fir1', 1.6), ('fir2', 1.6)]
THIN = .5
veg = ['// %s\'s trees and grass, a part for the scenario editor to import: the woods that the terrain map paints, and the grass between\n'
       '// them, which grow where their masks are half or more and nowhere else, and the trees at so many to the hectare of the forest.\n'
       '// The client keeps them clear of the scenario\'s fields, guns, windsocks and hangars by their bounds.\n' % (TITLE[0].upper() + TITLE[1:])]
for i, (m, d) in enumerate(TREES):
    d *= THIN * (2 if MAP in ('vosges', 'grappa') and m.startswith(('pine', 'fir')) else 1)
    # the mask is the level's terrain map, charts/<map>/terrain, its green, which the client game reads by default
    veg.append('{\n\t"seed" "%d"\n\t"height" "15 25"\n\t"size" "%d %d"\n'
               '\t"density" "%s"\n\t"model" "models/mapobjects/trees/%s/%s.obj"\n\t"origin" "0 0 2000"\n%s\t"classname" "misc_vegetation"\n}\n'
               % (i + 1, 2 * HALF, 2 * HALF, g(d), m, m, '' if CELL is None else '\t"cell" "%d"\n' % CELL))
for i in range(3):
    # the mask is the level's grass mask, charts/<map>/grass, and the colour map its ground, textures/<map>/ground, by default
    veg.append('{\n\t"seed" "%d"\n\t"radius" "300"\n\t"spacing" "1.565"\n\t"height" "0.3 0.75"\n\t"size" "%d %d"\n'
               '\t"model" "models/mapobjects/grass/grass%d/grass%d.obj"\n'
               '\t"origin" "0 0 2000"\n\t"classname" "misc_grass"\n}\n' % (i + 1, 2 * HALF, 2 * HALF, i + 1, i + 1))
# Flanders keeps Cappy's blocks, which it has
if MAP != 'flanders':
    write('_vegetation.ent', '\n'.join(veg))

# the fields
aero = ['// %s\'s ground fields, a part for the scenario editor to import: the eight flats that the map\'s heightmap levels, four to a\n'
        '// team, each with its eight spawn points, four hangars and a windsock. None keeps an aircraft, so each is idle until a scenario\n'
        '// gives it an `aircraft` list. A field takes off toward the front. A scenario may move or resize it.\n' % (TITLE[0].upper() + TITLE[1:])]
for fid, team, x, y, z, yaw, name in FIELDS:
    mins, maxs = ('-187.5 -375 -5', '187.5 375 25') if fid in NS else ('-375 -187.5 -5', '375 187.5 25')
    aero.append('\n{\n\t"classname" "func_aerodrome_team%d"\n\t"targetname" "%s"\n\t"name" "%s"\n\t"origin" "%s %s %s"\n\t"mins" "%s"\n\t"maxs" "%s"\n}\n'
                % (team, fid, name, g(x), g(y), g(z), mins, maxs))
    h = math.radians(yaw)
    fx, fy = math.cos(h), math.sin(h)
    lx, ly = -fy, fx
    zi = int(round(z))
    # the spawns stand 40 m ahead of the hangars' doors, which leaves the chase camera room behind a tail, and
    # 47.25 m apart, which keeps the widest bomber, 42 m across, 5 m clear of the next
    for k in range(8):
        d, s = -300, (k - 3.5) * 47.25
        aero.append('\n{\n\t"classname" "info_aircraft_spawn"\n\t"target" "%s"\n\t"origin" "%s %s %d"\n\t"angles" "0 %d 0"\n}\n'
                    % (fid, g(x + fx * d + lx * s), g(y + fy * d + ly * s), zi + 2, yaw))
    ang = (round(yaw / 90) * 90) % 360
    for dy in (-105, -35, 35, 105):
        d = -355
        aero.append('\n{\n\t"classname" "func_hangar"\n\t"origin" "%s %s %d"\n\t"angle" "%d"\n}\n'
                    % (g(x + fx * d + lx * dy), g(y + fy * d + ly * dy), zi, ang))
    aero.append('\n{\n\t"classname" "func_windsock"\n\t"origin" "%s %s %d"\n\t"angle" "%d"\n}\n'
                % (g(x + fx * -140 + lx * 200), g(y + fy * -140 + ly * 200), zi, yaw))
write('_aerodromes.ent', ''.join(aero))

if HM is None:
    print('the sun, the trees and the fields written to', D)
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from place_hangars import place
    place(D)
    sys.exit(0)

# the villages and hills that the chart names, where Wikidata and the heightmap place them
VILLAGES = {
    'flanders': [('Ypres', -3807, -1578), ('Boezinge', -5854, 3300), ('Elverdinge', -8469, 2400), ('Langemarck', -1540, 5373),
                 ('Passchendaele', 5670, 3930), ('Zonnebeke', 3322, 847), ('Zillebeke', -1350, -3089), ('Gheluvelt', 3945, -3447),
                 ('St Eloi', -3383, -6151)],
    'st-mihiel': [('Montsec', 6067, -2285), ('St-Mihiel', -6597, -2289), ('Camp des Romains', -6622, -3764),
                  ('Chauvoncourt', -7799, -993), ('Apremont', 671, -6085), ('Loupmont', 3217, -4387), ('Woinville', 2182, -1450),
                  ('Heudicourt', 4988, 2500), ('Chaillon', 712, 4139), ('Vigneulles', 5395, 7906)],
    'grappa': [('Monte Grappa', -5861, -600), ('Monte Tomba', 1319, 1476), ('Monte Solarolo', -3554, 4392),
               ('Piave', 5997, 3216), ('Quero', 4158, 4978), ('Asolo', 3823, -8087), ('Possagno', 843, -2726),
               ('Crespano', -2563, -5325), ('Semonzo', -7293, -7664), ('Cavaso', 2002, -786), ('Pederobba', 5625, 278),
               ('Alano', 2283, 3754), ('Segusino', 5477, 5036)],
}.get(MAP, [])
if VILLAGES:
    marks = ['// %s\'s landmarks, a part for the scenario editor to import: the villages that the chart names.\n' % (TITLE[0].upper() + TITLE[1:])]
    # a field's marker names its village, and a landmark of the same name would be drawn as a second field
    names = {f[6] for f in FIELDS}
    for name, x, y in [v for v in VILLAGES if v[0] not in names]:
        marks.append('{\n\t"classname" "info_landmark"\n\t"name" "%s"\n\t"origin" "%d %d %d"\n}\n' % (name, x, y, int(ground(x, y)) + 10))
    write('_landmarks.ent', '\n'.join(marks))

# the guns
LG = 'models/mapobjects/artillery/light-gun/light-gun.obj'
FH = 'models/mapobjects/artillery/field-howitzer/field-howitzer.obj'
HH = 'models/mapobjects/artillery/heavy-howitzer/heavy-howitzer.obj'
# where each battery stands: its place along the front, how far behind it, and how far along, which a headless run of candidates
# found, as those whose rounds clear the ground to their targets on these two maps' mountains and ridges
BATTERIES = {
    'vosges': {1: [('Thann battery', FH, .3, 600, 0), ('Hartmannswillerkopf heavy battery', HH, .5, 600, 0), ('Aspach battery', FH, .7, 600, 0), ('Burnhaupt heavy battery', HH, .88, 600, 0)],
               2: [('Uffholtz battery', FH, .3, 1000, 0), ('Cernay heavy battery', HH, .5, 1000, 0), ('Wittelsheim battery', FH, .7, 600, 0), ('Ensisheim heavy battery', HH, .88, 600, 0)]},
    'argonne': {1: [('Vauquois battery', FH, .3, 1400, 0), ('Les Islettes heavy battery', HH, .5, 600, 0), ('Avocourt battery', FH, .7, 1000, 0), ('Hill 304 heavy battery', HH, .88, 600, 0)],
                2: [('Apremont battery', FH, .3, 600, 0), ('Binarville heavy battery', HH, .5, 600, 0), ('Montfaucon battery', FH, .7, 600, 0), ('Romagne heavy battery', HH, .88, 600, 0)]},
    'flanders': {1: [('Boezinge battery', FH, .15, 700, 0), ('St Jean heavy battery', HH, .38, 900, 0), ('Zillebeke battery', FH, .62, 700, 0), ('Voormezele heavy battery', HH, .85, 900, 0)],
                 2: [('Langemarck battery', FH, .15, 700, 0), ('Pilckem heavy battery', HH, .38, 900, 0), ('Gheluvelt battery', FH, .62, 700, 0), ('Hollebeke heavy battery', HH, .85, 900, 450)]},
    'st-mihiel': {1: [('Rouvrois battery', FH, .18, 900, 0), ('Maizey heavy battery', HH, .3, 500, 0), ('Ailly battery', FH, .55, 800, 0), ('Rambucourt heavy battery', HH, .93, 900, 0)],
                  2: [('Lamorville battery', FH, .12, 700, 0), ('Spada heavy battery', HH, .18, 900, 0), ('Camp des Romains battery', FH, .53, 1100, 0), ('Montsec heavy battery', HH, .9, 1900, 100)]},
    'grappa': {1: [('Col Caprile battery', FH, .15, 2600, 0), ('Pertica heavy battery', HH, .36, 2000, 0), ('Pederobba battery', FH, .72, 1600, 0), ('Onigo heavy battery', HH, .75, 2600, 0)],
               2: [('Cismon battery', FH, .13, 1600, 0), ('Schievenin heavy battery', HH, .42, 2800, 0), ('Alano battery', FH, .55, 1400, 0), ('Fener heavy battery', HH, .75, 2400, 0)]},
}.get(MAP)
# a map whose batteries are yet to be placed has its parts above, and no guns or scenarios
if BATTERIES is None:
    print('the sun, the trees, the fields and the landmarks written to', D)
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from place_hangars import place
    place(D)
    sys.exit(0)


def art(team, name, model, f, back, along):
    ox, oy, tx, ty, nx, ny = side(team, f, back, along)
    s = 1 if team == 2 else -1
    cx, cy = side(team, f, -150, along)[:2]     # the enemy trench, 150 m beyond the front
    ang = math.degrees(math.atan2(cy - oy, cx - ox)) % 360
    key = name.lower().replace(' ', '_')
    zo = int(ground(ox, oy)) + 500
    out = ''
    for k, (dx, dy, n) in enumerate(((0, 0, 1), (tx * 20, ty * 20, 4))):
        out += '{\n\t"classname" "func_artillery_team%d"\n' % team
        if k == 0:
            out += '\t"name" "%s"\n' % name
        out += '\t"model" "%s"\n\t"origin" "%d %d %d"\n\t"angle" "%d"\n\t"target" "%s_%d"\n}\n' % (model, ox + dx, oy + dy, zo, ang, key, n)
    for n in range(6):
        d = (n - 2.5) * 120
        px, py = side(team, f, -150, along + d)[:2]
        out += '{\n\t"classname" "info_notnull"\n\t"targetname" "%s_%d"\n\t"team" "%s"\n\t"origin" "%d %d %d"\n}\n' % (key, n + 1, key, px, py, int(ground(px, py)) + 500)
    return out


# where a gun would stand in water, on a road or in a building, how far behind the front and along it it stands instead
NUDGE = {'flanders': {('func_flak', 1, .22): (700, 350), ('func_flak', 2, .52): (700, 550),
                      ('func_flak', 2, .8): (600, 400)},
         'st-mihiel': {('func_flak', 2, .8): (700, 300)},
         'grappa': {('func_flak', 1, .22): (1400, 700), ('func_flak', 1, .52): (550, 300), ('func_flak', 2, .22): (800, 500),
                    ('func_flak', 2, .52): (550, 300)}}.get(MAP, {})


def gun(cls, team, f, back, along=0):
    back, along = NUDGE.get((cls, team, f), (back, along))
    x, y, tx, ty, nx, ny = side(team, f, back, along)
    s = 1 if team == 2 else -1
    ang = math.degrees(math.atan2(-s * ny, -s * nx)) % 360
    return '{\n\t"classname" "%s_team%d"\n\t"origin" "%d %d %d"\n\t"angle" "%d"\n}\n' % (cls, team, x, y, int(ground(x, y)) + 500, ang)


gunsOut = ['// %s\'s guns, a part for the scenario editor to import: the artillery, the anti-aircraft guns and the machine-gun nests of\n'
           '// both teams along the front, each behind its own trench. A battery shells the other team\'s trench, a pair of guns to a battery.\n'
           % (TITLE[0].upper() + TITLE[1:])]
for team in (1, 2):
    for name, model, f, back, along in BATTERIES[team]:
        gunsOut.append(art(team, name, model, f, back, along))
gunsOut.append('// The anti-aircraft guns\n')
for t in (1, 2):
    for f in (.22, .52, .8):
        gunsOut.append(gun('func_flak', t, f, 700, 200 * t))
if MAP == 'st-mihiel':
    # and a nest on the summit of Montsec, from which the Germans watched the plain for four years
    gunsOut.append('{\n\t"classname" "func_machine_gun_nest_team2"\n\t"origin" "6067 -2285 %d"\n\t"angle" "270"\n}\n'
                   % (int(ground(6067, -2285)) + 500))
write('_guns.ent', '\n'.join(gunsOut))
print('parts written to', D)


# ------------------------------------------------------------------------------------------------------ the scenarios
import re


def kv(b):
    return dict(re.findall(r'"([^"]+)" "([^"]*)"', b))


fields = {}
cur = None
for b in re.findall(r'\{\n.*?\n\}\n', open(D + '/_aerodromes.ent').read(), flags=re.S):
    d = kv(b)
    if d['classname'].startswith('func_aerodrome'):
        cur = d['targetname']
        fields[cur] = {'aero': b, 'rest': [], 'd': d}
    else:
        fields[cur]['rest'].append(b)


def field(tn, ac, obj=None):
    extra = '\t"aircraft" "%s"\n' % ac + ('\t"objective" "%s"\n' % obj if obj else '')
    return '\n'.join([fields[tn]['aero'].replace('\n}\n', '\n' + extra + '}\n')] + fields[tn]['rest'])


def strip(f):
    return re.sub(r'(?m)^//.*\n', '', open(D + '/' + f).read()).strip('\n')


def airstart(tn, name, team, f, back, ac, height=1300):
    x, y, tx, ty, nx, ny = side(team, f, back)
    s = 1 if team == 2 else -1
    hx, hy = -s * nx, -s * ny                       # toward the front
    ang = int(math.degrees(math.atan2(hy, hx))) % 360
    z = int(ground(x, y)) + height
    o = '{\n\t"classname" "func_aerodrome_team%d"\n\t"targetname" "%s"\n\t"name" "%s"\n\t"origin" "%d %d %d"\n\t"aircraft" "%s"\n}\n' % (team, tn, name, x, y, z, ac)
    for rank in (0, 1):
        for i in range(4):
            lat = (i - 1.5) * 80
            px, py = x - hx * 60 * rank + tx * lat, y - hy * 60 * rank + ty * lat
            o += '\n{\n\t"classname" "info_aircraft_spawn"\n\t"target" "%s"\n\t"origin" "%d %d %d"\n\t"angle" "%d"\n}\n' % (tn, px, py, z + 30 * rank, ang)
    return o


def balloon(team, f, back, obj, h=700, along=0):
    x, y = side(team, f, back, along)[:2]
    ang = 270 if MAP == 'argonne' else 180
    return '\n{\n\t"classname" "func_balloon_team%d"\n\t"origin" "%d %d %d"\n\t"angle" "%d"\n\t"height" "%d"\n\t"objective" "%s"\n}\n' % (team, x, y, int(ground(x, y)) + 1400, ang, h, obj)


def cap(name, f, obj, height=1500):
    x, y = front_at(f)[:2]
    return '\n{\n\t"classname" "func_cap"\n\t"name" "%s"\n\t"origin" "%d %d %d"\n\t"radius" "1500"\n\t"objective" "%s"\n}\n' % (name, x, y, int(ground(x, y)) + height, obj)


def objective(name, count, points=5):
    return '\n{\n\t"classname" "func_objective"\n\t"name" "%s"\n\t"points" "%d"\n\t"count" "%d"\n}\n' % (name, points, count)


def wp(tn, target, x, y, z, flags, extra=''):
    return '{\n\t"classname" "info_waypoint"\n\t"targetname" "%s"\n%s\t"origin" "%d %d %d"\n\t"spawnflags" "%d"\n%s}\n' % (tn, ('\t"target" "%s"\n' % target) if target else '', x, y, z, flags, extra)


def flight(name, aero, target, ac, count, delay, respawn):
    return '{\n\t"classname" "info_flight"\n\t"name" "%s"\n\t"aerodrome" "%s"\n\t"target" "%s"\n\t"aircraft" "%s"\n\t"count" "%d"\n\t"delay" "%d"\n\t"respawn" "%d"\n}\n' % (name, aero, target, ac, count, delay, respawn)


def raid(prefix, own, enemy, ac, count, delay, f=.5, spot=1700, bomb=1100, via=(), out=(), back=()):
    """A sortie from own field that spots over the front at f and bombs the field enemy, at heights above the ground. It flies
    to the front by way of `via`, on to the field by way of `out`, and home by way of `back`, each a list of points."""
    sx, sy = front_at(f)[:2]
    ex, ey = fields[enemy]['d']['origin'].split()[:2]
    ex, ey = float(ex), float(ey)
    ez = float(fields[enemy]['d']['origin'].split()[2])
    name = fields[own]['d']['name']
    over = lambda x, y: int(ground(x, y)) + spot
    route = [('%s_via%d' % (prefix, i), x, y, over(x, y), 0, '') for i, (x, y) in enumerate(via)]
    route.append((prefix + '_front', sx, sy, over(sx, sy), 2, '\t"wait" "60"\n\t"points" "5"\n'))
    route += [('%s_out%d' % (prefix, i), x, y, over(x, y), 0, '') for i, (x, y) in enumerate(out)]
    route.append((prefix + '_bomb', ex, ey, int(ez) + bomb, 1, '\t"radius" "300"\n'))
    route += [('%s_back%d' % (prefix, i), x, y, over(x, y), 0, '') for i, (x, y) in enumerate(back)]
    out_ = ''
    for i, (tn, x, y, z, flags, extra) in enumerate(route):
        out_ += wp(tn, route[i + 1][0] if i + 1 < len(route) else None, x, y, z, flags, extra)
    return out_ + flight('the %s sortie from %s' % (AC_TITLE.get(ac, ac), name), name, route[0][0], ac, count, delay, 300)


def airship(note, points):
    """A Zeppelin passing by, a sight and no one's task: in at the first point, and gone at the last."""
    names = ['zeppelin_%d' % i for i in range(len(points))]
    out_ = note + ('{\n\t"classname" "info_flight"\n\t"name" "a Zeppelin"\n\t"aerodrome" "Air start over the %s"\n\t"target" "%s"\n'
                   '\t"aircraft" "zeppelin-l30"\n\t"count" "1"\n\t"delay" "10"\n\t"respawn" "900"\n\t"passing" "1"\n}\n') % (AIR[1], names[0])
    for i, (x, y, z) in enumerate(points):
        out_ += wp(names[i], names[i + 1] if i + 1 < len(points) else None, x, y, z, 0)
    return out_


AC_TITLE = {'rumpler-c4': 'Rumpler C.IV', 'albatros-c3': 'Albatros C.III', 'caudron-g4': 'Caudron G.4', 'breguet-14': 'Breguet 14', 'gotha-g5': 'Gotha G.V',
            'handley-page-o400': 'Handley Page',
            'albatros-b2': 'Albatros B.II', 'caudron-g3': 'Caudron G.3', 'caproni-ca3': 'Caproni', 'rumpler-c4': 'Rumpler C.IV',
            'ansaldo-sva5': 'SVA.5'}


def build(spec):
    w = '{\n\t"classname" "worldspawn"\n'
    for k, v in spec['world']:
        w += '\t"%s" "%s"\n' % (k, v)
    w += '}\n'
    body = spec['header'] + '\n' + w
    for o in spec['objectives']:
        body += objective(*o)
    for c in spec.get('caps', []):
        body += cap(*c)
    for b in spec.get('balloons', []):
        body += balloon(*b)
    a1, a2 = spec['air']
    h = spec.get('airHeight', 1300)
    body += ('\n' + airstart('air_1', 'Air start over the %s' % AIR[0], 1, .5, 2200, a1, h) + '\n' +
             airstart('air_2', 'Air start over the %s' % AIR[1], 2, .5, 2200, a2, h) + '\n')
    body += '\n// Ground fields, from the part _aerodromes.\n\n' + '\n'.join(field(tn, spec['keep'][tn], spec.get('fieldObjective')) for tn in ('f1', 'f2', 'f3', 'f4', 'g1', 'g2', 'g3', 'g4'))
    if spec.get('flights'):
        body += '\n\n' + spec['flights']
    body += ('\n\n// Imported from the parts that the scenario editor offers: the sun, the trees and the grass. They are this scenario\'s own.\n\n' +
             strip('_world.ent') + '\n\n' + ''.join(strip(f) + '\n\n' for f in ('_landmarks.ent',) if os.path.exists(D + '/' + f)) +
             strip('_vegetation.ent') + '\n')
    if spec.get('guns'):
        body += '\n// And the guns, from the part _guns.\n\n' + strip('_guns.ent') + '\n'
    open('%s/multiplayer-%s.ent' % (D, spec['name']), 'w').write(body)


AIR = {'vosges': ('Ochsenfeld', 'Rhine plain'), 'argonne': ('Aire valley', 'Argonne forest'),
       'flanders': ('Yser', 'Passchendaele ridge'), 'st-mihiel': ('Meuse', 'Woevre'), 'grappa': ('Venetian plain', 'Feltre valley')}[MAP]


def wind(speed, angle, gust, turb):
    """The wind's keys: its angle is the yaw it blows toward, so that a west wind is 0."""
    return [('wind_speed', str(speed)), ('wind_angle', str(angle)), ('wind_gust', str(gust)), ('wind_turbulence', str(turb))]


def sky(clouds, base, top, seed, overcast=None):
    out = [('sky', 'overcast' if overcast else 'clear')] + ([('overcast', '1')] if overcast else [])
    return out + [('clouds', str(clouds)), ('cloud_base', str(base)), ('cloud_top', str(top)), ('cloud_seed', str(seed))]


NOTE = {
    'vosges': '''// The map is the Hartmannswillerkopf and the Sundgau about it, from the survey of IGN: the front runs north and south across the
// mountain, the French to its west, in the Ochsenfeld and the Doller valley, and the Germans to its east, on the plain beyond Cernay. The
// French fields are named for Thann, Masevaux, Dannemarie and Belfort, the German for Cernay, Bollwiller, Ensisheim and Colmar.
// The forward fields keep the better climbers, and the rear fields the two-seaters, which take off and climb to their work; each air
// start keeps fighters alone, already up on patrol. The sky is a first guess. The overlay's format is described in the aces game's README,
// under Scenarios.
''',
    'argonne': '''// The map is the Argonne and the Aire valley about it, from the survey of IGN: the front runs east and west, through La Harazee, Vauquois
// and Avocourt, the French to its south and the Germans to its north. The French fields are named for Les Islettes, Sainte-Menehould,
// Clermont-en-Argonne and Vadelaincourt, the German for Binarville, Grandpre, Vouziers and Buzancy. The forward fields keep the better
// climbers, and the rear fields the two-seaters, which take off and climb to their work; each air start keeps fighters alone, already up
// on patrol. The sky is a first guess. The overlay's format is described in the aces game's README, under Scenarios.
''',
    'flanders': '''// The map is the Ypres salient, from the surveys of Digitaal Vlaanderen: the front runs from the Yser canal at Boezinge round the
// salient east of Ypres and south past St Eloi, the British and the French within it, and the Germans on the low ridges about it. The
// fields behind the Entente's lines are named for Brielen, Kruisstraat, Vlamertinge and Dikkebus, and behind the German for Hollebeke,
// Pilckem, Zandvoorde and Poelcappelle. The forward fields keep the better climbers, and the rear fields the two-seaters, which take off
// and climb to their work; each air start keeps fighters alone, already up on patrol. The sky is a first guess. The overlay's format is
// described in the aces game's README, under Scenarios.
''',
    'st-mihiel': '''// The map is the salient of St-Mihiel and the Woevre about it, from the survey of IGN: the front bows round the salient, from the
// heights of the Meuse in the north, about its tip at St-Mihiel, and east past Apremont and Xivray, the French and the Americans
// outside it and the Germans within, below Montsec. The fields behind the Entente's lines are named for Saint-Agnant, Lacroix,
// Bouconville and Han-sur-Meuse, and behind the German for Richecourt, Spada, Buxieres and Nonsard. The forward fields keep the
// better climbers, and the rear fields the two-seaters, which take off and climb to their work; each air start keeps fighters alone,
// already up on patrol. The overlay's format is described in the aces game's README, under Scenarios.
''',
    'grappa': '''// The map is Monte Grappa and the Piave about it: the front runs east from the Brenta over Grappa's northern ridges and Monte Tomba
// to the Piave, and down the river, Italy and its allies to the south and Austria-Hungary and Germany to the north. The fields behind
// the Entente's lines are named for Casoni, Asolo, Cornuda and Cavaso, and behind the Central Powers' for Feltre, Quero, Segusino and
// Alano. The forward fields keep fighters, and the rear fields the bombers and two-seaters too; each air start keeps fighters alone,
// already up on patrol. The clouds lie above the summit. No pilot of Austria-Hungary is on the roster yet, so German pilots fly for
// the Central Powers. The overlay's format is described in the aces game's README, under Scenarios.
''',
}[MAP]

SPECS = []
if MAP == 'vosges':
    SPECS.append(dict(name='winter-1915', guns=False,
        header='''// Vosges, winter 1915: a scenario on vosges.
//
// The French had taken the summit of the Hartmannswillerkopf, the Old Armand, and lost it, and taken it again, through the
// winter of 1914 and 1915, and the war in the air over the Sundgau was small: the French Caudrons went out to spot and to bomb
// the railway at Mulhouse, and the Germans, who in December began to receive the Fokker Eindecker, went up to meet them.
//
// A winter morning, the air cold and still, with snow in the air and a high cloud.
//
// - The Entente: the Caudron G.3, and the Caudron G.4, the French twin-engined bomber and observer; and the Nieuport 11,
//   which stands in for the first scouts.
// - The Central Powers: the Fokker E.III, the first German fighter in numbers; the Albatros C.III, which stands in for the
//   armed two-seaters; and the Albatros B.II.
//
// Mission, Combat Patrol: two combat air patrols hang over the lines, each held for a minute by the team with more aircraft in
// it; each minute held counts toward the objective, and six complete it.
//
''' + NOTE,
        world=[('message', 'Combat Patrol: Winter 1915'), ('objective_limit', '30'),
               ('brief', 'Hold the two patrols over the lines.\nEach minute that your team holds a patrol scores 5 objective points.\nThe first team to 30 objective points wins. Kills count toward your score, not the objectives.'),
               ('season', 'winter'), ('time', '10:30'), ('snow', '0.2')] + wind(3, 0, 1, 0.7) + sky(0.5, 2200, 2800, 1915, True) + [('ai', 'Guynemer Nungesser Boelcke Wintgens')],
        objectives=[('Combat Patrol', 6)],
        caps=[('North patrol', .25, 'Combat Patrol'), ('South patrol', .75, 'Combat Patrol')],
        air=('nieuport-11 caudron-g4', 'fokker-e3'),
        keep={'f1': 'nieuport-11 caudron-g3', 'f2': 'nieuport-11', 'f3': 'caudron-g4 caudron-g3', 'f4': 'caudron-g4 nieuport-11',
              'g1': 'fokker-e3', 'g2': 'fokker-e3', 'g3': 'albatros-c3 fokker-e3', 'g4': 'albatros-b2 albatros-c3 fokker-e3'}))
    SPECS.append(dict(name='summer-1916', guns=False,
        header='''// Vosges, summer 1916: a scenario on vosges.
//
// The Hartmannswillerkopf had been fought over since the winter, and by the summer of 1916 the French and the Germans held
// their lines on it and the plain beneath, and watched each other from kite balloons, over which the artillery on the mountain
// depended. In the air the French had the Nieuport 11, and then the Nieuport 17, which took the air from the Fokker Eindecker
// that spring; the Germans, who held the mountain's far side, flew the Fokker E.III, the last of its kind, and waited for the
// Albatros fighters, which came in September.
//
// A dawn in July, the air cool and clear, the wind light from the west.
//
// - The Entente: the Nieuport 11, and the Nieuport 17; the Caudron G.4 and the Sopwith 1 1/2 Strutter; and the SPAD S.VII,
//   which reached the escadrilles that autumn.
// - The Central Powers: the Fokker E.III; the Halberstadt D.III, which stands in for the new scouts; the Albatros C.III;
//   and the Albatros B.II.
//
// Mission, Balloon Bust: the kite balloons, two to a team, are its members, each worth 5 objective points when an enemy pilot
// downs it; four complete it.
//
''' + NOTE,
        world=[('message', 'Balloon Bust: Summer 1916'), ('objective_limit', '20'),
               ('brief', 'Bring down the kite balloons, both teams\'.\nEach one an enemy pilot downs scores 5 objective points for their team.\nFour completes the objective; 20 objective points ends the match.'),
               ('season', 'summer'), ('time', '06:00')] + wind(2, 0, 1, 0.7) + sky(0.2, 2000, 2600, 1916) + [('ai', 'Guynemer Nungesser Boelcke Wintgens Immelmann')],
        objectives=[('Balloon Bust', 4)],
        balloons=[(1, .3, 1200, 'Balloon Bust'), (1, .7, 1200, 'Balloon Bust'), (2, .3, 1200, 'Balloon Bust'), (2, .7, 1200, 'Balloon Bust')],
        flights=airship('// One of the army\'s airships comes home late from a night\'s raid into France, as the day breaks: the Zeppelin L 30\n'
                        '// stands in for it.\n', [(-8600, 2400, 2600), (0, 3000, 2600), (8600, 3400, 2600)]),
        air=('nieuport-17 nieuport-11', 'fokker-e3 halberstadt-d3'),
        keep={'f1': 'nieuport-17 nieuport-11', 'f2': 'nieuport-17', 'f3': 'caudron-g4 nieuport-11 sopwith-strutter', 'f4': 'caudron-g4 spad-s7 sopwith-strutter',
              'g1': 'fokker-e3', 'g2': 'fokker-e3 halberstadt-d3', 'g3': 'albatros-c3 fokker-e3', 'g4': 'albatros-b2 albatros-c3 halberstadt-d3'}))
    fl = raid('c3', 'g3', 'f1', 'albatros-c3', 1, 150) + raid('br', 'f3', 'g1', 'breguet-14', 2, 210)
    fl += airship('// On the night of the 19th of October 1917 a gale carried the navy\'s airships, raiding England, out over France, and\n'
                  '// those that came home did so by daylight. One crosses high, making for Germany: the Zeppelin L 30 stands in for it.\n',
                  [(-8600, 1000, 2900), (0, 1800, 2900), (8600, 2400, 2900)])
    SPECS.append(dict(name='autumn-1917', guns=False,
        header='''// Vosges, autumn 1917: a scenario on vosges.
//
// The Sundgau was a quiet sector by the autumn of 1917, held by the French on one side and the Germans on the other, and the
// war in the air was fought in raids: the French day bombers went out to the Rhine plain's railways and fields, and the
// Germans sent their two-seaters to photograph the French lines, under escort. The French had the SPAD S.VII and the SPAD S.XIII, which reached the
// escadrilles that summer, and the Germans the Albatros D.V and the new Pfalz D.III.
//
// A bright autumn morning, the wind from the west, with a scattering of cloud.
//
// - The Entente: the SPAD S.VII and the SPAD S.XIII; the Nieuport 17; and the Breguet 14, the French day bomber; and the
//   Sopwith 1 1/2 Strutter.
// - The Central Powers: the Albatros D.III and D.Va; the Pfalz D.III; the Albatros C.III and the Rumpler C.IV; and the AEG
//   G.IV.
//
// Mission, Aerodrome Raid: each team sends a two-seater, which spots from the lines and then bombs the other's field: the
// Albatros C.III from Ensisheim to Thann, and the Breguet 14 from Dannemarie to Cernay. Bombing a field counts toward the
// objective; two complete it.
//
''' + NOTE,
        world=[('message', 'Aerodrome Raid: Autumn 1917'), ('objective_limit', '10'),
               ('brief', 'Bomb the enemy\'s fields, and bring down the two-seaters that fly against yours.\nEach field an enemy pilot bombs scores 5 objective points for their team.\nTwo complete the objective; 10 objective points ends the match.'),
               ('season', 'autumn'), ('time', '09:30')] + wind(4, 0, 2, 1) + sky(0.35, 1900, 2500, 1917) + [('ai', 'Fonck Madon Guynemer Richthofen Bolle')],
        objectives=[('Aerodrome Raid', 2)], fieldObjective='Aerodrome Raid', flights=fl,
        air=('spad-s7 spad-s13', 'albatros-d5 pfalz-d3'),
        keep={'f1': 'spad-s13 spad-s7', 'f2': 'spad-s13 nieuport-17', 'f3': 'breguet-14 spad-s7 sopwith-strutter', 'f4': 'breguet-14 nieuport-17 sopwith-strutter',
              'g1': 'albatros-d5 albatros-d3', 'g2': 'albatros-d5 pfalz-d3', 'g3': 'rumpler-c4 albatros-c3 pfalz-d3', 'g4': 'rumpler-c4 albatros-c3 albatros-d3 aeg-g4'}))
    fs = raid('br', 'f3', 'g1', 'breguet-14', 2, 120) + raid('go', 'g4', 'f1', 'gotha-g5', 2, 150)
    SPECS.append(dict(name='summer-1918', guns=True,
        header='''// Vosges, summer 1918: a scenario on vosges.
//
// The Sundgau was held by the French and the Germans in 1918 as it had been for years, a quiet sector of the old war, while the
// great battles were fought to the west. In the air the French flew the SPAD S.XIII from Belfort, and the Breguet 14 as the day bomber;
// the Germans had the Fokker D.VII, which reached the Jastas in the spring, and the D.VIIF, with its BMW engine, from the summer, and a
// few Fokker Dr.I in the second line; and the Gotha flew over the lines by day and by night.
//
// A summer afternoon, fair and warm, the wind from the west, with the small clouds that the heat breeds on the mountain.
//
// - The Entente: the SPAD S.XIII, and the Breguet 14; the Nieuport 28 stands in for the second line.
// - The Central Powers: the Fokker D.VII, and the D.VIIF; the Fokker Dr.I; the Siemens-Schuckert D.IV, which flew from the
//   summer; the Albatros C.III and the Rumpler C.IV; and the Gotha G.V, the Staaken R.VI and the AEG G.IV.
//
// Mission, War on the Western Front: the kite balloons, two to a team; two combat air patrols over the lines, each held for a
// minute by the team with more aircraft in it; and the aerodromes, which a team bombs, as the Breguets of the French and the Gothas
// of the Germans do, in pairs. They all count, 40 points ends the match.
//
''' + NOTE,
        world=[('message', 'War on the Western Front: Summer 1918'), ('objective_limit', '40'),
               ('brief', 'The balloons, the patrols and the airfields all count toward the match.\nBring down the kite balloons, hold the combat air patrols and bomb the enemy\'s fields.\nThe first team to 40 objective points wins. Kills count toward your score, not the objectives.'),
               ('season', 'summer'), ('time', '15:00')] + wind(4, 0, 2, 1.2) + sky(0.35, 1800, 2500, 1918) + [('ai', 'Fonck Madon Lothar Udet Loewenhardt Goering')],
        objectives=[('Balloon Bust', 4), ('Combat Patrol', 10), ('Aerodrome Raid', 2)],
        caps=[('North patrol', .25, 'Combat Patrol'), ('South patrol', .75, 'Combat Patrol')],
        balloons=[(1, .3, 1200, 'Balloon Bust'), (1, .7, 1200, 'Balloon Bust'), (2, .3, 1200, 'Balloon Bust'), (2, .7, 1200, 'Balloon Bust')],
        air=('spad-s13 nieuport-28', 'fokker-d7 fokker-d7f'), fieldObjective='Aerodrome Raid', flights=fs,
        keep={'f1': 'spad-s13 nieuport-28', 'f2': 'spad-s13', 'f3': 'breguet-14 spad-s13', 'f4': 'breguet-14 nieuport-28',
              'g1': 'fokker-d7 fokker-d8', 'g2': 'fokker-d7 fokker-d7f', 'g3': 'fokker-dr1 siemens-schuckert-d4 fokker-d8', 'g4': 'rumpler-c4 albatros-c3 gotha-g5 fokker-d7 aeg-g4 staaken-r6'}))
elif MAP == 'argonne':
    SPECS.append(dict(name='spring-1915', guns=False,
        header='''// Argonne, spring 1915: a scenario on argonne.
//
// The Argonne was fought over from the autumn of 1914: the French and the Germans dug in on the forest's ridges, and at Vauquois,
// where the mines began that winter, they fought for the hill. The armies were blind in the forest, and depended on the kite balloons
// and on the two-seaters, which went out to spot the guns; in the air over them the first scouts, the Bristol Scout of the British
// and the Fokker Eindecker that was to come, were still few.
//
// A spring morning, the air clear and cool, the wind from the west.
//
// - The Entente: the Caudron G.3; the Caudron G.4, which reached the front that November and stands in for the Voisin III,
//   the bomber of the spring; and the Bristol Scout.
// - The Central Powers: the Albatros B.II; and the Fokker E.III, which stands in for the first scouts.
//
// Mission, Balloon Bust: the kite balloons, two to a team, are its members, each worth 5 objective points when an enemy pilot
// downs it; four complete it.
//
''' + NOTE,
        world=[('message', 'Balloon Bust: Spring 1915'), ('objective_limit', '20'),
               ('brief', 'Bring down the kite balloons, both teams\'.\nEach one an enemy pilot downs scores 5 objective points for their team.\nFour completes the objective; 20 objective points ends the match.'),
               ('season', 'spring'), ('time', '09:00')] + wind(3, 0, 1, 0.8) + sky(0.25, 1800, 2400, 1915) + [('ai', 'Pegoud Garros Immelmann Boelcke')],
        objectives=[('Balloon Bust', 4)],
        balloons=[(1, .3, 1200, 'Balloon Bust'), (1, .7, 1200, 'Balloon Bust'), (2, .3, 1200, 'Balloon Bust'), (2, .7, 1200, 'Balloon Bust')],
        air=('bristol-scout caudron-g3', 'fokker-e3'),
        keep={'f1': 'bristol-scout caudron-g3', 'f2': 'bristol-scout', 'f3': 'caudron-g4 caudron-g3', 'f4': 'caudron-g4 bristol-scout',
              'g1': 'fokker-e3', 'g2': 'fokker-e3', 'g3': 'albatros-b2 fokker-e3', 'g4': 'albatros-b2'}))
    SPECS.append(dict(name='autumn-1916', guns=False,
        header='''// Argonne, autumn 1916: a scenario on argonne.
//
// The Argonne was a quiet front in 1916, while the great battle was fought at Verdun, to its east: the mines of Vauquois went on under
// the hill, and the air over the forest was flown by the escadrilles that rested there between the battles. The French had the Nieuport 17
// and the SPAD S.VII, which reached them that summer and autumn, and the Germans, who had lost the Eindecker's mastery that spring, had
// the Albatros D.I and the Halberstadt D.III, which reached the new Jagdstaffeln from September.
//
// A clear autumn morning, the wind from the west.
//
// - The Entente: the Nieuport 17 and the SPAD S.VII, of the French escadrilles; the Airco DH.2, which stands in for the
//   other scouts; the Caudron G.4; and the Sopwith 1 1/2 Strutter, which the French built in thousands.
// - The Central Powers: the Albatros D.I, and the Halberstadt D.III; and the Albatros C.III and the Albatros B.II.
//
// Mission, Combat Patrol: two combat air patrols hang over the lines, each held for a minute by the team with more aircraft
// in it. The kite balloons, two to a team, are the other mission.
//
''' + NOTE,
        world=[('message', 'Combat Patrol: Autumn 1916'), ('objective_limit', '40'),
               ('brief', 'Hold the two patrols over the lines, and bring down the kite balloons.\nEach minute that your team holds a patrol scores 5 objective points, and each balloon an enemy pilot downs scores 5.\nThe first team to 40 objective points wins. Kills count toward your score, not the objectives.'),
               ('season', 'autumn'), ('time', '10:30')] + wind(5, 0, 2, 1) + sky(0.4, 1700, 2400, 1916) + [('ai', 'Guynemer Nungesser Boelcke Wintgens')],
        objectives=[('Combat Patrol', 6), ('Balloon Bust', 4)],
        caps=[('West patrol', .3, 'Combat Patrol'), ('East patrol', .7, 'Combat Patrol')],
        balloons=[(1, .4, 1200, 'Balloon Bust'), (1, .8, 1200, 'Balloon Bust'), (2, .4, 1200, 'Balloon Bust'), (2, .8, 1200, 'Balloon Bust')],
        air=('nieuport-17 spad-s7', 'albatros-d1 halberstadt-d3'),
        keep={'f1': 'nieuport-17 airco-dh2', 'f2': 'spad-s7 nieuport-17', 'f3': 'caudron-g4 nieuport-17 sopwith-strutter', 'f4': 'caudron-g4 spad-s7 sopwith-strutter',
              'g1': 'albatros-d1', 'g2': 'albatros-d1 halberstadt-d3', 'g3': 'albatros-c3 albatros-d1', 'g4': 'albatros-b2 albatros-c3 halberstadt-d3'}))
    fl = raid('c3', 'g3', 'f1', 'albatros-c3', 1, 150) + raid('br', 'f3', 'g1', 'breguet-14', 2, 210)
    SPECS.append(dict(name='summer-1917', guns=False,
        header='''// Argonne, summer 1917: a scenario on argonne.
//
// The Argonne was held by the French and the Germans, with little to show for three years of mines and trenches, and in the summer
// of 1917 the war in the air over it was a war of reconnaissance and of raids: the French had the SPAD S.VII and the SPAD S.XIII, which
// reached the escadrilles that summer, and the Breguet 14, the day bomber that replaced the Voisin; the Germans the Albatros D.III and the D.V, the
// Pfalz D.III and the Albatros C.III, and each bombed the other's fields behind the forest.
//
// A bright summer morning, the wind from the west, with a scattering of cloud.
//
// - The Entente: the SPAD S.VII and the SPAD S.XIII; the Nieuport 17; the Breguet 14; and the Sopwith 1 1/2 Strutter, in
//   its last year with the French.
// - The Central Powers: the Albatros D.III and D.Va; the Pfalz D.III; the Albatros C.III and the Rumpler C.IV; and the AEG
//   G.IV.
//
// Mission, Aerodrome Raid: each team sends a two-seater, which spots from the lines and then bombs the other's field: the
// Albatros C.III from Vouziers to Les Islettes, and the Breguet 14 from Clermont-en-Argonne to Binarville. Bombing a field counts
// toward the objective; two complete it.
//
''' + NOTE,
        world=[('message', 'Aerodrome Raid: Summer 1917'), ('objective_limit', '10'),
               ('brief', 'Bomb the enemy\'s fields, and bring down the two-seaters that fly against yours.\nEach field an enemy pilot bombs scores 5 objective points for their team.\nTwo complete the objective; 10 objective points ends the match.'),
               ('season', 'summer'), ('time', '09:30')] + wind(4, 0, 2, 1) + sky(0.35, 1900, 2500, 1917) + [('ai', 'Fonck Madon Guynemer Richthofen Bolle')],
        objectives=[('Aerodrome Raid', 2)], fieldObjective='Aerodrome Raid', flights=fl,
        air=('spad-s7 spad-s13', 'albatros-d5 pfalz-d3'),
        keep={'f1': 'spad-s13 spad-s7', 'f2': 'spad-s13 nieuport-17', 'f3': 'breguet-14 spad-s7 sopwith-strutter', 'f4': 'breguet-14 nieuport-17 sopwith-strutter',
              'g1': 'albatros-d5 albatros-d3', 'g2': 'albatros-d5 pfalz-d3', 'g3': 'rumpler-c4 albatros-c3 pfalz-d3', 'g4': 'rumpler-c4 albatros-c3 albatros-d3 aeg-g4'}))
    fs = raid('br', 'f3', 'g1', 'breguet-14', 2, 120) + raid('go', 'g4', 'f1', 'gotha-g5', 2, 150)
    SPECS.append(dict(name='autumn-1918', guns=True,
        header='''// Argonne, autumn 1918: a scenario on argonne.
//
// On the 26th of September 1918 the French and the Americans attacked between the Meuse and the Argonne, and the Germans, who had held
// the forest since 1914, fought for it through the autumn. The air over it was the war's last great air battle: the French and the
// American pursuit groups flew the SPAD S.XIII and the Nieuport 28, and the Breguet 14 bombed behind the lines; the Germans, who
// flew the Fokker D.VII and D.VIIF, and the few Fokker Dr.I and Siemens-Schuckert D.IV that had reached them, brought the Gotha by day.
//
// A cold autumn afternoon, fair, the wind from the northwest.
//
// - The Entente: the SPAD S.XIII, the Nieuport 28, of the American pursuit squadrons, and the Breguet 14.
// - The Central Powers: the Fokker D.VII, and the D.VIIF; the Fokker Dr.I; the Siemens-Schuckert D.IV; the Albatros C.III;
//   and the Gotha G.V, the Staaken R.VI and the AEG G.IV; and the Rumpler C.IV.
//
// Mission, War on the Western Front: the kite balloons, two to a team; two combat air patrols over the lines, each held for a
// minute by the team with more aircraft in it; and the aerodromes, which a team bombs, as the Breguets and the Gothas do, in pairs.
// They all count, 40 points ends the match.
//
''' + NOTE,
        world=[('message', 'War on the Western Front: Autumn 1918'), ('objective_limit', '40'),
               ('brief', 'The balloons, the patrols and the airfields all count toward the match.\nBring down the kite balloons, hold the combat air patrols and bomb the enemy\'s fields.\nThe first team to 40 objective points wins. Kills count toward your score, not the objectives.'),
               ('season', 'autumn'), ('time', '14:30')] + wind(5, 315, 2, 1.2) + sky(0.4, 1700, 2400, 1918) + [('ai', 'Rickenbacker Fonck Luke Campbell Lothar Udet Loewenhardt')],
        objectives=[('Balloon Bust', 4), ('Combat Patrol', 10), ('Aerodrome Raid', 2)],
        caps=[('West patrol', .3, 'Combat Patrol'), ('East patrol', .7, 'Combat Patrol')],
        balloons=[(1, .4, 1200, 'Balloon Bust'), (1, .8, 1200, 'Balloon Bust'), (2, .4, 1200, 'Balloon Bust'), (2, .8, 1200, 'Balloon Bust')],
        air=('spad-s13 nieuport-28', 'fokker-d7 fokker-d7f'), fieldObjective='Aerodrome Raid', flights=fs,
        keep={'f1': 'spad-s13 nieuport-28', 'f2': 'spad-s13', 'f3': 'breguet-14 nieuport-28', 'f4': 'breguet-14 spad-s13',
              'g1': 'fokker-d7 fokker-d8', 'g2': 'fokker-d7 fokker-d7f', 'g3': 'fokker-dr1 siemens-schuckert-d4 fokker-d8', 'g4': 'rumpler-c4 albatros-c3 gotha-g5 fokker-d7 aeg-g4 staaken-r6'}))

elif MAP == 'flanders':
    SPECS.append(dict(name='spring-1915', guns=False,
        header='''// Flanders, spring 1915: a scenario on flanders.
//
// On the 22nd of April 1915 the Germans let chlorine go on the wind from their trenches north of Ypres, and the French line by
// Langemarck broke; the Second Battle of Ypres went on for a month, while the British and the Canadians held the salient. The air
// over it was flown for the guns: the two-seaters spotted for the artillery, and the kite balloons hung behind the lines, while
// the first scouts, few and poorly armed, went up to meet them.
//
// A spring evening, the sun low over the Yser, and a light wind from the northeast, as the gas had it.
//
// - The Entente: the Caudron G.3; the Caudron G.4, which reached the front that November and stands in for the bombers of
//   the spring; and the Bristol Scout.
// - The Central Powers: the Albatros B.II; and the Fokker E.III, which stands in for the first scouts.
//
// Mission, Balloon Bust: the kite balloons, two to a team, are its members, each worth 5 objective points when an enemy pilot
// downs it; four complete it.
//
''' + NOTE,
        world=[('message', 'Balloon Bust: Spring 1915'), ('objective_limit', '20'),
               ('brief', 'Bring down the kite balloons, both teams\'.\nEach one an enemy pilot downs scores 5 objective points for their team.\nFour completes the objective; 20 objective points ends the match.'),
               ('season', 'spring'), ('time', '19:15')] + wind(2, 225, 1, 0.6) + sky(0.2, 1800, 2400, 22) + [('ai', 'Hawker Nungesser Boelcke Immelmann')],
        objectives=[('Balloon Bust', 4)],
        balloons=[(1, .35, 1200, 'Balloon Bust'), (1, .65, 1200, 'Balloon Bust'), (2, .35, 1200, 'Balloon Bust'), (2, .65, 1200, 'Balloon Bust')],
        flights=airship('// The army\'s airships lay in Belgian sheds that spring, and raided the railway towns behind Ypres by night: on the\n'
                        '// 13th of April LZ 35 crossed the lines at 2,200 m and was brought down on its way home. One sets out this evening,\n'
                        '// under the cloud: the Zeppelin L 30, of 1916, stands in for it.\n', [(7600, 2800, 1750), (0, 2200, 1750), (-7600, 600, 1750)]),
        air=('bristol-scout caudron-g3', 'fokker-e3'),
        keep={'f1': 'bristol-scout caudron-g3', 'f2': 'bristol-scout', 'f3': 'caudron-g4 caudron-g3', 'f4': 'caudron-g4 bristol-scout',
              'g1': 'fokker-e3', 'g2': 'fokker-e3', 'g3': 'albatros-b2 fokker-e3', 'g4': 'albatros-b2'}))
    SPECS.append(dict(name='summer-1917', guns=False,
        header='''// Flanders, summer 1917: a scenario on flanders.
//
// In the summer of 1917 the British gathered at Ypres for the Third Battle, which opened on the 31st of July, and the air over the
// salient had to be theirs before the guns could be spotted. The Royal Flying Corps and the French met Richthofen's new fighter
// wing, the first of its kind, which had come up to fields by Courtrai in June.
//
// A bright summer morning, the wind from the west, with a scattering of cloud.
//
// - The Entente: the RAF S.E.5a, the Sopwith Camel, which reached the front that summer, the Sopwith Triplane, the Sopwith
//   Pup, the SPAD S.VII, the Nieuport 17 and the Sopwith 1 1/2 Strutter.
// - The Central Powers: the Albatros D.III and D.Va; the Pfalz D.III, which reached the front that August; the Albatros
//   C.III and the Rumpler C.IV; and the AEG G.IV.
//
// Mission, Combat Patrol: two combat air patrols hang over the lines, each held for a minute by the team with more aircraft in
// it; each minute held counts toward the objective, and six complete it.
//
''' + NOTE,
        world=[('message', 'Combat Patrol: Summer 1917'), ('objective_limit', '30'),
               ('brief', 'Hold the two patrols over the lines.\nEach minute that your team holds a patrol scores 5 objective points.\nThe first team to 30 objective points wins. Kills count toward your score, not the objectives.'),
               ('season', 'summer'), ('time', '07:00')] + wind(3, 0, 1, 0.8) + sky(0.3, 1900, 2500, 31) + [('ai', 'Guynemer McCudden Collishaw Voss Richthofen Wolff')],
        objectives=[('Combat Patrol', 6)],
        caps=[('North patrol', .35, 'Combat Patrol'), ('South patrol', .65, 'Combat Patrol')],
        air=('raf-se5a sopwith-camel sopwith-pup', 'albatros-d5 pfalz-d3'),
        keep={'f1': 'sopwith-camel raf-se5a sopwith-pup', 'f2': 'raf-se5a sopwith-triplane sopwith-pup', 'f3': 'spad-s7 sopwith-triplane sopwith-strutter', 'f4': 'spad-s7 nieuport-17',
              'g1': 'albatros-d5 albatros-d3', 'g2': 'albatros-d5 pfalz-d3', 'g3': 'albatros-d3 rumpler-c4 albatros-c3', 'g4': 'rumpler-c4 albatros-c3 pfalz-d3 aeg-g4'}))
    fn = raid('hp', 'f3', 'g1', 'handley-page-o400', 2, 120) + raid('go', 'g4', 'f1', 'gotha-g5', 2, 150)
    SPECS.append(dict(name='autumn-1917', guns=False,
        header='''// Flanders, autumn 1917: a scenario on flanders.
//
// By October the Third Battle had foundered in the mud below Passchendaele, and both teams bombed by night: the Germans' Gothas,
// which flew to England from the fields about Ghent, and the Handley Pages of the Royal Naval Air Service, which flew from
// Dunkirk against the German aerodromes and docks. Night fighting was new, and the searchlight and the moon were all that a
// fighter had to find a bomber by.
//
// A clear autumn night, under a full moon.
//
// - The Entente: the Handley Page O/400, which stands in for the O/100 of the naval squadrons; the Sopwith Camel, the
//   S.E.5a and the SPAD S.VII; and the Sopwith 1 1/2 Strutter, which the naval squadrons flew.
// - The Central Powers: the Gotha G.V, the Staaken R.VI and the AEG G.IV; the Albatros D.Va and C.III, the Rumpler
//   C.IV, the Pfalz D.III and the Fokker Dr.I.
//
// Mission, Aerodrome Raid by night: each team sends two bombers, which spot from the lines and then bomb the other's field: the
// Gothas from Poelcappelle to Brielen, and the Handley Pages from Vlamertinge to Hollebeke. Closing a field counts toward the
// objective; two complete it.
//
''' + NOTE,
        world=[('message', 'Aerodrome Raid by Night: Autumn 1917'), ('objective_limit', '10'),
               ('brief', 'Bomb the enemy\'s fields until they close, and bring down the bombers that fly against yours.\nEach field closed scores 5 objective points for your team.\nTwo complete the objective; 10 objective points ends the match.'),
               ('season', 'autumn'), ('time', '21:30'), ('moon', 'full')] + wind(3, 20, 1, 0.5) + sky(0.2, 1600, 2200, 32) + [('ai', 'Barker Mannock Jacobs Loerzer')],
        objectives=[('Aerodrome Raid', 2)], fieldObjective='Aerodrome Raid', flights=fn,
        air=('sopwith-camel', 'albatros-d5'),
        keep={'f1': 'sopwith-camel raf-se5a', 'f2': 'raf-se5a', 'f3': 'handley-page-o400 spad-s7 sopwith-strutter', 'f4': 'handley-page-o400 sopwith-camel',
              'g1': 'albatros-d5', 'g2': 'fokker-dr1 albatros-d5', 'g3': 'pfalz-d3 rumpler-c4 albatros-c3', 'g4': 'gotha-g5 albatros-d5 aeg-g4 staaken-r6'}))
    fs = raid('br', 'f3', 'g1', 'breguet-14', 2, 120) + raid('go', 'g4', 'f1', 'gotha-g5', 2, 150)
    SPECS.append(dict(name='spring-1918', guns=True,
        header='''// Flanders, spring 1918: a scenario on flanders.
//
// In April 1918 the Germans struck south of Ypres, on the Lys, and took Messines and Kemmel; the British gave up the ridge at
// Passchendaele, won at such cost, and held Ypres. Every aircraft that could fly was thrown at the advance, low over the roads by
// day, and the great fighter wings met over the salient.
//
// A spring afternoon, fair and blustery, with showers about.
//
// - The Entente: the Sopwith Camel, the S.E.5a, the SPAD S.XIII and the Sopwith Dolphin, which reached the front
//   that February; and the Breguet 14.
// - The Central Powers: the Fokker Dr.I; the Albatros D.Va and C.III; the Pfalz D.III; the Fokker D.VII, which reached the
//   front that April; the Gotha G.V, the Staaken R.VI and the AEG G.IV; and the Rumpler C.IV.
//
// Mission, War on the Western Front: the kite balloons, two to a team; two combat air patrols over the lines, each held for a
// minute by the team with more aircraft in it; and the aerodromes, which a team bombs, as the Breguets and the Gothas do, in pairs.
// They all count, 40 points ends the match.
//
''' + NOTE,
        world=[('message', 'War on the Western Front: Spring 1918'), ('objective_limit', '40'),
               ('brief', 'The balloons, the patrols and the airfields all count toward the match.\nBring down the kite balloons, hold the combat air patrols and bomb the enemy\'s fields.\nThe first team to 40 objective points wins. Kills count toward your score, not the objectives.'),
               ('season', 'spring'), ('time', '14:30')] + wind(6, 10, 2, 1.3) + sky(0.5, 1700, 2400, 18) + [('ai', 'Mannock Kindley Bishop Udet Lothar Jacobs')],
        objectives=[('Balloon Bust', 4), ('Combat Patrol', 10), ('Aerodrome Raid', 2)],
        caps=[('North patrol', .35, 'Combat Patrol'), ('South patrol', .65, 'Combat Patrol')],
        balloons=[(1, .35, 1200, 'Balloon Bust'), (1, .65, 1200, 'Balloon Bust'), (2, .35, 1200, 'Balloon Bust'), (2, .65, 1200, 'Balloon Bust')],
        air=('spad-s13 raf-se5a sopwith-dolphin', 'fokker-dr1 fokker-d7'), fieldObjective='Aerodrome Raid', flights=fs,
        keep={'f1': 'sopwith-camel raf-se5a sopwith-dolphin', 'f2': 'raf-se5a spad-s13 sopwith-dolphin', 'f3': 'breguet-14 sopwith-camel', 'f4': 'breguet-14 spad-s13',
              'g1': 'fokker-dr1 albatros-d5', 'g2': 'fokker-d7 albatros-d5', 'g3': 'fokker-dr1 pfalz-d3', 'g4': 'gotha-g5 rumpler-c4 albatros-c3 fokker-d7 aeg-g4 staaken-r6'}))

elif MAP == 'st-mihiel':
    balloons = [(1, .22, 1200, 'Balloon Bust'), (1, .66, 1200, 'Balloon Bust', 700, 500),
                (2, .22, 1100, 'Balloon Bust'), (2, .74, 1200, 'Balloon Bust')]
    SPECS.append(dict(name='summer-1917', guns=False,
        header='''// St-Mihiel, summer 1917: a scenario on st-mihiel.
//
// The salient had been quiet since the spring of 1915, when the French gave up trying to cut it off, and by the summer of 1917
// it was a place where tired divisions were sent to rest. In the air there was little to do but watch: each army hung its kite
// balloons over the Woevre and the Meuse, the Germans watched the plain from Montsec, and the scouts of both went after the
// balloons, which was as dangerous as anything they did, with the guns about each.
//
// A summer evening, the sun low over the heights of the Meuse, and a light wind from the west.
//
// - The Entente: the Nieuport 17, the SPAD S.VII and the SPAD S.XIII, which reached the escadrilles that summer; and the
//   Caudron G.4 and the Sopwith 1 1/2 Strutter.
// - The Central Powers: the Albatros D.III and D.Va; the Pfalz D.III, which reached the front that August; the Halberstadt
//   D.III, which stayed longest on the quiet sectors; the Albatros C.III and the Rumpler C.IV; and the AEG G.IV.
//
// Mission, Balloon Bust: the kite balloons, two to a team, are its members, each worth 5 objective points when an enemy pilot
// downs it; four complete it.
//
''' + NOTE,
        world=[('message', 'Balloon Bust: Summer 1917'), ('objective_limit', '20'),
               ('brief', 'Bring down the kite balloons, both teams\'.\nEach one an enemy pilot downs scores 5 objective points for their team.\nFour completes the objective; 20 objective points ends the match.'),
               ('season', 'summer'), ('time', '19:45')] + wind(2, 0, 1, 0.6) + sky(0.25, 2000, 2600, 717) + [('ai', 'Guynemer Fonck Nungesser Gontermann Udet')],
        objectives=[('Balloon Bust', 4)],
        balloons=balloons,
        air=('nieuport-17 spad-s7', 'albatros-d5 pfalz-d3'),
        keep={'f1': 'nieuport-17 spad-s7', 'f2': 'nieuport-17', 'f3': 'spad-s7 spad-s13', 'f4': 'caudron-g4 nieuport-17 sopwith-strutter',
              'g1': 'albatros-d5 albatros-d3', 'g2': 'albatros-d3 pfalz-d3', 'g3': 'albatros-c3 rumpler-c4 albatros-d5',
              'g4': 'albatros-c3 rumpler-c4 halberstadt-d3 aeg-g4'}))
    fn = (raid('hp', 'f4', 'g3', 'handley-page-o400', 2, 120, .5) + raid('ca', 'f3', 'g1', 'caproni-ca3', 1, 180, .85) +
          raid('go', 'g4', 'f1', 'gotha-g5', 2, 150, .65))
    SPECS.append(dict(name='winter-1918', guns=False,
        header='''// St-Mihiel, winter 1918: a scenario on st-mihiel.
//
// The British brought their night bombers to Ochey, south of the salient, in the autumn of 1917, to bomb the works and the
// railways of the Saar and the Rhine, and they flew through the winter of 1918, past the Germans' searchlights and night
// fighters; the French and the Italians bombed by night with them, and the Germans' Gothas came the other way, over Nancy and the
// fields behind the French line.
//
// A winter night under a full moon, snow on the Woevre.
//
// - The Entente: the Handley Page O/400, which stands in for the O/100 of the 41st Wing; the Caproni Ca.3; the Sopwith
//   Camel, the SPAD S.VII and S.XIII, and the Nieuport 17.
// - The Central Powers: the Gotha G.V, the Staaken R.VI and the AEG G.IV; the Albatros D.Va and C.III, the Rumpler
//   C.IV, the Pfalz D.III and the Fokker Dr.I.
//
// Mission, Aerodrome Raid by night: each team sends its bombers, which spot from the lines and then bomb the other's fields: the
// Handley Pages from Han-sur-Meuse to Buxieres, the Caproni from Bouconville to Richecourt, and the Gothas from Nonsard to
// Saint-Agnant. Closing a field counts toward the objective; two complete it.
//
''' + NOTE,
        world=[('message', 'Aerodrome Raid by Night: Winter 1918'), ('objective_limit', '10'),
               ('brief', 'Bomb the enemy\'s fields until they close, and bring down the bombers that fly against yours.\nEach field closed scores 5 objective points for your team.\nTwo complete the objective; 10 objective points ends the match.'),
               ('season', 'winter'), ('time', '22:00'), ('moon', 'full'), ('snow', '0.1')] + wind(3, 0, 1, 0.5) + sky(0.3, 1700, 2300, 118) + [('ai', 'Barker Nungesser Fonck Jacobs Loerzer Udet')],
        objectives=[('Aerodrome Raid', 2)], fieldObjective='Aerodrome Raid', flights=fn,
        air=('sopwith-camel spad-s7', 'albatros-d5 pfalz-d3'),
        keep={'f1': 'sopwith-camel spad-s7', 'f2': 'spad-s7 nieuport-17', 'f3': 'caproni-ca3 spad-s13', 'f4': 'handley-page-o400 sopwith-camel',
              'g1': 'albatros-d5 pfalz-d3', 'g2': 'fokker-dr1 albatros-d5', 'g3': 'albatros-c3 rumpler-c4 pfalz-d3', 'g4': 'gotha-g5 albatros-d5 aeg-g4 staaken-r6'}))
    SPECS.append(dict(name='spring-1918', guns=False,
        header='''// St-Mihiel, spring 1918: a scenario on st-mihiel.
//
// In April 1918 the Americans' first pursuit squadron, the 94th, went up from the fields by Toul, south of the salient, in
// Nieuport 28s, and on the 14th two of its pilots, Campbell and Winslow, brought down two German scouts over their own field.
// The sector was quiet, and was given to the new American divisions to learn the line in, while the great battles were fought to
// the north; the Germans opposite were as often new to their work.
//
// A spring afternoon, fair and fresh, the wind from the west.
//
// - The Entente: the Nieuport 28; the SPAD S.VII and S.XIII; and the Breguet 14.
// - The Central Powers: the Albatros D.Va and C.III; the Pfalz D.III; the Fokker Dr.I; the Rumpler C.IV; and the AEG G.IV.
//
// Mission, Combat Patrol: two combat air patrols hang over the lines, one over the Meuse at the salient's tip and one below
// Montsec, each held for a minute by the team with more aircraft in it; each minute held counts toward the objective, and six
// complete it.
//
''' + NOTE,
        world=[('message', 'Combat Patrol: Spring 1918'), ('objective_limit', '30'),
               ('brief', 'Hold the two patrols over the lines.\nEach minute that your team holds a patrol scores 5 objective points.\nThe first team to 30 objective points wins. Kills count toward your score, not the objectives.'),
               ('season', 'spring'), ('time', '16:00')] + wind(4, 0, 1.5, 0.9) + sky(0.35, 1700, 2400, 418) + [('ai', 'Campbell Winslow Rickenbacker Lufbery Buchner Boenigk')],
        objectives=[('Combat Patrol', 6)],
        caps=[('Meuse patrol', .25, 'Combat Patrol'), ('Montsec patrol', .87, 'Combat Patrol')],
        air=('nieuport-28', 'albatros-d5 pfalz-d3'),
        keep={'f1': 'nieuport-28', 'f2': 'nieuport-28 spad-s7', 'f3': 'spad-s13 nieuport-28', 'f4': 'breguet-14 spad-s7',
              'g1': 'pfalz-d3 albatros-d5', 'g2': 'albatros-d5 fokker-dr1', 'g3': 'albatros-c3 rumpler-c4 pfalz-d3 aeg-g4',
              'g4': 'fokker-dr1 albatros-d5'}))
    # the clouds lie low, their bases at 1,200 m, some 900 m above the Woevre: the patrols, the balloons and the raids keep beneath them
    fs = (raid('br', 'f3', 'g1', 'breguet-14', 4, 90, .8, 750, 700) + raid('go', 'g4', 'f1', 'gotha-g5', 2, 150, .65, 750, 700) +
          raid('ru', 'g2', 'f2', 'rumpler-c4', 2, 210, .2, 750, 700))
    SPECS.append(dict(name='autumn-1918', guns=True, airHeight=750,
        header='''// St-Mihiel, autumn 1918: a scenario on st-mihiel.
//
// On the 12th of September 1918 the American First Army, with the French beside it, struck at the salient from both its sides at
// once, in rain, under low cloud and in a hard wind, and in two days had cut it off. Mitchell had gathered nearly 1,500
// aircraft for it, the most of any battle of the war, American, French, British and Italian; they flew low under the cloud, over
// the roads that the Germans were leaving by. Against them came the Fokker D.VIIs of the Jagdgeschwader II, outnumbered, and
// shot down many. Here Frank Luke began to burn balloons.
//
// A September morning, overcast, with rain, the cloud low and the wind strong from the southwest.
//
// - The Entente: the SPAD S.XIII and the Nieuport 28, and the Breguet 14 of the American day bombers.
// - The Central Powers: the Fokker D.VII and D.VIIF; the Siemens-Schuckert D.IV, which the Jagdgeschwader II flew; the
//   Albatros C.III and the Rumpler C.IV; and the Gotha G.V, the Staaken R.VI and the AEG G.IV.
//
// Mission, War on the Western Front: the kite balloons, two to a team; two combat air patrols over the lines, each held for a
// minute by the team with more aircraft in it; and the aerodromes, which a team bombs, as the flight of Breguets from
// Bouconville, the Gothas from Nonsard and the two-seaters from Spada do. They all count, 40 points ends the match.
//
''' + NOTE,
        world=[('message', 'War on the Western Front: Autumn 1918'), ('objective_limit', '40'),
               ('brief', 'The balloons, the patrols and the airfields all count toward the match.\nBring down the kite balloons, hold the combat air patrols and bomb the enemy\'s fields.\nThe first team to 40 objective points wins. Kills count toward your score, not the objectives.'),
               ('season', 'autumn'), ('time', '08:00'), ('rain', '0.25')] + wind(6, 45, 2.5, 1.3) + sky(0.6, 1200, 1900, 912, True) + [('ai', 'Rickenbacker Luke Hartney Boenigk Buchner Veltjens')],
        objectives=[('Balloon Bust', 4), ('Combat Patrol', 10), ('Aerodrome Raid', 2)],
        caps=[('Meuse patrol', .25, 'Combat Patrol', 700), ('Montsec patrol', .87, 'Combat Patrol', 700)],
        balloons=balloons,
        air=('spad-s13 nieuport-28', 'fokker-d7 fokker-d7f'), fieldObjective='Aerodrome Raid', flights=fs,
        keep={'f1': 'spad-s13', 'f2': 'spad-s13 nieuport-28', 'f3': 'breguet-14 spad-s13', 'f4': 'breguet-14 nieuport-28',
              'g1': 'fokker-d7 fokker-d7f', 'g2': 'albatros-c3 rumpler-c4 fokker-d7', 'g3': 'fokker-d7f siemens-schuckert-d4',
              'g4': 'gotha-g5 fokker-d7 aeg-g4 staaken-r6'}))

if MAP == 'grappa':
    balloons = [(1, .2, 1100, 'Balloon Bust', 700, -600), (1, .7, 1300, 'Balloon Bust'),
                (2, .2, 700, 'Balloon Bust'), (2, .72, 1500, 'Balloon Bust', 700, -300)]
    SPECS.append(dict(name='winter-1917', guns=False,
        header='''// Grappa, winter 1917: a scenario on grappa.
//
// After the rout at Caporetto that autumn, the Italian army turned and held on Monte Grappa and along the Piave. The Austrians
// and the Germans with them attacked the mountain from the 13th to the 26th of November and again from the 11th to the 21st of
// December, and were held. Britain sent squadrons of Sopwith Camels and R.E.8s to Italy, and on the 26th of December the
// Central Powers' aircraft came over to bomb the British on their field at Istrana. Each army's kite balloons watched the
// front from behind the ridges.
//
// A winter afternoon, clear and cold, the sun low over the snow of the mountain, the wind from the north.
//
// - The Entente: the Nieuport 17, the SPAD S.VII and the Sopwith Camel; and the Sopwith 1 1/2 Strutter, which stands in for
//   the R.E.8.
// - The Central Powers: the Albatros D.III, which Austria-Hungary built too, and the D.Va; the Pfalz D.III; the Albatros
//   C.III and the Rumpler C.IV.
//
// Mission, Balloon Bust: the kite balloons, two to a team, are its members, each worth 5 objective points when an enemy pilot
// downs it; four complete it.
//
''' + NOTE,
        world=[('message', 'Balloon Bust: Winter 1917'), ('objective_limit', '20'),
               ('brief', 'Bring down the kite balloons, both teams\'.\nEach one an enemy pilot downs scores 5 objective points for their team.\nFour completes the objective; 20 objective points ends the match.'),
               ('season', 'winter'), ('time', '15:30')] + wind(3, 270, 1, 0.6) + sky(0.2, 2300, 2900, 1217) + [('ai', 'Baracca Barker Brumowski Arigi')],
        objectives=[('Balloon Bust', 4)],
        balloons=balloons,
        air=('sopwith-camel nieuport-17', 'albatros-d3 albatros-d5'),
        keep={'f1': 'spad-s7 nieuport-17', 'f2': 'nieuport-17 spad-s7', 'f3': 'sopwith-camel sopwith-strutter', 'f4': 'nieuport-17 spad-s7',
              'g1': 'albatros-d3 albatros-d5', 'g2': 'albatros-c3 rumpler-c4 albatros-d3', 'g3': 'albatros-d3 pfalz-d3',
              'g4': 'albatros-d3'}))
    SPECS.append(dict(name='spring-1918', guns=False,
        header='''// Grappa, spring 1918: a scenario on grappa.
//
// Through the winter and the spring of 1918 the front on Grappa held still while both armies got ready, Austria-Hungary for one
// more great offensive, in June, and Italy to meet it. In the air each watched the other's side of the mountain and kept the
// other's aircraft from watching its own.
//
// A spring morning, fair and fresh, the wind from the north.
//
// - The Entente: the SPAD S.VII and S.XIII, the Nieuport 17, the Sopwith Camel, and the Ansaldo SVA.5, which Italy sent out
//   that spring.
// - The Central Powers: the Albatros D.III and D.Va and the Pfalz D.III; the Albatros C.III and the Rumpler C.IV.
//
// Mission, Combat Patrol: two combat air patrols hang over the lines, one over Grappa and one over the Piave, each held for a
// minute by the team with more aircraft in it; each minute held counts toward the objective, and six complete it.
//
''' + NOTE,
        world=[('message', 'Combat Patrol: Spring 1918'), ('objective_limit', '30'),
               ('brief', 'Hold the two patrols over the lines.\nEach minute that your team holds a patrol scores 5 objective points.\nThe first team to 30 objective points wins. Kills count toward your score, not the objectives.'),
               ('season', 'spring'), ('time', '08:30')] + wind(3, 270, 1.5, 0.9) + sky(0.3, 2400, 3100, 418) + [('ai', 'Baracca Scaroni Brumowski Linke-Crawford')],
        objectives=[('Combat Patrol', 6)],
        caps=[('Grappa patrol', .25, 'Combat Patrol', 800), ('Piave patrol', .8, 'Combat Patrol', 1500)],
        air=('spad-s13 nieuport-17', 'albatros-d5 albatros-d3'),
        keep={'f1': 'spad-s7 spad-s13', 'f2': 'ansaldo-sva5 nieuport-17', 'f3': 'sopwith-camel', 'f4': 'nieuport-17 spad-s7',
              'g1': 'albatros-d5 albatros-d3', 'g2': 'albatros-c3 rumpler-c4', 'g3': 'albatros-d5 pfalz-d3', 'g4': 'albatros-d3'}))
    # the raids keep to the valley of the Piave: the mountains on either side of it rise faster than a bomber climbs, and Feltre,
    # ringed by them, launches none
    low, gorge = (5900, -2000), (5700, 2800)
    fn = (raid('ca', 'f2', 'g2', 'caproni-ca3', 1, 150, .8, 1100, 1500, via=[low], out=[gorge], back=[gorge, low]) +
          raid('sv', 'f3', 'g3', 'ansaldo-sva5', 2, 90, .8, 1100, 1500, via=[low], back=[low]) +
          raid('go', 'g3', 'f4', 'gotha-g5', 2, 150, .8, 1100, 1500, back=[low]))
    SPECS.append(dict(name='summer-1918', guns=False,
        header='''// Grappa, summer 1918: a scenario on grappa.
//
// On the 15th of June 1918 Austria-Hungary attacked on Grappa, on the Montello and across the Piave, its last offensive, and
// by the 23rd it had failed. Italy's Caproni bombers and fighters and the British flew against it.
//
// A summer night under a bright moon, the wind down off the mountains.
//
// - The Entente: the Caproni Ca.3; the Ansaldo SVA.5; the SPAD S.VII and S.XIII, the Sopwith Camel and the Nieuport 17.
// - The Central Powers: the Gotha G.V, which stands in for Austria-Hungary's bombers; the Albatros D.III and D.Va and the
//   Pfalz D.III; the Albatros C.III and the Rumpler C.IV.
//
// Mission, Aerodrome Raid by night: each team sends its bombers, which spot from the lines and then bomb the other's fields: the
// Caproni from Asolo to Quero, the SVAs from Cornuda to Segusino, and the Gothas from Segusino to Cavaso, all by way of the
// valley of the Piave. Closing a field counts toward the objective; two complete it.
//
''' + NOTE,
        world=[('message', 'Aerodrome Raid by Night: Summer 1918'), ('objective_limit', '10'),
               ('brief', 'Bomb the enemy\'s fields until they close, and bring down the bombers that fly against yours.\nEach field closed scores 5 objective points for your team.\nTwo complete the objective; 10 objective points ends the match.'),
               ('season', 'summer'), ('time', '22:30'), ('moon', 'full')] + wind(3, 270, 1, 0.5) + sky(0.2, 2500, 3200, 618) + [('ai', 'Scaroni Piccio Barker Brumowski Linke-Crawford')],
        objectives=[('Aerodrome Raid', 2)], fieldObjective='Aerodrome Raid', flights=fn,
        air=('sopwith-camel spad-s7', 'albatros-d5 pfalz-d3'),
        keep={'f1': 'spad-s7 spad-s13', 'f2': 'caproni-ca3 sopwith-camel', 'f3': 'ansaldo-sva5 spad-s13', 'f4': 'sopwith-camel nieuport-17',
              'g1': 'albatros-d5 albatros-d3', 'g2': 'rumpler-c4 albatros-c3', 'g3': 'gotha-g5 albatros-d5',
              'g4': 'albatros-d3 pfalz-d3'}))
    low, gorge = (5900, -2000), (5700, 2800)
    fs = (raid('ca', 'f2', 'g2', 'caproni-ca3', 1, 150, .8, 1100, 1500, via=[low], out=[gorge], back=[gorge, low]) +
          raid('sv', 'f3', 'g3', 'ansaldo-sva5', 2, 90, .8, 1100, 1500, via=[low], back=[low]) +
          raid('go', 'g3', 'f4', 'gotha-g5', 2, 150, .8, 1100, 1500, back=[low]) +
          raid('al', 'g2', 'f1', 'albatros-c3', 2, 210, .8, 1100, 1500, via=[gorge], out=[low], back=[low, gorge]))
    SPECS.append(dict(name='autumn-1918', guns=True,
        header='''// Grappa, autumn 1918: a scenario on grappa.
//
// On the 24th of October 1918, a year to the day after Caporetto, Italy's last offensive opened with an attack on Monte Grappa,
// to draw the Austrian reserves to the mountain before it crossed the Piave. By the 30th it was in Vittorio Veneto, and on the
// 4th of November the fighting stopped.
//
// An autumn afternoon under broken cloud, with a gusty wind from the north.
//
// - The Entente: the SPAD S.XIII, the Sopwith Camel and the Nieuport 17; the Ansaldo SVA.5 and the Caproni Ca.3.
// - The Central Powers: the Albatros D.III and D.Va and the Pfalz D.III; the Albatros C.III; and the Gotha G.V, which stands
//   in for Austria-Hungary's bombers.
//
// Mission, War on the Italian Front: the kite balloons, two to a team; two combat air patrols over the lines, each held for a
// minute by the team with more aircraft in it; and the aerodromes, which a team bombs, as the flight of Capronis from Asolo,
// the SVAs from Cornuda, the Gothas from Segusino and the two-seaters from Quero do. They all count, 40 points ends the match.
//
''' + NOTE,
        world=[('message', 'War on the Italian Front: Autumn 1918'), ('objective_limit', '40'),
               ('brief', 'The balloons, the patrols and the airfields all count toward the match.\nBring down the kite balloons, hold the combat air patrols and bomb the enemy\'s fields.\nThe first team to 40 objective points wins. Kills count toward your score, not the objectives.'),
               ('season', 'autumn'), ('time', '14:00')] + wind(4, 270, 2, 1.1) + sky(0.45, 2300, 3000, 1024) + [('ai', 'Piccio Locatelli Palli Brumowski Arigi Fiala')],
        objectives=[('Balloon Bust', 4), ('Combat Patrol', 10), ('Aerodrome Raid', 2)],
        caps=[('Grappa patrol', .25, 'Combat Patrol', 800), ('Piave patrol', .8, 'Combat Patrol', 1500)],
        balloons=balloons,
        air=('spad-s13 sopwith-camel', 'albatros-d5 albatros-d3'), fieldObjective='Aerodrome Raid', flights=fs,
        keep={'f1': 'spad-s13 nieuport-17', 'f2': 'caproni-ca3 nieuport-17', 'f3': 'ansaldo-sva5 spad-s13', 'f4': 'sopwith-camel spad-s13',
              'g1': 'albatros-d5 albatros-d3', 'g2': 'albatros-c3 albatros-d3', 'g3': 'gotha-g5 pfalz-d3',
              'g4': 'albatros-d3 pfalz-d3'}))

for spec in SPECS:
    build(spec)
    print(spec['name'])

# the Sortie template's raids on Grappa, which the sortie builder takes in place of its straight ones: by the valley of the
# Piave, as the matches' are, one from every field but Feltre and Alano, whose bombers cannot climb out, each in the aircraft that the builder gives that field
if MAP == 'grappa':
    low, gorge = (5900, -2000), (5700, 2800)
    south = dict(via=[low], out=[gorge], back=[gorge, low])
    short = dict(via=[low], back=[low])
    north = dict(via=[gorge], out=[low], back=[low, gorge])
    write('_raids.ent', '// Grappa\'s raids for the Sortie template, a part that sortie.py takes.\n\n' + ''.join(
        raid('raid_%s' % own, own, enemy, ac, count, 90, .8, 1100, 1500, **route) for own, enemy, ac, count, route in (
            ('f1', 'g2', 'breguet-14', 2, south), ('f2', 'g2', 'handley-page-o400', 2, south),
            ('f3', 'g3', 'caproni-ca3', 2, short), ('f4', 'g3', 'breguet-14', 2, short),
            ('g2', 'f1', 'gotha-g5', 2, north), ('g3', 'f4', 'albatros-c3', 1, dict(back=[low])))))

# the hangars, sized as every other map's are
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from place_hangars import place
place(D)

# and the machine guns along the front, where the map's chart gives it
if os.path.exists('%s/charts/%s/teams.dat' % (ROOT, MAP)):
    from nestline import write as nestLine
    nestLine(ROOT, MAP)

# and each scenario's parked aircraft, last of all, as place_parked_aircraft.py puts them: they stand before the hangars as
# they are sized, and follow the machine guns, and one run is the shipped file
import glob
import place_parked_aircraft
parkedTable = place_parked_aircraft.aircraft_table()
for path in sorted(glob.glob(D + '/multiplayer-*.ent')):
    place_parked_aircraft.place(path, parkedTable)
