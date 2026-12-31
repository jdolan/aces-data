# test

A tiny map with one of everything, never shipped, to try a change on in a minute: 4056 units square, a piece of Cappy's valley with its relief cut to 0.4, a front down the middle,
a river across it with a fork, a lake and a pond, two fields, two villages, a viaduct, a short railway and bridges.

    bash scripts/aces/test/build_test.sh      # compose the painting and the scenario, lay the fields' roads, the rails and roads
    acemap src/aces/maps/test.xcf --pixels 2048 --steps images,map,terrain-chart,grass,chart,teams,ground-spring,ground-summer,ground-autumn,ground-winter
    make target/aces/map-test.pk3

`compose_test.py` makes `src/aces/maps/test.xcf` from Cappy's file (it reads a dump of Cappy's layers made with `xcfio.py`), and `gen_scenario.py` writes
`target/aces/scenarios/test/`. Its built files are ignored by git.
