#!/bin/bash
# Upscales the Albatros D.III's textures, 4x by Upscayl and capped at 2048 px (upscale.py), into
# $ACES_SOURCES/albatros-d3/up: the skins and every livery's by ultramix-balanced-4x, which keeps the
# paint's grain, and the instruments by upscayl-standard-4x, which keeps their lettering crisp. An
# upscale that is there already is kept.
set -euo pipefail
S=${ACES_SOURCES:-$HOME/Coding/aces-sources}
HERE=$(cd "$(dirname "$0")/.." && pwd)
PY=${ACES_PYTHON:-python3}
M=$S/albatros-d3/dl/Models
U=$S/albatros-d3/up
mkdir -p "$U"
up() {
  local src=$1 model=$2 n
  n=$(basename "$src" .png)
  [ -f "$U/$n.png" ] || "$PY" -I "$HERE/../../../tools/aircraftfu/convert/upscale.py" "$src" "$U/$n.png" "$model"
}
for t in fuse wings1 int-wood leather spandau; do up "$M/$t.png" ultramix-balanced-4x; done
for t in basefuses basewings basefuses2 basewings2 Jasta5F Jasta5W mvrfuses mvrwings vossfuses vosswings; do
  up "$M/Liveries/$t.png" ultramix-balanced-4x
done
up "$M/instruments.png" upscayl-standard-4x
echo done
