#!/bin/bash
HERE=$(cd "$(dirname "$0")" && pwd); ROOT=${ACES_DATA:-$(cd "$HERE/../../.." && pwd)}; W=${WORKTREE:-$ROOT}; SCRATCH=${ACES_SCRATCH:-/tmp/aircraftfu}
# sheet.sh NAME OUT.jpg "EX EY EZ TX TY TZ FOV" ...: one sheet of pairs, a row a view: the aircraft before its mend
# (left; BEFORE=/path/to/models, by default the models before any thinning) and after (right; AFTER=, by default
# scratch mend/models), drawn by the processor alone (look.py), so it may run while a game is up.
S=$SCRATCH
PY="${PYTHON:-python3} -I -B"
N=$1; OUT=$2; shift 2
B=${BEFORE:-$S/mend/before/models}/aircraft/$N; A=${AFTER:-$S/mend/models}/aircraft/$N
i=0
for view in "$@"; do
  for w in before after; do
    if [ $w = before ]; then D=$B; else D=$A; fi
    PERSP_SIZE=${SIZE:-800x480} ACES_DATA_SCRIPTS=$W/tools/aircraftfu/convert $PY $ROOT/tools/aircraftfu/mend/look.py $OUT.$i.$w.png $view $(ls $D/*.obj | grep -v propeller) > /dev/null 2>&1 || echo "view $i $w failed"
  done
  i=$((i + 1))
done
$PY - $OUT $i <<'PYEOF'
import sys
from PIL import Image
out, n = sys.argv[1], int(sys.argv[2])
rows = [[Image.open('%s.%d.%s.png' % (out, i, w)).convert('RGB') for w in ('before', 'after')] for i in range(n)]
w, h = rows[0][0].size
sheet = Image.new('RGB', (2 * w + 4, n * h + (n - 1) * 4), (255, 255, 255))
for i, (a, b) in enumerate(rows):
    sheet.paste(a, (0, i * (h + 4))); sheet.paste(b, (w + 4, i * (h + 4)))
sheet.save(out, quality=86)
print(out, sheet.size)
PYEOF
