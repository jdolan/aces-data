#!/bin/bash
# The Albatros D.I, FlightGear's by Lester Boffo, without decimation, as it ships: convert.sh [OUT].
# OUT defaults to build/aircraft/albatros-d1. Given this checkout's target/aces/models/aircraft/albatros-d1,
# it writes into it, and runs every step after the conversion, which work on the data's own directory: the
# control surfaces, the wheels, the wings and tail, the upscales (upscale.sh, run first) as the clean skins in
# src/aces/aircraft/albatros-d1, the normal and specular maps, and the detail layers over the default and the
# liveries. pilots.py seats the pilot, from a conversion of its own. The prepared .ac goes to
# build/aircraft/albatros-d1.prep, which names every texture by its absolute path.
# The model's spin animation turns the propeller, its propdisc and the spinner about x-m -1.872, which is
# within the propeller's and spinner's bounds (x-m -1.806 to -2.120, whose centre is -1.963), and, as nothing
# in y or z moves, the same axis. The hub is the centre of those bounds, HUB in FlightGear's frame, which
# hub.sh's conversion of the blades alone shares, as the Albatros D.III's is.
set -euo pipefail
S=${ACES_SOURCES:-$HOME/Coding/aces-sources}   # FlightGear originals and their prepared copies
HERE=$(cd "$(dirname "$0")/.." && pwd)                # scripts/aces/aircraft
Q=$(cd "$HERE/../../.." && pwd)                       # this aces-data checkout
PYTHON=${ACES_PYTHON:-python3}                        # needs pillow and numpy
M=$S/albatros-d1/dl/Models                            # FGMEMBERS-NONGPL/Albatros-DI, 9ee195b
OUT_DEFAULT="${ACES_OUT:-$Q/build/aircraft}/albatros-d1"
OUT=${1:-$OUT_DEFAULT}
NAME=albatros-d1
DATA=$Q/target/aces/models/aircraft/$NAME
mkdir -p "$OUT"
OUT=$(cd "$OUT" && pwd)
if [ "$OUT" = "$DATA" ]; then
    # the parts are lifted from the airframe afresh: none is left for acparts.py to put back
    rm -f "$OUT"/*.obj
    "$PYTHON" -I -c 'import sys; sys.path.insert(0, sys.argv[1]); import acjson; acjson.write_parts(sys.argv[2], [])' \
        "$Q/scripts/aces" "$OUT/aircraft.json"
fi
HUB=-1.963,-0.001,0                                  # x aft, y right, z up, from the model's origin
P="${ACES_OUT:-$Q/build/aircraft}/albatros-d1.prep"           # never beside OUT, which may be target/
mkdir -p "$P"
"$PYTHON" -I - "$M/albatros_d.i.ac" "$P/albatros_d.i.ac" "$M" <<'PY'
import re, sys, os
src, dst, models = sys.argv[1:4]
def absolute(m):
    return 'texture "%s"' % os.path.join(models, m.group(1))
text = open(src, encoding='latin-1').read()
open(dst, 'w', encoding='latin-1').write(re.sub(r'texture "([^"]*)"', absolute, text))
PY
cd "$S"
"$PYTHON" -I "$Q/tools/aircraftfu/convert/ac2obj.py" "$P/albatros_d.i.ac" "$OUT" albatros-d1 \
    --propeller '^albatros_d.i/(propeller|spinner)$' \
    --drop '^albatros_d.i/propdisc$' --hub="$HUB"

if [ "$OUT" != "$DATA" ]; then
    exit 0
fi
WORK=${ACES_OUT:-$Q/build/aircraft}/$NAME.work
U=$S/albatros-d1/up                                   # upscale.sh's
SRC=$Q/src/aces/aircraft/$NAME
SURFACES=$Q/scripts/aces/surfaces/$NAME.py
DETAIL=$Q/scripts/aces/detail/$NAME.py
mkdir -p "$WORK"
bash "$HERE/$NAME/hub.sh" "$P/albatros_d.i.ac" "$OUT" "$WORK" "$HUB"
"$PYTHON" -I "$Q/tools/aircraftfu/convert/acparts.py" "$WORK/acparts" $NAME
"$PYTHON" -I "$Q/tools/aircraftfu/convert/acwheels.py" "$WORK/acwheels" $NAME
"$PYTHON" -I "$Q/scripts/aces/acround.py" $NAME
"$PYTHON" -I "$Q/scripts/aces/acbreak.py" "$WORK/acbreak" $NAME
# The upscales in place of the conversion's textures: the skins' as their clean skins, from which
# acsurfaces.py and acdetail.py make what ships.
mkdir -p "$SRC"
"$PYTHON" -I - "$Q/scripts/aces" "$U" "$OUT" "$SRC" <<'SEED'
import os, sys
sys.path.insert(0, sys.argv[1])
from PIL import Image
import acmaterials as am
up, out, src = sys.argv[2:5]
for t in ('albd2_f', 'albd2_w', 'albintwalls', 'spandau', 'wood2'):
    am.save_jpeg(Image.open(os.path.join(up, {'albd2_f': 'albd2_F', 'albd2_w': 'albd2_W'}.get(t, t) + '.png')),
                 os.path.join(src, t + '.jpg'))
    os.remove(os.path.join(out, t + '.png'))
SEED
"$PYTHON" -I "$Q/scripts/aces/acsurfaces.py" build "$SURFACES"
"$PYTHON" -I "$Q/scripts/aces/acdetail.py" classes "$DETAIL"
"$PYTHON" -I "$Q/scripts/aces/acdetail.py" build "$DETAIL"
# acsurfaces.py sets each layered material's roughness only once acdetail.py has named its normal map
"$PYTHON" -I "$Q/scripts/aces/acsurfaces.py" mats "$SURFACES"
# the ailerons' leading edges, round about their hinges: the model's end square
"$PYTHON" -I "$Q/scripts/aces/achinge.py" albatros-d1 aileron-left aileron-right
# the ambient occlusion of what ships, last: whatever writes an OBJ again drops it
"$PYTHON" -I "$Q/tools/aircraftfu/convert/acocclusion.py" albatros-d1
