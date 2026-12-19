#!/bin/bash
# Converts every building from its downloaded source into build/buildings/<name>/ (ACES_OUT to change).
# Usage: build_all.sh [name...]
set -eu
HERE=$(cd "$(dirname "$0")" && pwd)
Q=$(cd "$HERE/../../.." && pwd)                        # this aces-data checkout
B=${ACES_SOURCES:-$HOME/Coding/aces-sources}/buildings   # the downloaded sources: x/, conv/, dl/
cd "$B"
PY="${ACES_PYTHON:-python3} -I $HERE"                  # needs pillow and numpy
# Each building is written to $O/<name>, in build/ and not over target/aces/models/mapobjects/buildings,
# whose seasonal skins and later changes a rebuild would not carry. ACES_OUT moves it.
O=${ACES_OUT:-$Q/build/buildings}
SUM=$O.summaries
mkdir -p "$O" "$SUM"

want() { [ $# -eq 0 ] || [ -z "${ONLY:-}" ] || [[ " $ONLY " == *" $1 "* ]]; }
ONLY="${*:-}"

run() {
  local name=$1; shift
  if [ -n "$ONLY" ] && [[ " $ONLY " != *" $name "* ]]; then return; fi
  rm -rf "$O/$name"
  $PY/convert.py "$@" --name $name --out "$O/$name" > "$SUM/$name.log"
  tail -1 "$SUM/$name.log" > "$SUM/$name.json"
  echo "$name: $(cat "$SUM/$name.json")"
}

# the big houses and ruins, 10 m or more long or high, keep 1024 px of their sources; the rest take convert.py's 512
run townhouse x/ordinary/house.obj --yaw -90 --scale 4 --max-tex 1024 \
  --mat '.*=skin:x/ordinary/texture2.png' --header 'house.obj from house_0.zip, with texture2.png'

run stonehouse conv/knik-house3/house.obj --yaw 90 --scale 1.2 --opaque --max-tex 1024 \
  --mat '.*=skin:x/knik-house3/House/house_low_poly_color.png' --header 'house.fbx from House_3.zip'

run slatehouse conv/knik-house3b/house3.obj --yaw 90 --scale 0.0085 --opaque --max-tex 1024 \
  --mat '.*=skin:x/knik-house3b/House 3/Hause3_Color.png' --header 'house3.fbx from House 3_0.zip'

run ruin_stonehouse conv/knik-broken/house_broken.obj --yaw 90 --scale 0.01 --opaque --max-tex 1024 \
  --mat '.*=skin:x/knik-broken/House low broken/Color.png' --header 'house_broken.fbx from House low broken.7z'

run timberhouse x/psxhouse/psx_medieval_house/medieval_house.obj --yaw -90 --scale 1 \
  --mat '.*=skin:x/psxhouse/psx_medieval_house/houseTexture.png' --header 'medieval_house.obj from psx_medieval_house.zip'

run timberhouse2 x/creature-house/MedievalHouse/House.obj --yaw -90 --scale 1 --opaque \
  --mat '.*=skin:x/creature-house/MedievalHouse/houseTexture.png' --header 'House.obj from medievalhouse_0.zip'

run cottage x/smalloldhouse/House.obj --yaw 180 --scale 1 --max-tex 1024 \
  --mat '.*=skin:x/smalloldhouse/tex/house_tex.png' --header 'House.obj from House.zip'

run thatchcottage conv/spiral-shack/small_shack.obj --yaw -90 --scale 1.1 --opaque --max-tex 512 \
  --mat 'shack_main_tex=walls:x/spiral-shack/shack_main_diff.png' \
  --mat 'shack_details_tex=details:x/spiral-shack/shack_details_diff.png:512' \
  --header 'small_shack.FBX from Old_Medieval_Shack_House_.7z'

run shed conv/systemg6/packptv.obj --up z --keep 'house_wood$' --yaw -90 --scale 0.5 --max-tex 512 \
  --mat '.*=skin:x/systemg6/medieval_buildings_pack/textures/tex_house_wood.png' \
  --header 'house_wood from medieval_buildings_pack.blend'

run chapel conv/yd-church/Church2.obj --up z --drop-mat grass --yaw -90 --scale 2.4 --opaque --ground -0.99 \
  --uv-set 'bell=0.684,0.121' --uv-set 'metalbar=0.586,0.316' --fix-transparent 'church=conv/yd-church/tex/church_img0.png:stone:2.4' \
  --mat '(church|bell|metalbar)=skin:conv/yd-church/tex/church_img0.png' \
  --mat 'stone=stone:conv/yd-church/tex/stone_crop.png:512' \
  --header 'Church2.blend, the textures packed in it'

run postmill conv/molen/standardmolen.obj --up z --yaw -90 --scale 1.7 \
  --mat '.*=skin:x/molen/standardmolen& 0256.tga' --header 'standardmolen.blend from standardmolen.tar.gz'

run dovecote conv/dovecote/dovecote.obj --up z --drop-mat '^Material$' --yaw -90 --scale 1 \
  --mat 'dovecote=skin:x/dovecote/dovecote/dovecote_Color.png' --header 'dovecote.blend from dovecote_0.zip'

run ruin_farmhouse conv/ruined-farmhouse/ruined_farmhouse.obj --up z --drop-mat 'Material.001' --yaw 0 --scale 1.3 --opaque --max-tex 512 \
  --mat 'Material=skin:x/ruined-farmhouse/ruined_farmhouse/ruined_farmhouseColor.png' \
  --header 'ruined_farmhouse.blend from ruined_farmhouse.7z'

run ruin_longhouse conv/ruin-house8/ruin_house8.obj --up z --yaw 90 --scale 0.42 --max-tex 1024 \
  --mat '.*=skin:x/ruin-house8/ruin_house8/texture.png' --header 'ruin_house8.blend from ruin_house8.tar.bz2'

# four houses of houses_all.blend, side by side along x, sharing one texture
i=0
for range in -183,-84 -82,-18 -13,53 58,122; do
  i=$((i + 1))
  share=""; [ $i -gt 1 ] && share="--share woodhouse1"
  run woodhouse$i conv/sandsound/houses_all.obj --up z --keep-x=$range --yaw -90 --scale 0.11 --opaque --max-tex 1024 $share \
    --mat '.*=skin:dl/sandsound-tex/house_1_v2.png' --header "house $i of houses_all.blend, with house_1_v2.png"
done
