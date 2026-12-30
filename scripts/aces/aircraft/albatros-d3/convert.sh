#!/bin/bash
# The Albatros D.III, FlightGear's by Lester Boffo (3D by ArgonV), without decimation, as it ships:
# convert.sh [OUT]. OUT defaults to build/aircraft/albatros-d3. Given this checkout's
# target/aces/models/aircraft/albatros-d3, it writes into it, and runs every step after the conversion,
# which work on the data's own directory: the control surfaces, the wheels, the wings and tail, the
# upscales (upscale.sh, run first) as the clean skins in src/aces/aircraft/albatros-d3, the cockpit's
# leather, the normal and specular maps, and the detail layers over the default and the liveries.
# pilots.py seats the pilot, from a conversion of its own. The prepared .ac goes to
# build/aircraft/albatros-d3.prep. Its .ac names two textures by their author's
# Windows paths, in his Albatros D.I and Fokker E.I: albd2_F.png, the undercarriage's spreader, and
# colorsint.png, the gun sight's bead. They are fetched beside the download, into extra/, and the
# prepared copy of the .ac names every texture by its absolute path. Its spin animation's centre is aft of
# the nose by as much as the propeller is before it, so the hub is the centre of the propeller's and
# spinner's bounds, HUB in FlightGear's frame, which hub.sh's conversion of the blades alone shares.
set -euo pipefail
S=${ACES_SOURCES:-$HOME/Coding/aces-sources}   # FlightGear originals and their prepared copies
HERE=$(cd "$(dirname "$0")/.." && pwd)                # scripts/aces/aircraft
Q=$(cd "$HERE/../../.." && pwd)                       # this aces-data checkout
PYTHON=${ACES_PYTHON:-python3}                        # needs pillow and numpy
# step LABEL: marks the end of a step. Under aircraftfu (AIRCRAFTFU=1) it runs that step's check, and stops after the step named by
# ACES_UNTIL; the recipe run on its own does neither.
step() {
    now=$(date +%s); echo "aircraftfu: $1 took $(( now - ${AF_LAST:-$now} )) s"; export AF_LAST=$now
    if [ -n "${AIRCRAFTFU:-}" ]; then
        "$PYTHON" -I "$Q/tools/aircraftfu/checks.py" albatros-d3 "$1" "$OUT" || { echo "aircraftfu: the check after $1 failed" >&2; exit 1; }
        if [ "${ACES_UNTIL:-}" = "$1" ]; then echo "aircraftfu: stopped after $1, as asked"; exit 0; fi
    fi
}
M=$(sh "$Q/tools/aircraftfu/original.sh" albatros-d3 Models)                            # FGMEMBERS-NONGPL/Albatros-DIII, 4b505b7
X=$(sh "$Q/tools/aircraftfu/original.sh" albatros-d3 extra)                                # albd2_F.png and colorsint.png
OUT_DEFAULT="${ACES_OUT:-$Q/build/aircraft}/albatros-d3"
OUT=${1:-$OUT_DEFAULT}
NAME=albatros-d3
DATA=$Q/target/aces/models/aircraft/$NAME
mkdir -p "$OUT"
OUT=$(cd "$OUT" && pwd)
if [ "$OUT" = "$DATA" ]; then
    # the parts are lifted from the airframe afresh: none is left for acparts.py to put back
    rm -f "$OUT"/*.obj
    "$PYTHON" -I -c 'import sys; sys.path.insert(0, sys.argv[1]); import acjson; acjson.write_parts(sys.argv[2], [])' \
        "$Q/scripts/aces" "$OUT/aircraft.json"
fi
HUB=-1.7145,-0.0108,-0.0006                          # x aft, y right, z up, from the model's origin
P="${ACES_OUT:-$Q/build/aircraft}/albatros-d3.prep"           # never beside OUT, which may be target/
mkdir -p "$P"
"$PYTHON" -I - "$M/albatros_diii.ac" "$P/albatros_diii.ac" "$M" "$X" <<'PY'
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
"$PYTHON" -I "$Q/tools/aircraftfu/convert/ac2obj.py" "$P/albatros_diii.ac" "$OUT" albatros-d3 \
    --propeller '^albatros_diii/(propeller|spinner)$' \
    --drop '^albatros_diii/(propfast|line)$' --hub="$HUB"
step import

if [ "$OUT" != "$DATA" ]; then
    exit 0
fi
WORK=${ACES_OUT:-$Q/build/aircraft}/$NAME.work
U=$(sh "$Q/tools/aircraftfu/original.sh" albatros-d3 prepared/albatros-d3/up)                                   # upscale.sh's
SRC=$Q/src/aces/aircraft/$NAME
SURFACES=$Q/scripts/aces/surfaces/$NAME.py
DETAIL=$Q/scripts/aces/detail/$NAME.py
mkdir -p "$WORK"
bash "$HERE/$NAME/hub.sh" "$P/albatros_diii.ac" "$OUT" "$WORK" "$HUB"
"$PYTHON" -I "$Q/tools/aircraftfu/convert/acparts.py" "$WORK/acparts" $NAME
"$PYTHON" -I "$Q/tools/aircraftfu/convert/acwheels.py" "$WORK/acwheels" $NAME
"$PYTHON" -I "$Q/scripts/aces/acround.py" $NAME
"$PYTHON" -I "$Q/scripts/aces/acbreak.py" "$WORK/acbreak" $NAME
step split
# The upscales in place of the conversion's textures: the skins' as their clean skins, from which
# acsurfaces.py and acdetail.py make what ships, and the instruments' as they ship.
mkdir -p "$SRC"
"$PYTHON" -I - "$Q/scripts/aces" "$U" "$OUT" "$SRC" <<'SEED'
import os, sys
sys.path.insert(0, sys.argv[1])
from PIL import Image
import acmaterials as am
up, out, src = sys.argv[2:5]
for t in ('fuse', 'wings1', 'int-wood', 'spandau'):
    am.save_jpeg(Image.open(os.path.join(up, t + '.png')), os.path.join(src, t + '.jpg'))
    os.remove(os.path.join(out, t + '.png'))
am.save_jpeg(Image.open(os.path.join(up, 'instruments.png')), os.path.join(out, 'instruments.jpg'))
SEED
"$PYTHON" -I "$Q/scripts/aces/acleather.py" "$SURFACES"
step leather
# the coaming's faces are the leather's now, and its photograph is unused (the loader drops the empty
# group that acleather.py leaves, and loads no material for it)
if ! awk -v m="aircraft/$NAME/leather" '/^usemtl /{u=$2} /^f / && u==m{n++} END{exit !n}' "$OUT"/*.obj; then
    rm -f "$OUT/leather.png" "$OUT/leather.mat"
fi
# the rest is rebuild.sh's: the sheets painted again, the finishes and the rounding of the shapes, the skins and the detail,
# the varnish, the occlusion baked and the thinning. (It was a copy here, in an order that rebuild.sh's finishes.py and shape.py
# had made wrong: acsurfaces.py must see the faces after them.)
step conversion
export AIRCRAFTFU ACES_UNTIL ACES_PYTHON="$PYTHON"
exec bash "$HERE/$NAME/rebuild.sh"
