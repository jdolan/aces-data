#!/usr/bin/env python3
"""Checks that target/aces/docs/credits.json, which the credits page shows, covers what aces carries: every
docs/*.txt and SOURCES.md, and every aircraft, through the record of the model it uses.

    checkcredits.py

Each record names those it credits, as credits.json names them; a record of our own work, or one that names no
author, has none. Add a record here when you add one to docs, and its makers to credits.json.
"""
import glob
import json
import os
import re
import sys

ACES = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'target', 'aces')
SECTIONS = ['Aircraft', 'The pilot', 'Buildings', 'Vehicles', 'Trees and grass', 'Sky and clouds', 'Sounds', 'Music', 'Maps',
            'Lettering']

FG = 'FlightGear\'s authors'
BARANGER, BOFFO, HOFMAN, MGG8 = 'Emmanuel Baranger', 'Lester Boffo', 'Erik Hofman', 'mgg8'
ARGONV, FSWWI = 'ArgonV', 'The artists of Fighter Squadron-WWI'
MARINES, NAVY = 'The United States Marine Band', 'The United States Navy Band'
TUYTEL, KUMAR = 'Rob Tuytel', 'Amal Kumar'
MESHY = 'Jay Dolan, with Meshy (meshy.ai)'
POLYHAVEN = [TUYTEL, KUMAR, 'Stephan Seeliger', 'Dimitrios Savva']

COVERS = {
    'maps-argonne': ['IGN'], 'maps-st-mihiel': ['IGN'], 'maps-vosges': ['IGN'],
    'maps-flanders': ['Digitaal Vlaanderen', 'Vlaamse Milieumaatschappij', 'Wikidata'],
    'maps-london': ['Ordnance Survey'],
    'maps-grappa': ['INGV', 'Regione del Veneto', 'ESA WorldCover'],
    'maps-cappy': [], 'maps-verdun': [],
    'models-aeg-g4': [MGG8], 'models-rumpler-c4': [MGG8], 'models-staaken-r6': [MGG8, BARANGER],
    'models-sopwith-strutter': [MGG8], 'models-sopwith-dolphin': [MGG8], 'models-sopwith-pup': [MGG8],
    'models-sopwith-snipe': [MGG8],
    'models-airco-dh2': [BARANGER], 'models-albatros-b2': [BARANGER], 'models-ansaldo-sva5': [BARANGER],
    'models-breguet-14': [BARANGER, BOFFO], 'models-caproni-ca3': [BARANGER], 'models-caudron-g3': [BARANGER],
    'models-caudron-g4': [BARANGER, BOFFO], 'models-fokker-e3': [BARANGER], 'models-gotha-g5': [BARANGER, BOFFO],
    'models-handley-page-o400': [BARANGER, BOFFO], 'models-nieuport-11': [BARANGER], 'models-raf-se5a': [BARANGER, 'Vivian Meazza'],
    'models-spad-s7': [BARANGER],
    'models-albatros-c3': [BOFFO, FSWWI], 'models-albatros-d1': [BOFFO], 'models-albatros-d3': [BOFFO, ARGONV, FSWWI],
    'models-bristol-scout': [BOFFO, ARGONV, '3DP'], 'models-raf-be12': [BOFFO, ARGONV, '3DP'],
    'models-albatros-d5': ['W. E. Stephens', 'Kurt Schwabauer'],
    'models-fokker-d7': ['crazyyaun'],
    'models-fokker-d8': ['Jonpupu', HOFMAN], 'models-fokker-dr1': [HOFMAN],
    'models-halberstadt-d3': ['wayokama72'], 'models-nieuport-28': ['wadimwall'],
    'models-nieuport-17': ['Paolo Matricardi', 'Dan Hopgood', 'Vivian Meazza'],
    'models-pfalz-d3': ['Timothy Rogers', 'Dan Hopgood'],
    'models-siemens-schuckert-d4': ['Gasthood'],
    'models-sopwith-camel': ['AJ MacLeod', 'Vivian Meazza'],
    'models-sopwith-triplane': [MGG8, 'BSquared18 (aka Bill)'],
    'models-spad-s13': ['Paolo Matricardi', 'Vivian Meazza'],
    'models-zeppelin-l30': ['Rasmus.Eist'],
    'models-mounts': [], 'models-balloon': [],
    'players-pilot': ['JohnyxTR', 'Jayie'],
    'models-buildings-chapel': ['yd'],
    'models-buildings-church': [FG] + POLYHAVEN, 'models-buildings-farmhouse1': [FG] + POLYHAVEN,
    'models-buildings-farmhouse2': [FG] + POLYHAVEN, 'models-buildings-farmhouse3': [FG] + POLYHAVEN,
    'models-buildings-farmhouse4': [FG] + POLYHAVEN, 'models-buildings-farmshed': [FG] + POLYHAVEN,
    'models-buildings-logshed': [FG] + POLYHAVEN, 'models-buildings-stonefarm': [FG] + POLYHAVEN,
    'models-buildings-thatchfarm': [FG] + POLYHAVEN,
    'models-buildings-cottage': ['Vinrax, vinrax@gmail.com'], 'models-buildings-dovecote': ['bobjh'],
    'models-buildings-hangar': ['ElectricL'], 'models-buildings-postmill': ['Enetheru'],
    'models-buildings-ruin_farmhouse': ['bobjh', 'Andreas F. Borchert'],
    'models-buildings-ruin_longhouse': ['Farrer (http://dnt.dnteam.org)'],
    'models-buildings-ruin_stonehouse': ['knik1985'], 'models-buildings-slatehouse': ['knik1985'],
    'models-buildings-stonehouse': ['knik1985'], 'models-buildings-shed': ['System G6 (Qoma)'],
    'models-buildings-thatchcottage': ['Spiral Softworks'],
    'models-buildings-timberhouse': ['_Creature_', 'FlakDeau'], 'models-buildings-timberhouse2': ['_Creature_'],
    'models-buildings-townhouse': ['Drummyfish'], 'models-buildings-woodhouse': ['sandsound'],
    'models-windsock': [HOFMAN],
    'models-beech': ['geekygnome'], 'models-broadleaf': ['Julius Krischan Makowka (Julius)'],
    'models-oak2': ['Julius Krischan Makowka (Julius)'],
    'models-pine': ['Moser Juan José (jjmoser)'], 'models-pine2': ['Moser Juan José (jjmoser)'],
    'models-tree': ['Nobiax (yughues)'], 
    'models-grass': ['Nobiax (yughues)'], 'models-trees': [FG],
    'textures-aerial_grass_detail': [TUYTEL], 'textures-detail_ground': ['ambientCG'], 'textures-water': [], 'models-woods': [],
    'sky-clear': ['Greg Zaal', 'Jarod Guest'], 'sky-overcast': ['Greg Zaal', 'Jarod Guest', 'Sergey Rudavin'],
    'sprites-cumulus': [],
    'sounds-gibs': ['Slave2theLight'], 'sounds-machinegun-fire': ['Q009'], 'quetoo-data': ['Jockum Skoglund aka hipshot (www.zfight.com)'],
    'music': [MARINES, NAVY, 'Großes Odeon-Orchester', 'John Philip Sousa', 'Ludwig van Beethoven',
              'Johann Strauss the Elder', 'Johann Gottfried Piefke', 'Josef Franz Wagner', 'Julius Fučík'],
    # the records beside their files
    'sounds/aircraft/SOURCES': ['The Shuttleworth Trust', 'AJ MacLeod', 'Vivian Meazza', BARANGER, 'Nik lapolice'],
    'sounds/ambient/SOURCES': ['isaiah658', 'syncopika', 'Wolfgang_', 'Flixberry Entertainment'],
    'sounds/misc/SOURCES': ['U.S. Army'],
    'sounds/artillery/SOURCES': [],
    'models/projectiles/bomb/SOURCES': ['Mystic Mike (Mike Hosker)'],
    'models/projectiles/shell/SOURCES': ['Kutejnikov'],
    'models/mapobjects/artillery/SOURCES': [MESHY],
    'models/mapobjects/stonewall/SOURCES': ['Dario Barresi', 'Charlotte Baglioni'],
    'models/mapobjects/hedge/SOURCES': ['Nobiax (yughues)'],
    'models/vehicles/closed-rail-car/SOURCES': [MESHY], 'models/vehicles/german-lorry/SOURCES': [MESHY],
    'models/vehicles/liberty-truck/SOURCES': [MESHY], 'models/vehicles/jinty/SOURCES': ['pasquill'],
    'models/vehicles/motor-pinnace/SOURCES': ['sayoend'],
    'models/vehicles/tug/SOURCES': ['Gabrielcambreling'], 'models/vehicles/barge/SOURCES': ['JohanC'],
    'models/vehicles/v-class-destroyer/SOURCES': ['fabirbige'],
    'sounds/vehicles/SOURCES': ['craigsmith', 'Benboncan', 'derplayer'],
    'sounds/aircraft/tree/SOURCES': ['ecfike'],
    'ui/SOURCES': ['Vernon Adams', 'Impallari Type'],
}


def main():
    wrong = []
    with open(os.path.join(ACES, 'docs', 'credits.json'), encoding='utf-8') as f:
        credits = json.load(f)
    if [s.get('section') for s in credits] != SECTIONS:
        wrong.append('the sections are not %s' % ', '.join(SECTIONS))
    named = set()
    for section in credits:
        whos = [c.get('who') for c in section.get('credits', [])]
        named.update(whos)
        if len(whos) != len(set(whos)):
            wrong.append('%s: someone is named twice' % section.get('section'))
        for c in section.get('credits', []):
            if not c.get('who') or not c.get('what') or set(c) - {'who', 'what', 'terms'}:
                wrong.append('%s: %s is not a who, a what and terms' % (section.get('section'), c))

    records = {os.path.basename(p)[:-4] for p in glob.glob(os.path.join(ACES, 'docs', '*.txt'))
               if not p.endswith('.license.txt')}
    records |= {os.path.relpath(p, ACES)[:-3] for p in glob.glob(os.path.join(ACES, '**', 'SOURCES.md'), recursive=True)}
    for record in sorted(records - set(COVERS)):
        wrong.append('%s: a record that nothing here covers' % record)
    for record in sorted(set(COVERS) - records):
        wrong.append('%s: covered here, but there is no such record' % record)
    for record, makers in sorted(COVERS.items()):
        for who in makers:
            if who not in named:
                wrong.append('%s: %s is not in credits.json' % (record, who))
    for who in sorted(named - {who for makers in COVERS.values() for who in makers}):
        wrong.append('%s is in credits.json, but no record names them' % who)

    for directory in sorted(glob.glob(os.path.join(ACES, 'models', 'aircraft', '*'))):
        path = os.path.join(directory, 'aircraft.json')
        if not os.path.exists(path):
            continue
        text = open(path, encoding='utf-8').read()
        text = '\n'.join(l for l in text.splitlines() if not l.lstrip().startswith('//'))
        model = re.search(r'^  "model"\s*:\s*"([^"]+)"', text, re.M)
        model = model.group(1) if model else os.path.basename(directory)
        if 'models-%s' % model not in COVERS:
            wrong.append('%s: no record for its model, models-%s.txt' % (os.path.basename(directory), model))

    for line in wrong:
        print(line)
    print('%d records, %d named: %s' % (len(records), len(named), 'all covered' if not wrong else '%d wrong' % len(wrong)))
    sys.exit(1 if wrong else 0)


if __name__ == '__main__':
    main()
