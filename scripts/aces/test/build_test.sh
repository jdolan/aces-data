#!/bin/bash
# build_test.sh [paint|roads]: test's map and its pk3, with the time of each step. Without `paint` it paints the grounds, charts and map from the painting as it is. With `roads`, the roads, the rails and the scenario are made as well. With `paint`, the painting is made anew first, and then those, from
# a dump of Cappy's layers (xcfio.py), the fields' roads are laid in it, and the roads, the rails and the scenario are made.
set -e
cd "${ROOT:-$(dirname "$0")/../../..}"
PY=${PY:-$HOME/Coding/quetoo/src/tools/.venv/bin/python3}
export PYTHONPATH=${TOOLS:-$HOME/Coding/quetoo-paint/src/tools}
T=$PWD/scripts/aces/test
ACE="$PY -W ignore tools/acemap/acemap.py src/aces/maps/test.xcf --tools $PYTHONPATH --work build/acemap-test --keep"
t() { s=$(date +%s); "$@"; echo "TIME $LABEL $(( $(date +%s) - s )) s"; }
mkdir -p build
if [ "$1" = paint ]; then
    LABEL=compose t $PY -W ignore $T/compose_test.py $HOME/Coding/aces-sources/test/work src/aces/maps/test.xcf | tail -1
    LABEL=scenario t $PY $T/gen_scenario.py $PWD
    LABEL=map-for-the-fields t $ACE --steps images,map 2>&1 | { grep -a rror || true; }
    LABEL=fields-roads t $PY -W ignore -m terrainfu aerodromes src/aces/maps/test.xcf src/aces/maps/test.xcf --size 4056 --z-range 0 800 --aerodromes target/aces/scenarios/test/_aerodromes.ent --preset picardy --village-spur 300 --map build/aces/maps/test.map --buildings target/aces/models/mapobjects/buildings/buildings.json --keep-off target/aces/scenarios/test/_guns.ent target/aces/scenarios/test/_nests.ent 2>&1 | tail -3 | cut -c1-200
fi
if [ "$1" = paint ] || [ "$1" = roads ]; then
    LABEL=scenario t $PY $T/gen_scenario.py $PWD
    LABEL=images t $ACE --steps images 2>&1 | { grep -a rror || true; }
    LABEL=railnet t $PY -W ignore -m terrainfu railnet test --points scripts/aces/vehicles/test-rails.json --images build/acemap-test --size 4056 --z-range 0 800 --aerodromes target/aces/scenarios/test/_aerodromes.ent --keep-off target/aces/scenarios/test/_guns.ent target/aces/scenarios/test/_nests.ent --village-spur 300 --drawn build/acemap-test/test-rails.png --ent target/aces/scenarios/test/_rails.ent 2>&1 | tail -1
    LABEL=map t $ACE --steps map 2>&1 | { grep -a rror || true; }
    LABEL=roadnet t $PY -W ignore -m terrainfu roadnet build/acemap-test/test-terrain.png target/aces/scenarios/test/_roads.ent --hubs scripts/aces/vehicles/test.json --size 4056 --heights build/acemap-test/test-heightmap.png --z-range 0 800 --map build/aces/maps/test.map --buildings target/aces/models/mapobjects/buildings/buildings.json --road-width 6 8 --road-main-over 0 --main-roads build/acemap-test/test-houses.png --bridges build/acemap-test/test-bridges.json 2>&1 | tail -1
    LABEL=scenario-with-vehicles t $PY $T/gen_scenario.py $PWD
fi
LABEL=acemap t $ACE 2>&1 | { grep -a "took\|rror" || true; } | cut -c1-120
cp target/aces/charts/test/terrain.png target/aces/charts/test/vegetation.png   # no border, so no treeline: the trees grow where the terrain map is green
LABEL=pk3 t make target/aces/map-test.pk3 2>&1 | tail -2
