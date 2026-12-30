#!/bin/bash
# Upscales the Albatros D.I's textures, 4x by Upscayl and capped at 2048 px (upscale.py), into
# $ACES_SOURCES/albatros-d1/up: the skins and every livery's by ultramix-balanced-4x, which keeps the
# paint's grain. An upscale that is there already is kept. Liveries/Jasta4F.tga and Jasta4W.tga, which no
# Jasta-N.xml names, are another layout, and are left out.
set -euo pipefail
S=${ACES_SOURCES:-$HOME/Coding/aces-sources}
HERE=$(cd "$(dirname "$0")/.." && pwd)
PY=${ACES_PYTHON:-python3}
M=$S/albatros-d1/dl/Models
U=$S/albatros-d1/up
mkdir -p "$U"
up() {
  local src=$1 model=$2 n
  n=$(basename "${src%.*}")
  [ -f "$U/$n.png" ] || "$PY" -I "$HERE/../../../tools/aircraftfu/convert/upscale.py" "$src" "$U/$n.png" "$model"
}
for t in albd2_F albd2_W albintwalls spandau wood2; do up "$M/$t.png" ultramix-balanced-4x; done
for t in 460-16 910-16 1773-16 1782-16; do
  up "$M/Liveries/${t}F.png" ultramix-balanced-4x
  up "$M/Liveries/${t}W.png" ultramix-balanced-4x
done
echo done
