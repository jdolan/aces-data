#!/bin/bash
# Upscales the Albatros C.III's textures, 4x by Upscayl and capped at 2048 px (upscale.py), into
# $ACES_SOURCES/albatros-c3/up: the skins and the second livery by ultramix-balanced-4x, which keeps the paint's
# grain, and the engine's, the machine guns' and the interior's by the same. An upscale that is there already is
# kept. Liveries/cvii_*.tga, which no livery xml names, are the C.VII's, and are left out.
set -euo pipefail
S=${ACES_SOURCES:-$HOME/Coding/aces-sources}
HERE=$(cd "$(dirname "$0")/.." && pwd)
PY=${ACES_PYTHON:-python3}
M=$S/albatros-c3/dl/Models
U=$S/albatros-c3/up
mkdir -p "$U"
up() {
  local src=$1 model=$2 n
  n=$(basename "${src%.*}")
  [ -f "$U/$n.png" ] || "$PY" -I "$HERE/../../../tools/aircraftfu/convert/upscale.py" "$src" "$U/$n.png" "$model"
}
for t in albatros_ciii_F albatros_ciii_w wood2 Mercedes160 Parabellum spandau; do up "$M/$t.png" ultramix-balanced-4x; done
up "$M/Liveries/ciii1359-16F.png" ultramix-balanced-4x
up "$M/Liveries/ciii1359-16W.png" ultramix-balanced-4x
# the painted ailerons' inboard ends, painted out
"$PY" -I "$HERE/albatros-c3/paint_out.py"
echo done
