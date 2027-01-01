#!/bin/bash
# The R.A.F. B.E.12, FlightGear's by Lester Boffo (3D and textures from the FS-WWI artists and ArgonV),
# without decimation, as it ships: convert.sh [OUT]. OUT defaults to build/aircraft/raf-be12. Given this
# checkout's target/aces/models/aircraft/raf-be12, it writes into it, and runs every step after the
# conversion, which work on the data's own directory: the control surfaces, the wheels, the wings and
# tail, the upscales (upscale.sh, run first) as the clean skins in src/aces/aircraft/raf-be12, the
# cockpit's leather, the normal and specular maps, and the detail layers over the default.
# pilots.py seats the pilot, from a conversion of its own.
# The instruments are panel.xml's sub-models, placed by its offsets: the rev counter, the magneto switch,
# the throttle quadrant, the altimeter, the compass and the airspeed indicator. The compass's glass and
# the rev counter's are one file, glass.png, under materials of two transparencies, which ac2obj.py would
# write to one texture: the compass's copy names a copy of it. The propeller is the blades, with their hub
# and bolt, about the centre of their bounds, HUB in FlightGear's frame (the spin animation's centre is
# 0.2 m aft of it), and hub.sh splits the blades from the rest. The model's two Lewis guns, on a stand
# before the pilot, are where it has them, 30 degrees up: its home-defence fit, on the second trigger.
# The Vickers that it flew with at the front, which the model lacks, is FlightGear's Sopwith Camel's
# (vickersMG-ver6.ac, as the Camel's and the S.E.5a's are), merged into the airframe on the port side
# of the cowl, its muzzle at aircraft.json's gun.
set -euo pipefail
S=${ACES_SOURCES:-$HOME/Coding/aces-sources}   # FlightGear originals and their prepared copies
HERE=$(cd "$(dirname "$0")/.." && pwd)                # scripts/aces/aircraft
Q=$(cd "$HERE/../../.." && pwd)                       # this aces-data checkout
PYTHON=${ACES_PYTHON:-python3}                        # needs pillow and numpy
M=$S/raf-be12/dl/Models                               # FGMEMBERS-NONGPL/RAF-BE12, 7c6b6e9
I=$M/instruments
CAMEL=$S/camel-dl/x/sopwithCamel/Models               # FGAddon's sopwithCamel, r21878
# The Vickers' AC3D origin is on its bore, 0.644 m behind its muzzle: placed here, x aft, y right and
# z up from the model's origin, its muzzle is at 4.15 0.435 -0.01 in the airframe's (game x y z), on
# the flat of the cowl's port side, below the exhaust pipe.
VICKERS=-1.518,-0.435,0.15
OUT_DEFAULT="${ACES_OUT:-$Q/build/aircraft}/raf-be12"
OUT=${1:-$OUT_DEFAULT}
NAME=raf-be12
DATA=$Q/target/aces/models/aircraft/$NAME
mkdir -p "$OUT"
OUT=$(cd "$OUT" && pwd)
if [ "$OUT" = "$DATA" ]; then
    # the parts are lifted from the airframe afresh: none is left for acparts.py to put back
    rm -f "$OUT"/*.obj
    "$PYTHON" -I -c 'import sys; sys.path.insert(0, sys.argv[1]); import acjson; acjson.write_parts(sys.argv[2], [])' \
        "$Q/scripts/aces" "$OUT/aircraft.json"
fi
HUB=-2.286,0,0                                        # x aft, y right, z up, from the model's origin
P="${ACES_OUT:-$Q/build/aircraft}/raf-be12.prep"              # never beside OUT, which may be target/
mkdir -p "$P/compass"
cp "$I/compass/glass.png" "$P/compass/compass-glass.png"
"$PYTHON" -I - "$I/compass/compass.ac" "$P/compass/compass.ac" "$I/compass" <<'PY'
import os, re, sys
src, dst, folder = sys.argv[1:4]
def absolute(m):
    if m.group(1) == 'glass.png':
        return 'texture "%s"' % os.path.join(os.path.dirname(dst), 'compass-glass.png')
    return 'texture "%s"' % os.path.join(folder, m.group(1))
text = open(src, encoding='latin-1').read()
open(dst, 'w', encoding='latin-1').write(re.sub(r'texture "([^"]*)"', absolute, text))
PY
# The windscreen's material, "glass", is opaque in the .ac: FlightGear draws it with its model-transparent
# effect (raf-be-12.xml). Its texels are all (1,1) of GlassWindshield.png, so the prepared copy makes it an
# untextured pane of a pale blue-grey, 85% transparent, and every texture is named by its absolute path.
"$PYTHON" -I - "$M/rafbe12.ac" "$P/rafbe12.ac" "$M" <<'PY'
import re, sys, os
src, dst, models = sys.argv[1:4]
text = open(src, encoding='latin-1').read()
lines, n = text.split('\n'), 0
for i, line in enumerate(lines):
    if line.startswith('MATERIAL '):
        if n == 7:
            assert line.startswith('MATERIAL "glass" rgb 1 1 1') and 'trans 0' in line, line
            line = line.replace('rgb 1 1 1', 'rgb 0.8 0.9 0.95').replace('trans 0', 'trans 0.85')
            lines[i] = line
        n += 1
text = '\n'.join(lines)
text = text.replace('texture "GlassWindshield.png"\r\n', '').replace('texture "GlassWindshield.png"\n', '')
open(dst, 'w', encoding='latin-1').write(re.sub(r'texture "([^"]*)"', lambda m: 'texture "%s"' % os.path.join(models, m.group(1)), text))
PY
cd "$S"
"$PYTHON" -I "$Q/tools/aircraftfu/convert/ac2obj.py" "$P/rafbe12.ac" "$OUT" raf-be12 \
    --add "$I/tach/tach.ac@0.503,0,0.481" --add "$I/magneto/magneto.ac@0.505,-0.20,0.325" \
    --add "$I/throttle/throttle.ac@0.629,-0.283,0.155" --add "$I/alt/alt.ac@0.505,-0.157,0.392" \
    --add "$P/compass/compass.ac@0.57,0.235,0.179" --add "$I/asi/asi.ac@0.505,0.157,0.392" \
    --add "$CAMEL/vickersMG-ver6.ac@$VICKERS" \
    --propeller '^rafbe12/(propeller|prophub|propbol)$' \
    --drop '^rafbe12/propdisk$' --drop '^vickersMG-ver6[^/]*/(cooling-jacket-low|construction)$' --hub="$HUB"

if [ "$OUT" != "$DATA" ]; then
    exit 0
fi
trap '"$PYTHON" -I -B "$Q/scripts/aces/acsaved.py" raf-be12' EXIT    # the finishes Jay saved
WORK=${ACES_OUT:-$Q/build/aircraft}/$NAME.work
U=$S/raf-be12/up                                 # upscale.sh's
SRC=$Q/src/aces/aircraft/$NAME
SURFACES=$Q/scripts/aces/surfaces/$NAME.py
DETAIL=$Q/scripts/aces/detail/$NAME.py
mkdir -p "$WORK"
bash "$HERE/$NAME/hub.sh" "$P/rafbe12.ac" "$OUT" "$WORK" "$HUB"
"$PYTHON" -I "$Q/tools/aircraftfu/convert/acparts.py" "$WORK/acparts" $NAME
"$PYTHON" -I "$Q/tools/aircraftfu/convert/acwheels.py" "$WORK/acwheels" $NAME
"$PYTHON" -I "$Q/scripts/aces/acround.py" $NAME
"$PYTHON" -I "$Q/scripts/aces/acbreak.py" "$WORK/acbreak" $NAME
# The upscales in place of the conversion's textures: the skins', the cockpit's and the guns' as their
# clean skins, from which acsurfaces.py and acdetail.py make what ships, and the instruments' as they ship.
# The Vickers' textures, the Camel's, are not upscaled: the conversion's are its clean skins, as the
# S.E.5a's are, its palette among them.
mkdir -p "$SRC"
"$PYTHON" -I - "$Q/scripts/aces" "$U" "$OUT" "$SRC" <<'SEED'
import os, sys
sys.path.insert(0, sys.argv[1])
from PIL import Image
import acmaterials as am
up, out, src = sys.argv[2:5]
for name in ('be12_fuse', 'be12_wings', 'cockpit_1', 'cockpit_2', 'Lewis3'):
    am.save_jpeg(Image.open(os.path.join(up, name + '.png')), os.path.join(src, name.lower() + '.jpg'))
    os.remove(os.path.join(out, name.lower() + '.png'))
for name in ('alt', 'asi', 'tach', 'compass', 'compassdisc', 'instruments', 'earlyblimp'):
    am.save_jpeg(Image.open(os.path.join(up, name + '.png')), os.path.join(out, name.lower() + '.jpg'))
for name in ('wood1', 'brushed_alloy', 'brushed_brass2', 'bolt-m8', 'bolt-m8_888888', 'rivet_888888'):
    am.save_jpeg(Image.open(os.path.join(out, name + '.png')).convert('RGB'), os.path.join(src, name + '.jpg'))
    os.remove(os.path.join(out, name + '.png'))
os.replace(os.path.join(out, 'palette.png'), os.path.join(src, 'palette.png'))
SEED
"$PYTHON" -I "$Q/scripts/aces/acleather.py" "$SURFACES"
# what is not fabric, off the skins and onto materials of its own; the fin in the wings' khaki
"$PYTHON" -I "$HERE/$NAME/finishes.py"
"$PYTHON" -I "$HERE/$NAME/paint.py"
"$PYTHON" -I "$Q/scripts/aces/acsurfaces.py" build "$SURFACES"
"$PYTHON" -I "$Q/scripts/aces/acdetail.py" classes "$DETAIL"
"$PYTHON" -I "$Q/scripts/aces/acdetail.py" build "$DETAIL"
# acsurfaces.py sets each layered material's roughness only once acdetail.py has named its normal map
"$PYTHON" -I "$Q/scripts/aces/acsurfaces.py" mats "$SURFACES"
# this repository's own Lewis in place of the model's
"$PYTHON" -I "$Q/scripts/aces/aclewis.py" raf-be12
# the windscreen rounded, and the ring sight's card, which was fixed to nothing, taken off
"$PYTHON" -I "$HERE/$NAME/windscreen.py"
# the ambient occlusion of what ships, last: whatever writes an OBJ again drops it
"$PYTHON" -I "$Q/tools/aircraftfu/convert/acocclusion.py" raf-be12
# last, what each part hides of itself goes (NOTES.md): 53,929 triangles to 41,585
"$PYTHON" -I "$Q/tools/aircraftfu/convert/acthin.py" raf-be12
# the cloth as cloth, and the maps for roughness 1: last, over what the recipes above have made (NOTES.md, 1 January)
rm -f "$Q/target/aces/models/aircraft/raf-be12/relief.json"
"$PYTHON" -I -B "$HERE/$NAME/relief.py"
