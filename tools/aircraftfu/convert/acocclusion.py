#!/usr/bin/env python3
"""
acocclusion.py - bake the ambient occlusion of aces's still models into their vertices, by quetoo's aofu

Usage:
    acocclusion.py AIRCRAFT|DIRECTORY|MODEL.obj [...]
    acocclusion.py --all

An aircraft, by its name or its model's directory, is baked whole, as its aircraft.json has it:
  - the airframe and its parts together, which cast on each other;
  - each propeller's hub, which holds what spins but the blades (a rotary's cylinders among it), where it turns,
    under the airframe, on which it casts nothing. The blades are neither baked nor cast, or they'd print
    themselves on the nose;
  - each gunner's weapon and post alone: they're in axes of their own, at 64 units a metre.
Any other OBJ is baked alone. --all leaves out the card trees and the grass (mapobjects/trees and grass): a card
has vertices at its corners alone, out in the open, so there is nothing to shade.

An aircraft with a `daylight.py` among its scripts (aircraft/<name>/) has it run on its airframe after the bake: the
Staaken's cabin, which is a closed box to the bake and a room glazed all round to its pilots.

Bake what ships, and last: whatever writes an OBJ again (a conversion, acparts.py, acwheels.py, acweapon.py...)
drops its greys. A model baked again is baked afresh, but one that acthin.py has thinned, which is left as it is:
it was baked with the faces that nobody sees in place, and acthin.py carried its greys (see there).

Needs numpy and Pillow, and quetoo beside this checkout, or at $QUETOO, for src/tools/aofu.py. --all bakes five
at a time, niced.
"""
import glob
import os
import subprocess
import sys
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
SCRIPTS = os.path.join(DATA, 'scripts', 'aces')
MODELS = os.path.join(DATA, 'target', 'aces', 'models')
QUETOO = os.environ.get('QUETOO') or os.path.join(os.path.dirname(DATA), 'quetoo')
sys.path[:0] = [HERE, SCRIPTS, os.path.join(QUETOO, 'src', 'tools')]

# a thread to each process, so that five at a time take five cores
os.environ.setdefault('VECLIB_MAXIMUM_THREADS', '1')

import acjson  # noqa: E402
import aofu  # noqa: E402
from acthin import THINNED  # noqa: E402

AT_ONCE = 5


def bake(models, others=()):
    """Bakes the models, which cast on each other, as the others do on them, and writes them. One that is thinned
    casts, and is left as it is."""
    fresh = [m for m in models if THINNED not in m.lines]
    for model in models:
        if model not in fresh:
            print('%s: thinned, and left as it was baked' % os.path.relpath(model.path, DATA), flush=True)
    if not fresh:
        return
    for model, light in zip(fresh, aofu.bake(fresh, [*(m for m in models if m not in fresh), *others])):
        model.write(model.path, light)
        print('%s: %d vertexes, %.0f%% lit' % (os.path.relpath(model.path, DATA), len(light), 100 * light.mean()),
              flush=True)


def aircraft(directory):
    """Bakes an aircraft, whole, from its model's directory."""
    data, _ = acjson.load(acjson.aircraft_json(directory))

    def model(name):
        return aofu.Model(os.path.join(directory, name))

    airframe = [model(os.path.basename(directory) + '.obj')]
    airframe += [model(m) for m in acjson.models(acjson.flatten(data.get('parts') or []))]
    bake(airframe)
    # an aircraft's own light for what is within it: the Staaken's cabin, a room glazed all round
    own = os.path.join(SCRIPTS, 'aircraft', os.path.basename(directory), 'daylight.py')
    if os.path.exists(own) and THINNED not in airframe[0].lines:
        subprocess.run([sys.executable, '-I', own, str(airframe[0].path)], check=True)

    for propeller in data['propellers']:
        name = propeller['model'] + '-hub.obj'
        if os.path.exists(os.path.join(directory, name)):
            hub = model(name)
            forward, left, up = propeller['hub']
            hub.move((forward, up, left))  # an OBJ's axes
            bake([hub], airframe)

    for held in sorted({m[k] for m in data.get('mounts') or [] for k in ('weapon', 'post') if m.get(k)}):
        bake([model(held)])


def one(target):
    """Bakes an aircraft's directory, or a model alone."""
    if os.path.isdir(target):
        aircraft(target)
    else:
        bake([aofu.Model(target)])


def every():
    """Every aircraft, and every other still model."""
    airframes = os.path.join(MODELS, 'aircraft')
    cards = tuple(os.path.join(MODELS, 'mapobjects', d) + os.sep for d in ('trees', 'grass'))
    others = glob.glob(os.path.join(MODELS, '**', '*.obj'), recursive=True)
    return [os.path.join(airframes, n) for n in acjson.model_names([])] + \
        sorted(p for p in others if not p.startswith((airframes + os.sep, *cards)))


def main():
    args = sys.argv[1:]
    if not args:
        sys.exit(__doc__)
    if args == ['--all']:
        targets = every()
    else:
        targets = []
        for arg in args:
            if os.path.exists(arg) and (arg.endswith('.obj') or os.path.exists(acjson.aircraft_json(arg))):
                targets.append(os.path.abspath(arg))
            else:
                targets += [os.path.join(MODELS, 'aircraft', n) for n in acjson.model_names([arg])]
    if len(targets) == 1:
        one(targets[0])
    else:
        with Pool(AT_ONCE, initializer=os.nice, initargs=(19,)) as pool:
            pool.map(one, targets, chunksize=1)


if __name__ == '__main__':
    main()
