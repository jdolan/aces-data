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


def from_source(out, base, diffuse, normal, metal_rough, notes, factors=(0.0, 0.5)):
    """The maps of a source that brought its own (glTF's PBR): the normal map with its green flipped by matfu's to_engine_normal (glTF's is OpenGL, ours is
    DirectX), a height from the colour in its alpha, and a specular from the roughness (green) and the metalness (blue): reflectance in its rgb, gloss
    in its alpha. `factors` are the glTF's (metallicFactor, roughnessFactor). A missing map is made from the colour, as for any sheet."""
    import numpy as np
    from PIL import Image
    from pathlib import Path
    m = _matfu()
    preset = json.load(open(PRESET))['params']
    rgb = np.asarray(diffuse.convert('RGB'))
    gen_n, height = m.normals_from_diffuse(rgb, strength=preset['normal_strength'], cutoff=preset['n_freq_cutoff'], low_gain=preset['n_freq_low_gain'],
                                           high_gain=preset['n_freq_high_gain'], tiling=False)
    height = m.apply_height_filters(height, preset, as_heightmap=True)
    if normal is not None:
        raw = np.asarray(normal.convert('RGB').resize(diffuse.size, Image.BILINEAR))
        raw = m.to_engine_normal(raw, source_is_directx=False)
        m._save_normal_rgba(Path(out, base + '_norm.png'), np.ascontiguousarray(raw), height, False)
    else:
        m._save_normal_rgba(Path(out, base + '_norm.png'), gen_n, height, False)
        notes.append('%s: no normal map in the source: made from the colour' % base)
    # the specularmap: rgb the reflectance at normal incidence, sRGB-encoded (0.04 linear for a dielectric, toward the base
    # colour, linear, as the metalness goes to 1), alpha the gloss, 1 - roughness; the glTF's factors scale its texture
    base_linear = (rgb.astype(np.float32) / 255.0) ** 2.2
    if metal_rough is not None:
        mr = np.asarray(metal_rough.convert('RGB').resize(diffuse.size, Image.BILINEAR)).astype(np.float32) / 255.0
        rough, metal = mr[:, :, 1] * factors[1], mr[:, :, 2] * factors[0]
        notes.append('%s: specular from the source\'s roughness and metalness' % base)
    else:
        rough = np.full(rgb.shape[:2], factors[1] if factors[1] is not None else 0.5, np.float32)
        metal = np.full(rgb.shape[:2], factors[0] if factors[0] is not None else 0.0, np.float32)
        notes.append('%s: no metallicRoughnessTexture in the source: the specular is made from its factors' % base)
    metal = np.clip(metal, 0, 1)[..., None]
    linear = 0.04 * (1 - metal) + base_linear * metal
    gloss = np.clip(1.0 - rough, 0, 1)
    spec = np.dstack([np.clip(linear, 0, 1) ** (1 / 2.2) * 255, gloss * 255])
    Image.fromarray(np.round(spec).astype(np.uint8), 'RGBA').save(os.path.join(out, base + '_spec.png'), optimize=True)
    notes.append('%s: normal map from the source (green flipped to DirectX), specular from its roughness and metalness' % base)
