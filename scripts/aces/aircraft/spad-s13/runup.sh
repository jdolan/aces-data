#!/bin/bash
# Upscales the SPAD XIII's textures with both candidate models, 4x, capped at 4096 px.
S=${ACES_SOURCES:-$HOME/Coding/aces-sources}
HERE=$(cd "$(dirname "$0")/.." && pwd)
PY=${ACES_PYTHON:-python3}
X="$S/spad13/x/SPAD XIII"
U=$S/spad13/up
mkdir -p "$U"
for m in ultrasharp-4x remacri-4x; do
  for t in "objects/FUSO" "objects/STAB" "objects/elica" "objects/DENTRO" "cockpit_inn" "cockpit/-PANELS-/panel" "objects/ALI"; do
    n=$(basename "$t")
    [ -f "$U/${n}_$m.png" ] || "$PY" -I "$HERE/../../../tools/aircraftfu/convert/upscale.py" --size 4096 "$X/$t.png" "$U/${n}_$m.png" $m
  done
done
echo done
