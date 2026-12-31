#!/bin/bash
# build_test.sh [STEPS]: test's painting from Cappy's, its scenario's parts, the aerodromes' roads, the rails and roads, and the map. Times of each step are printed.
set -e
cd ~/Coding/aces-data-test
PY=$HOME/Coding/quetoo/src/tools/.venv/bin/python3
export PYTHONPATH=$HOME/Coding/quetoo-paint/src/tools
T=$HOME/Coding/aces-sources/tools/maps/test
t() { s=$(date +%s); "$@"; echo "TIME $LABEL $(( $(date +%s) - s )) s"; }
LABEL=compose t $PY -W ignore $T/compose_test.py $HOME/Coding/aces-sources/test/work src/aces/maps/test.xcf | tail -2
LABEL=scenario t $PY $T/gen_scenario.py $PWD
LABEL=map-for-aerodromes t $PY -W ignore tools/acemap/acemap.py src/aces/maps/test.xcf --tools $PYTHONPATH --pixels 2048 --work build/acemap-test --keep --steps images,map 2>&1 | grep -a "took\|rror" | cut -c1-150
LABEL=aerodromes-roads t $PY -W ignore -m terrainfu aerodromes src/aces/maps/test.xcf src/aces/maps/test.xcf --size 4056 --z-range 0 800 --aerodromes target/aces/scenarios/test/_aerodromes.ent --preset picardy --village-spur 300 --map build/aces/maps/test.map --buildings target/aces/models/mapobjects/buildings/buildings.json --keep-off target/aces/scenarios/test/_guns.ent target/aces/scenarios/test/_nests.ent 2>&1 | tail -4 | cut -c1-200
