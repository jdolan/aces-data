#!/bin/bash
# Upscales the Siemens-Schuckert D.IV's textures with both candidate models, 4x, capped at 2048 px.
S=${ACES_SOURCES:-$HOME/Coding/aces-sources}
HERE=$(cd "$(dirname "$0")/.." && pwd)
PY=${ACES_PYTHON:-python3}
X="$S/siemens-schuckert-d4/x/Siemens Schuckert D-IV to upload/objects"
U=$S/siemens-schuckert-d4/up
UP="$HERE/../../../tools/aircraftfu/convert/upscale.py --size 2048"            # unquoted where it is used, so that the size is a word of its own
mkdir -p $U
for m in remacri-4x ultrasharp-4x; do
  for t in fuselage_paint.png voilure_paint.png moteur_paint.png spandau_paint.jpg; do
    n=${t%.*}
    [ -f "$U/${n}_$m.png" ] || $PY -I $UP "$X/$t" "$U/${n}_$m.png" $m
  done
done
echo done
