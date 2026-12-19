"""Normal map jobs for the Sopwith Camel (normalgen.py --jobs)."""
import os

ACES_SOURCES = os.environ.get('ACES_SOURCES', os.path.expanduser('~/Coding/aces-sources'))
ACES_DATA = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..'))
S = ACES_SOURCES
O = S + '/camel-out'
U = S + '/camel/up'
N = S + '/camel/norm'

FABRIC = [(2, 0.0004, 1.0), (8, 0.0009, 0.5)]
MATERIAL = [(2, 0.0006, 1.0), (6, 0.0012, 0.6)]


def atlas(name, strength):
    # The liveries are painted planforms and profiles: their rib tapes, stitching and panel lines
    # are painted on, so they are the relief, kept to the texels faces use.
    return dict(diffuse='%s/%s.png' % (U, name), out='%s/%s_norm.png' % (N, name),
                objs=[O + '/camel.obj', O + '/propeller.obj'], material='aircraft/camel/' + name,
                detail_bands=FABRIC + [(16, 0.0015, 0.5)], detail_strength=strength)


def tiling(name, strength):
    return dict(diffuse='%s/%s.png' % (U, name), out='%s/%s_norm.png' % (N, name), objs=[],
                material='aircraft/camel/' + name, detail_bands=MATERIAL,
                detail_strength=strength, mask=False)


JOBS = {
    'camel_plan': atlas('camel_plan', 18.0),
    'camel_side': atlas('camel_side', 14.0),
    'camel_side_brown': atlas('camel_side_brown', 14.0),
    'leather': tiling('leather', 8.0),
    'wicker-small_a97617': tiling('wicker-small_a97617', 8.0),
    'woundstring': tiling('woundstring', 8.0),
    'wood1': tiling('wood1', 8.0),
    'bolt-m8': tiling('bolt-m8', 6.0),
    'cast': tiling('cast', 6.0),
    'brushed_alloy': tiling('brushed_alloy', 3.0),
    'brushed_brass2': tiling('brushed_brass2', 3.0),
}
