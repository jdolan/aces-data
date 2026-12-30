#!/bin/bash
# Upscales the Bristol Scout's textures, 4x by Upscayl and capped at 2048 px (upscale.py), into
# $ACES_SOURCES/bristol-scout/up: the skins, the cockpit, the engine and the guns by
# ultramix-balanced-4x, which keeps the paint's grain, and the instruments' faces by
# upscayl-standard-4x, which keeps their lettering crisp. The late livery's skins are 2048 px as
# they come, and are not upscaled. An upscale that is there already is kept.
set -euo pipefail
S=${ACES_SOURCES:-$HOME/Coding/aces-sources}
HERE=$(cd "$(dirname "$0")/.." && pwd)
PY=${ACES_PYTHON:-python3}
M=$S/bristol-scout/dl/Bristol-Scout/Models
U=$S/bristol-scout/up
mkdir -p "$U"
up() {
  local src=$1 model=$2 n
  n=$(basename "$src" .png)
  [ -f "$U/$n.png" ] || "$PY" -I "$HERE/../../../tools/aircraftfu/convert/upscale.py" "$src" "$U/$n.png" "$model"
}
for t in Bristol1 Bristol2 BScoutCp Lewis3 Lerhone-9C Canvas cockpitMisc; do up "$M/$t.png" ultramix-balanced-4x; done
for t in alt/alt asi/asi tach/tach compass/compass compass/compassdisc fuelvalve/instruments; do
  up "$M/instruments/$t.png" upscayl-standard-4x
done
echo done
