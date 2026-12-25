#!/usr/bin/env python3
"""Runs finishes.py on a copy of the Bristol Scout's folder, so that the model's parts can be laid afresh while a
build waits in the queue and reads the real folder.

finishes.py moves faces by the source's texels, so it works only on parts that still wear the skins: the copy must
hold the OBJs as they were before any move (commit 08c40344's). Then each file that differs is moved into the real
folder with mv, one at a time:

    D=target/aces/models/aircraft/bristol-scout; T=<a scratch folder>
    for f in $(git ls-tree --name-only 08c40344 $D/ | grep '\\.obj$'); do git show 08c40344:$f > $T/$(basename $f); done
    python3 -I -B scripts/aces/aircraft/bristol-scout/oncopy.py $T
    for f in $T/*; do b=$(basename $f); cmp -s $f $D/$b || { cp $f $D/.$b.tmp && mv $D/.$b.tmp $D/$b; }; done
"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', '..'))
spec = importlib.util.spec_from_file_location('finishes', os.path.join(HERE, 'finishes.py'))
finishes = importlib.util.module_from_spec(spec)
spec.loader.exec_module(finishes)
finishes.FOLDER = finishes.painters.FOLDER = os.path.abspath(sys.argv[1])
finishes.main()
