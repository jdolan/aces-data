"""Draws parts with persp.py from an eye toward a target: aim.py OUT.png EX EY EZ TX TY TZ HFOV PART.obj ...
(OBJ axes: nose, up, left)."""
import math, os, subprocess, sys
e = [float(a) for a in sys.argv[2:5]]
t = [float(a) for a in sys.argv[5:8]]
d = [t[i] - e[i] for i in range(3)]
n = math.sqrt(sum(a * a for a in d))
yaw, pitch = math.degrees(math.atan2(d[2], d[0])), math.degrees(math.asin(d[1] / n))
sys.exit(subprocess.call([sys.executable, '-I', '-B', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'persp.py'), sys.argv[1],
                          *('%g' % a for a in e), '%.3f' % yaw, '%.3f' % pitch, sys.argv[8], *sys.argv[9:]]))
