#!/bin/bash
# The Bristol Scout, FlightGear's Scout D by Lester Boffo (3D and textures from the FS-WWI artists and
# ArgonV), without decimation, as it ships: convert.sh [OUT]. OUT defaults to
# build/aircraft/bristol-scout. Given this checkout's target/aces/models/aircraft/bristol-scout, it
# writes into it, and runs every step after the conversion, which work on the data's own directory:
# the control surfaces, the wheels, the wings and tail, the upscales (upscale.sh, run first) as the
# clean skins in src/aces/aircraft/bristol-scout, the cockpit's leather, the normal and specular maps,
# and the detail layers over the default and the liveries. pilots.py seats the pilot, from a
# conversion of its own.
# The instruments are panel.xml's sub-models, placed by its offsets. Its fuel valve's are turned -90
# degrees in roll, which --add cannot do, so a turned copy is made into build/aircraft/bristol-scout.prep
# by acturn.py. The Le Rhone spins with its propeller, as a rotary does, so the propeller is the
# engine, the hub, the spinner and the blades together, about the blades' centre, HUB in FlightGear's
# frame, and hub.sh splits the blades from the rest. Both of the model's Lewis guns are kept: the one
# on the mount over the upper wing is the gun that fires, as FlightGear's fires it, and the one on the
# left of the cockpit, angled outward past the propeller as Hawker's was, is left as the model has it.
set -euo pipefail
S=${ACES_SOURCES:-$HOME/Coding/aces-sources}   # FlightGear originals and their prepared copies
HERE=$(cd "$(dirname "$0")/.." && pwd)                # scripts/aces/aircraft
Q=$(cd "$HERE/../../.." && pwd)                       # this aces-data checkout
PYTHON=${ACES_PYTHON:-python3}                        # needs pillow and numpy
M=$S/bristol-scout/dl/Bristol-Scout/Models            # Lester Boffo's Bristol-Scout, as Jay downloaded it
I=$M/instruments
OUT_DEFAULT="${ACES_OUT:-$Q/build/aircraft}/bristol-scout"
OUT=${1:-$OUT_DEFAULT}
NAME=bristol-scout
DATA=$Q/target/aces/models/aircraft/$NAME
mkdir -p "$OUT"
OUT=$(cd "$OUT" && pwd)
if [ "$OUT" = "$DATA" ]; then
    # the parts are lifted from the airframe afresh: none is left for acparts.py to put back
    rm -f "$OUT"/*.obj
    "$PYTHON" -I -c 'import sys; sys.path.insert(0, sys.argv[1]); import acjson; acjson.write_parts(sys.argv[2], [])' \
        "$Q/scripts/aces" "$OUT/aircraft.json"
fi
HUB=-1.635,0,0                                        # x aft, y right, z up, from the model's origin
P="${ACES_OUT:-$Q/build/aircraft}/bristol-scout.prep"         # never beside OUT, which may be target/
mkdir -p "$P/fuelvalve"
"$PYTHON" -I "$HERE/../../../tools/aircraftfu/convert/acturn.py" "$I/fuelvalve/fuelvalve.ac" "$P/fuelvalve/fuelvalve.ac" --roll -90 > /dev/null
# The compass's glass and the rev counter's are one file, glass.png, under materials of two
# transparencies, which ac2obj.py would write to one texture: the compass's copy names a copy of it.
mkdir -p "$P/compass"
cp "$I/compass/glass.png" "$P/compass/lens.png"
"$PYTHON" -I - "$I/compass/compass.ac" "$P/compass/compass.ac" "$I/compass" <<'PY'
import os, re, sys
src, dst, folder = sys.argv[1:4]
def absolute(m):
    if m.group(1) == 'glass.png':
        return 'texture "%s"' % os.path.join(os.path.dirname(dst), 'lens.png')
    return 'texture "%s"' % os.path.join(folder, m.group(1))
text = open(src, encoding='latin-1').read()
open(dst, 'w', encoding='latin-1').write(re.sub(r'texture "([^"]*)"', absolute, text))
PY
cd "$S"
"$PYTHON" -I "$Q/tools/aircraftfu/convert/ac2obj.py" "$M/bristol-scout.ac" "$OUT" bristol-scout \
    --add "$P/fuelvalve/fuelvalve.ac@0.224,-0.201,0.307" \
    --add "$I/tach/tach.ac@0.298,-0.151,0.349" \
    --add "$I/magneto/mag_switch.ac@0.298,-0.195,0.248" --add "$I/magneto/mag_switch.ac@0.298,-0.253,0.248" \
    --add "$I/alt/alt.ac@0.298,0,0.280" --add "$P/compass/compass.ac@0.157,0.27,-0.072" \
    --add "$I/asi/asi.ac@0.298,0.141,0.376" \
    --propeller '^bristol-scout/(propeller|prophub|propbol|LeRhone-9C)$' \
    --drop '^bristol-scout/propdisk$' --hub="$HUB"

if [ "$OUT" != "$DATA" ]; then
    exit 0
fi
WORK=${ACES_OUT:-$Q/build/aircraft}/$NAME.work
U=$S/bristol-scout/up                                 # upscale.sh's
SRC=$Q/src/aces/aircraft/$NAME
SURFACES=$Q/scripts/aces/surfaces/$NAME.py
DETAIL=$Q/scripts/aces/detail/$NAME.py
mkdir -p "$WORK"
bash "$HERE/$NAME/hub.sh" "$M/bristol-scout.ac" "$OUT" "$WORK" "$HUB"
"$PYTHON" -I "$Q/tools/aircraftfu/convert/acparts.py" "$WORK/acparts" $NAME
"$PYTHON" -I "$Q/tools/aircraftfu/convert/acwheels.py" "$WORK/acwheels" $NAME
"$PYTHON" -I "$Q/scripts/aces/acround.py" $NAME
"$PYTHON" -I "$Q/scripts/aces/acbreak.py" "$WORK/acbreak" $NAME
# The upscales in place of the conversion's textures: the skins', the engine's and the guns' as their
# clean skins, from which acsurfaces.py and acdetail.py make what ships, and the cockpit's canvas, its
# fittings' and the instruments' as they ship.
mkdir -p "$SRC"
"$PYTHON" -I - "$Q/scripts/aces" "$U" "$OUT" "$SRC" <<'SEED'
import os, sys
sys.path.insert(0, sys.argv[1])
from PIL import Image
import acmaterials as am
up, out, src = sys.argv[2:5]
for name in ('Bristol1', 'Bristol2', 'BScoutCp', 'Lerhone-9C', 'Lewis3'):
    am.save_jpeg(Image.open(os.path.join(up, name + '.png')), os.path.join(src, name.lower() + '.jpg'))
    os.remove(os.path.join(out, name.lower() + '.png'))
for name in ('Canvas', 'cockpitMisc', 'alt', 'asi', 'tach', 'compass', 'compassdisc', 'instruments'):
    am.save_jpeg(Image.open(os.path.join(up, name + '.png')), os.path.join(out, name.lower() + '.jpg'))
SEED
"$PYTHON" -I "$Q/scripts/aces/acleather.py" "$SURFACES"
"$PYTHON" -I "$Q/scripts/aces/acsurfaces.py" build "$SURFACES"
"$PYTHON" -I "$Q/scripts/aces/acdetail.py" classes "$DETAIL"
"$PYTHON" -I "$Q/scripts/aces/acdetail.py" build "$DETAIL"
# acsurfaces.py sets each layered material's roughness only once acdetail.py has named its normal map
"$PYTHON" -I "$Q/scripts/aces/acsurfaces.py" mats "$SURFACES"
# this repository's own Lewis in place of the model's
"$PYTHON" -I "$Q/scripts/aces/aclewis.py" bristol-scout
# the ambient occlusion of what ships, last: whatever writes an OBJ again drops it
"$PYTHON" -I "$Q/tools/aircraftfu/convert/acocclusion.py" bristol-scout
