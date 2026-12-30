"""Normal and specular maps for each sheet, by matfu (quetoo's src/tools/matfu.py), imported, not copied. A sheet the original brought maps for
uses them through matfu's to_engine_normal (the settings say which green convention; ours is DirectX, +Y down the image), else the maps come
from the diffuse by the one gentle preset beside the tool, with tiling off: an aircraft's sheet does not tile. Glass, the palette and the very
small sheets get none."""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
PRESET = os.path.join(HERE, '..', 'aircraft-preset.json')


def _matfu():
    tools = os.environ.get('MATFU_DIR') or os.path.expanduser('~/Coding/quetoo/src/tools')
    sys.path.insert(0, tools)
    import inspect
    import matfu
    if 'tiling' not in inspect.signature(matfu.normals_from_diffuse).parameters:
        raise SystemExit('aircraftfu: %s has no `tiling` option in matfu: use the branch that has it (MATFU_DIR)' % matfu.__file__)
    return matfu


def make(out, notes):
    """Writes <base>_norm.png and <base>_spec.jpg beside each <base>.png, and the two lines of its .mat. -> the bases made."""
    import numpy as np
    from PIL import Image
    m = _matfu()
    preset = json.load(open(PRESET))
    params = dict(preset['params'])
    params['tiling'] = False
    made = []
    for f in sorted(os.listdir(out)):
        base, ext = os.path.splitext(f)
        if ext != '.png' or base.endswith(('_norm', '_spec', '_glass')) or base == 'palette' or not os.path.exists(os.path.join(out, base + '.mat')):
            continue
        image = Image.open(os.path.join(out, f))
        if min(image.size) < 64:
            continue
        mat = open(os.path.join(out, base + '.mat')).read()
        if 'normalmap' in mat:
            continue
        rgb = np.asarray(image.convert('RGB'))
        normals, height = m.normals_from_diffuse(rgb, strength=params['normal_strength'], cutoff=params['n_freq_cutoff'],
                                                 low_gain=params['n_freq_low_gain'], high_gain=params['n_freq_high_gain'], tiling=False)
        height = m.apply_height_filters(height, params, as_heightmap=True)
        m._save_normal_rgba(__import__('pathlib').Path(out, base + '_norm.png'), normals, height, False)
        m._save_spec_jpg(__import__('pathlib').Path(out, base + '_spec.jpg'), m.process_spec(rgb, height, params))
        sheet = re.search(r'diffusemap\s+(\S+)', mat).group(1)
        mat = mat.rstrip().rstrip('}') + '\tnormalmap %s_norm\n\tspecularmap %s_spec\n}\n' % (sheet, sheet)
        open(os.path.join(out, base + '.mat'), 'w').write(mat)
        made.append(base)
    notes.append('maps by matfu (tiling off, the gentle preset) for: %s' % ', '.join(made))
    return made
