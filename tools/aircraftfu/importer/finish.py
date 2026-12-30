"""The last steps of an import: the ambient-occlusion bake (acocclusion.py), the livery templates (template.py) from the baked, unthinned set, and
the thinning (acthin.py, which deletes the triangles nobody sees). The finished aircraft's scripts take their data from the checkout they sit in,
so they run from a stage: a copy of scripts/aces and tools/aircraftfu/convert and a models folder in which the aircraft is a link to the import's own folder. Each step is
timed. -> (notes, failed): lines for the report."""
import os, shutil, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..'))


def run(out, name, python, steps=('bake', 'template', 'thin')):
    notes, failed = [], []
    quetoo = os.environ.get('QUETOO') or os.path.join(os.path.dirname(ROOT), 'quetoo')
    stage = out.rstrip('/') + '.stage'
    shutil.rmtree(stage, ignore_errors=True)
    os.makedirs(os.path.join(stage, 'target', 'aces', 'models', 'aircraft'))
    os.makedirs(os.path.join(stage, 'target', 'aces', 'docs'))
    open(os.path.join(stage, 'target', 'aces', 'docs', 'models-%s.txt' % name), 'w').close()     # acwheels.py adds a note to it: the stage's, thrown away
    shutil.copytree(os.path.join(ROOT, 'scripts', 'aces'), os.path.join(stage, 'scripts', 'aces'),
                    ignore=shutil.ignore_patterns('aircraft', '__pycache__'))
    shutil.copytree(os.path.join(ROOT, 'tools', 'aircraftfu', 'convert'), os.path.join(stage, 'tools', 'aircraftfu', 'convert'),
                    ignore=shutil.ignore_patterns('__pycache__'))                   # the engines take their data from the checkout they sit in
    os.symlink(out, os.path.join(stage, 'target', 'aces', 'models', 'aircraft', name))
    for link in ('engines',):
        os.symlink(os.path.join(ROOT, 'target', 'aces', link), os.path.join(stage, 'target', 'aces', link))
    env = dict(os.environ, QUETOO=quetoo)
    def go(step, cmd):
        t = time.time()
        r = subprocess.run(cmd, cwd=stage, env=env, capture_output=True, text=True)
        took = time.time() - t
        if r.returncode:
            failed.append('%s failed after %.0f s: %s' % (step, took, (r.stderr.strip().splitlines() or ['no message'])[-1][:200]))
            return False
        notes.append('%s: %.0f s' % (step, took))
        return True
    if 'wheels' in steps:
        go('wheels lifted out of the airframe (acwheels.py)', [python, '-I', '-B', 'tools/aircraftfu/convert/acwheels.py', os.path.join(stage, 'work'), name])
    if 'bake' in steps:
        go('bake (ambient occlusion)', [python, '-I', '-B', 'tools/aircraftfu/convert/acocclusion.py', name])
    if 'template' in steps:
        tdir = os.path.join(out, 'templates')
        go('livery templates', [python, '-I', os.path.join(ROOT, 'tools', 'aircraftfu', 'template.py'), name, '--aircraft', out, '--out', tdir])
    if 'thin' in steps:
        before = None
        go('thinning (hidden GL window, deletes triangles that are never seen)', [python, '-I', '-B', 'tools/aircraftfu/convert/acthin.py', name])
    shutil.rmtree(stage, ignore_errors=True)
    return notes, failed
