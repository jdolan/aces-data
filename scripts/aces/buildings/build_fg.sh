#!/bin/bash
# Converts FlightGear's farm models, already run through ac2obj into raw/<src>/, to Quetoo buildings in build/buildings/<name>/.
# Usage: build_fg.sh [name...]     YAW_<name> turns a building about z, in degrees
# The skins that ship for farmhouse1 to farmhouse4 and the church are not these, FlightGear's own of
# 64 x 32 and 64 x 64 texels, but fgskins.py's, painted from CC0 photographs: copy only their .obj.
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
Q=$(cd "$HERE/../../.." && pwd)                        # this aces-data checkout
cd "${ACES_SOURCES:-$HOME/Coding/aces-sources}/buildings"   # raw/ is here
PY="${ACES_PYTHON:-python3} -I $HERE"                  # needs pillow and numpy
O=${ACES_OUT:-$Q/build/buildings}
SUM=$O.summaries
mkdir -p "$O" "$SUM"
ONLY="${*:-}"
# the face with the door, turned to +X
yaw() { case $1 in farmhouse1|farmhouse4|farmhouse4_stone|thatchfarm|logshed) echo 180;; farmhouse2|farmhouse3) echo -90;; *) echo 0;; esac; }
# run NAME SRC HEADER MAT...   each MAT is SOURCE-MATERIAL-REGEX=NAME:IMAGE
run() {
  local name=$1 src=$2 header=$3; shift 3
  if [ -n "$ONLY" ] && [[ " $ONLY " != *" $name "* ]]; then return; fi
  local mats=() m
  for m in "$@"; do mats+=(--mat "$m"); done
  rm -rf "$O/$name"
  $PY/convert.py raw/$src/$src.obj --yaw $(yaw $name) --name $name --out "$O/$name" --up y --opaque \
    --header "$header" "${mats[@]}" > "$SUM/$name.log"
  tail -1 "$SUM/$name.log" > "$SUM/$name.json"
  echo "$name: $(cut -c1-160 "$SUM/$name.json")"
}
RT=red-farmroof-tiles
run farmhouse1 farmhouse1 'farmhouse1.ac' \
  ".*/farmhouse1_acacac=walls:raw/farmhouse1/farmhouse1_acacac.png" ".*/$RT=roof:raw/farmhouse1/$RT.png"
run farmhouse2 farmhouse2 'farmhouse2.ac' \
  ".*/farmhouse2_acacac=walls:raw/farmhouse2/farmhouse2_acacac.png" \
  ".*/farmhouse3_acacac=walls2:raw/farmhouse2/farmhouse3_acacac.png" \
  ".*/${RT}_444444=roof:red-farmroof-tiles.png"
run farmhouse3 farmhouse3 'farmhouse3.ac' \
  ".*/farmhouse2=walls:raw/farmhouse3/farmhouse2.png" \
  ".*/farmhouse2_444444=walls:raw/farmhouse3/farmhouse2.png" \
  ".*/black-farmroof-tiles_444444=roof:black-farmroof-tiles.png" \
  ".*/palette=palette:raw/farmhouse3/palette.png"
run farmhouse4 farmhouse4 'farmhouse4.ac' \
  ".*/farmhouse1_acacac=walls:raw/farmhouse4/farmhouse1_acacac.png" ".*/$RT=roof:raw/farmhouse4/$RT.png"
run farmhouse4_stone farmhouse4-white 'farmhouse4-white.ac' \
  ".*/farmhouse1-white_acacac=walls:raw/farmhouse4-white/farmhouse1-white_acacac.png" ".*/$RT=roof:raw/farmhouse4-white/$RT.png"
run thatchfarm thatchfarm 'the farmhouse of traditional-farm.ac' \
  ".*/farmhouse4_acacac=walls:raw/thatchfarm/farmhouse4_acacac.png" ".*/hay=roof:raw/thatchfarm/hay.png"
run farmshed small-shed 'small-shed.ac' \
  ".*/farmhouse1=walls:raw/small-shed/farmhouse1.png" ".*/$RT=roof:raw/small-shed/$RT.png"
run logshed brick-shed 'brick-shed.ac' \
  ".*/farmhouse1=walls:raw/brick-shed/farmhouse1.png" ".*/$RT=roof:raw/brick-shed/$RT.png" ".*/hay=logs:raw/brick-shed/hay.png"
run church big-church 'big-church.ac' \
  ".*/big-church=skin:raw/big-church/big-church.png"
