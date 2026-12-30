#!/bin/bash
# Upscales the R.A.F. B.E.12's textures, 4x by Upscayl and capped at 2048 px (upscale.py), into
# $ACES_SOURCES/raf-be12/up: the skins, the cockpit and the gun by ultramix-balanced-4x, which keeps
# the paint's grain, and the instruments' faces by upscayl-standard-4x, which keeps their lettering
# crisp. An upscale that is there already is kept.
set -euo pipefail
S=${ACES_SOURCES:-$HOME/Coding/aces-sources}
HERE=$(cd "$(dirname "$0")/.." && pwd)
PY=${ACES_PYTHON:-python3}
M=$S/raf-be12/dl/Models
U=$S/raf-be12/up
mkdir -p "$U"
up() {
  local src=$1 model=$2 n
  n=$(basename "$src" .png)
  [ -f "$U/$n.png" ] || "$PY" -I "$HERE/../../../tools/aircraftfu/convert/upscale.py" "$src" "$U/$n.png" "$model"
}
for t in be12_fuse be12_wings cockpit_1 cockpit_2 Lewis3; do up "$M/$t.png" ultramix-balanced-4x; done
for t in alt/alt asi/asi tach/tach compass/compass compass/compassdisc throttle/instruments magneto/earlyblimp; do
  up "$M/instruments/$t.png" upscayl-standard-4x
done
echo done
