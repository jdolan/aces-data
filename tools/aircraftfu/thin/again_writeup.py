"""again_writeup.py OUT REV NAME...: writes into the worktree's notes, scripts and docs what again.sh and check.py found
of the aircraft thinned anew on 30 December with the look from beside. OUT holds NAME.check.log and NAME.seat.log."""
import glob, os, re, subprocess, sys
W = os.environ.get('WORKTREE', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..')) + '/'
OLD = os.path.join(os.environ.get('ACES_SCRATCH', '/tmp/aircraftfu'), 'old')
out, rev, names = sys.argv[1], sys.argv[2], sys.argv[3:]
count = lambda text: sum(len(l.split()) - 3 for l in text.splitlines() if l.startswith('f '))
c = lambda n: format(n, ',')
for name in names:
    model = 'target/aces/models/aircraft/%s/' % name
    parts = sorted(glob.glob(W + model + '*.obj'))
    now = sum(count(open(p).read()) for p in parts)
    git = lambda p: subprocess.run(['git', '-C', W, 'show', 'HEAD:' + p[len(W):]], capture_output=True, text=True, check=True).stdout
    was = sum(count(git(p)) for p in parts)
    first = sum(count(open(p).read()) for p in glob.glob(OLD + rev + '/' + model + '*.obj'))
    check, seat = open('%s/%s.check.log' % (out, name)).read(), open('%s/%s.seat.log' % (out, name)).read()
    beside = re.search(r'beside +(\d+) places: +(\d+) pixels differ .*?, (\d+) of them in patches; new sky (\d+), through the skin (\d+)', check)
    total = re.search(r'\| (\d+) of (\d+) million in (\d+) pictures, (\d+) in patches \| new sky (\d+), through the skin (\d+)', check)
    sky = re.search(r'seat: (\d+) sky, (\d+) in patches.*? in (\d+) pictures', seat)
    left = re.search(r'(\d+) left out', check)
    if was != now:
        for path in subprocess.run(['grep', '-rl', c(was), W + 'scripts/aces/aircraft/' + name, W + 'target/aces/docs/models-%s.txt' % name],
                                   capture_output=True, text=True).stdout.split():
            if path.endswith('NOTES.md'):
                continue
            s = open(path).read()
            s = s.replace(c(was), c(now))
            open(path, 'w').write(s)
            print('  ', path[len(W):])
    px = lambda n: '%s pixel%s' % (c(int(n)) if int(n) else 'no', '' if int(n) == 1 else 's')
    text = ('30 December: thinned anew, with a look from beside.** Before anything goes, `acthin.py` now also looks from 0.5 to '
            '4 m off at what it did not see from far off, as a wing, a hull or a neighbour can hide from afar what shows from '
            'close by. It gives back %s triangles: %s to %s, where the thinning before left %s. Thinned from the OBJs of %s. '
            'Looked at old against new from %s places round all that went, 0.5 to 4 m off: %s of %s million differ in all the '
            '%s pictures, %s in patches, %s of sky through the skin; from the seat, %s of sky in %s pictures. The figures above '
            'are the thinning before this one. Not seen in the game.' % (
                c(now - was), c(first), c(now), c(was), os.environ.get('LABEL', rev), c(int(beside[1])), px(total[1]), c(int(total[2])), c(int(total[3])),
                total[4] if int(total[4]) else 'none', px(total[6]), px(sky[1]), c(int(sky[3]))))
    path = W + 'scripts/aces/aircraft/%s/NOTES.md' % name
    lines = open(path).read().split('\n')
    at = [i for i, l in enumerate(lines) if '**' in l and re.search(r'Dec\w*[^*]*thinned', l)]
    assert len(at) >= 1, name
    i = at[-1]
    bullet = lines[i].startswith('- ')
    end = i + 1
    while end < len(lines) and lines[end].strip() and not lines[end].startswith('- ') and not lines[end].startswith('#'):
        end += 1
    words, row, rows = (('- **' if bullet else '**') + text).split(' '), '', []
    for w in words:
        if row and len(row) + 1 + len(w) > 120:
            rows.append(row)
            row = ('  ' if bullet else '') + w
        else:
            row = row + ' ' + w if row else w
    rows.append(row)
    lines[end:end] = rows if bullet else [''] + rows
    open(path, 'w').write('\n'.join(lines))
    print('%s: %s unthinned, %s merged, %s now; left out %s' % (name, c(first), c(was), c(now), left[1] if left else 0))
