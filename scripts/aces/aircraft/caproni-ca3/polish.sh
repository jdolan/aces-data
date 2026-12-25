#!/bin/bash
# Gives the Caproni Ca.3's parts their materials, from the converted model: polish.sh. Run it on the OBJs as convert.sh,
# acsurfaces.py and acdetail.py leave them; run again, it changes nothing. Start it through heavy.sh: it paints two
# skins of 4096.
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
PYTHON=${ACES_PYTHON:-/Users/jdolan/Coding/quetoo/src/tools/.venv/bin/python3}
"$PYTHON" -I -B "$HERE/finishes.py"
"$PYTHON" -I -B "$HERE/swatches.py"
"$PYTHON" -I -B "$HERE/../../acgunmetal.py" caproni-ca3 gun
"$PYTHON" -I -B "$HERE/finishes.py" --tidy      # so that a second run writes the same OBJ
# nothing wears the old sheet or the guns' cut-out now
F="$HERE/../../../../target/aces/models/aircraft/caproni-ca3"
rm -f "$F"/texture.jpg "$F"/texture.mat "$F"/texture_norm.jpg "$F"/texture_spec.png \
      "$F"/gun.jpg "$F"/gun.mat "$F"/gun_norm.jpg "$F"/gun_spec.png
