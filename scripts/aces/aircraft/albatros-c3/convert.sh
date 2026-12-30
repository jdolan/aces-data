#!/bin/bash
# The Albatros C.III, FlightGear's by Lester Boffo and the artists of FS-WWI, without decimation, as it ships:
# convert.sh [OUT]. OUT defaults to build/aircraft/albatros-c3. Given this checkout's
# target/aces/models/aircraft/albatros-c3, it writes into it, and runs every step after the conversion, which
# work on the data's own directory: the control surfaces, the wheels, the wings and tail, the upscales
# (upscale.sh, run first) as the clean skins in src/aces/aircraft/albatros-c3, the normal and specular maps, the
# detail layers over the default and the livery, and the observer's gun, lifted out for his hands. pilots.py seats the pilot and the observer, from a
# conversion of its own. The prepared .ac goes to build/aircraft/albatros-c3.prep. Its .ac names four textures by
# its author's Windows paths: albd2_F.png (the throttle's), from his Albatros D.I, avici_1.png (the radiator's
# and the spinner's), from his Aviatik C.I, and aviatic-bii.png (the elevator horns'), from the Aviatik B.II.
# They are fetched beside the download, into extra/, and the prepared copy of the .ac names every texture by its
# absolute path. The spin animation's centre (albatros-ciii-model.xml's) is the centre of the propeller's and
# shaft's bounds, so that is the hub, HUB in FlightGear's frame, which hub.sh's conversion of the blades alone
# shares. The model is used as it is drawn, 8.43 m long with its propeller and 12.10 m in span, which is 3.5%
# over its published 11.69 m.
set -euo pipefail
S=${ACES_SOURCES:-$HOME/Coding/aces-sources}   # FlightGear originals and their prepared copies
HERE=$(cd "$(dirname "$0")/.." && pwd)                # scripts/aces/aircraft
Q=$(cd "$HERE/../../.." && pwd)                       # this aces-data checkout
PYTHON=${ACES_PYTHON:-python3}                        # needs pillow and numpy
M=$S/albatros-c3/dl/Models                            # FGMEMBERS-NONGPL/Albatros-CIII, 7080f71
X=$S/albatros-c3/extra                                # albd2_F.png, avici_1.png and aviatic-bii.png
OUT_DEFAULT="${ACES_OUT:-$Q/build/aircraft}/albatros-c3"
OUT=${1:-$OUT_DEFAULT}
NAME=albatros-c3
DATA=$Q/target/aces/models/aircraft/$NAME
mkdir -p "$OUT"
OUT=$(cd "$OUT" && pwd)
if [ "$OUT" = "$DATA" ]; then
    # the parts are lifted from the airframe afresh: none is left for acparts.py to put back
    rm -f "$OUT"/*.obj
    "$PYTHON" -I -c 'import sys; sys.path.insert(0, sys.argv[1]); import acjson; acjson.write_parts(sys.argv[2], [])' \
        "$Q/scripts/aces" "$OUT/aircraft.json"
fi
HUB=-2.0002,-0.0004,0.2617                           # x aft, y right, z up, from the model's origin
P="${ACES_OUT:-$Q/build/aircraft}/albatros-c3.prep"           # never beside OUT, which may be target/
mkdir -p "$P"
"$PYTHON" -I - "$M/albatros_ciii.ac" "$P/albatros_ciii.ac" "$M" "$X" <<'PY'
import re, sys, os
src, dst, models, extra = sys.argv[1:5]
def absolute(m):
    tex = m.group(1)
    if ':' in tex or '\\' in tex or tex.startswith('/'):
        return 'texture "%s"' % os.path.join(extra, re.split(r'[\\/]', tex)[-1])
    return 'texture "%s"' % os.path.join(models, tex)
text = open(src, encoding='latin-1').read()
open(dst, 'w', encoding='latin-1').write(re.sub(r'texture "([^"]*)"', absolute, text))
PY
cd "$S"
"$PYTHON" -I "$Q/tools/aircraftfu/convert/ac2obj.py" "$P/albatros_ciii.ac" "$OUT" albatros-c3 \
    --propeller '^albatros_ciii/(propeller|propshaft|bol)$' \
    --drop '^albatros_ciii/propfast$' --hub="$HUB"

if [ "$OUT" != "$DATA" ]; then
    exit 0
fi
WORK=${ACES_OUT:-$Q/build/aircraft}/$NAME.work
U=$S/albatros-c3/up                                   # upscale.sh's
SRC=$Q/src/aces/aircraft/$NAME
SURFACES=$Q/scripts/aces/surfaces/$NAME.py
DETAIL=$Q/scripts/aces/detail/$NAME.py
mkdir -p "$WORK"
bash "$HERE/$NAME/hub.sh" "$P/albatros_ciii.ac" "$OUT" "$WORK" "$HUB"
"$PYTHON" -I "$Q/tools/aircraftfu/convert/acparts.py" "$WORK/acparts" $NAME
"$PYTHON" -I "$Q/tools/aircraftfu/convert/acwheels.py" "$WORK/acwheels" $NAME
"$PYTHON" -I "$Q/scripts/aces/acround.py" $NAME
"$PYTHON" -I "$Q/scripts/aces/acbreak.py" "$WORK/acbreak" $NAME
# the source's mapping mended, before anything is baked through it: the wing at the ailerons' slots, and the
# tail flattened
"$PYTHON" -I "$HERE/$NAME/slot_uvs.py"
"$PYTHON" -I "$HERE/$NAME/tail_uvs.py"
# The upscales in place of the conversion's textures, as the clean skins from which acsurfaces.py and
# acdetail.py make what ships.
mkdir -p "$SRC"
"$PYTHON" -I - "$Q/scripts/aces" "$U" "$OUT" "$SRC" <<'SEED'
import os, sys
sys.path.insert(0, sys.argv[1])
from PIL import Image
import acmaterials as am
up, out, src = sys.argv[2:5]
for t, name in (('albatros_ciii_f', 'albatros_ciii_F'), ('albatros_ciii_w', 'albatros_ciii_w'), ('wood2', 'wood2'),
                ('mercedes160', 'Mercedes160'), ('parabellum', 'Parabellum'), ('spandau', 'spandau')):
    am.save_jpeg(Image.open(os.path.join(up, name + '.png')).convert('RGB'), os.path.join(src, t + '.jpg'))
    os.remove(os.path.join(out, t + '.png'))
SEED
"$PYTHON" -I "$Q/scripts/aces/acsurfaces.py" build "$SURFACES"
"$PYTHON" -I "$Q/scripts/aces/acdetail.py" classes "$DETAIL"
"$PYTHON" -I "$Q/scripts/aces/acdetail.py" build "$DETAIL"
# acsurfaces.py sets each layered material's roughness only once acdetail.py has named its normal map
"$PYTHON" -I "$Q/scripts/aces/acsurfaces.py" mats "$SURFACES"
# last: the observer's Parabellum and its post leave the airframe, to be drawn in his hands
"$PYTHON" -I "$Q/scripts/aces/acweapon.py" $NAME
# the ambient occlusion of what ships, last: whatever writes an OBJ again drops it
"$PYTHON" -I "$Q/tools/aircraftfu/convert/acocclusion.py" albatros-c3
