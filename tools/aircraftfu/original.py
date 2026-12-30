"""original.py NAME [PATH]: as original.sh; or `from original import original`, which returns the path or raises FileNotFoundError."""
import os, sys

ROOT = os.environ.get('ACES_DATA', os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')))
PRIVATE = os.environ.get('ACES_PRIVATE', os.path.join(ROOT, '..', 'aces-data-private'))


def original(name, rel=''):
    for base in (os.path.join(ROOT, 'src', 'aces', 'models', 'aircraft', name), os.path.join(PRIVATE, 'aircraft', name)):
        path = os.path.join(base, rel)
        if os.path.exists(path):
            return path.rstrip('/')
    raise FileNotFoundError('aircraftfu: the original of %s has no %s: looked in %s and %s' % (name, rel or 'folder', ROOT, PRIVATE))


if __name__ == '__main__':
    try:
        print(original(*sys.argv[1:3]))
    except FileNotFoundError as e:
        sys.exit(str(e))
