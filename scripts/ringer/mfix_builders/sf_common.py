# Shared check fragments for the screenplay-form tasks (SF3, SF3B, SF4).
# HEAD_CODE_DUMP: the real story compiled by HEAD's code and data must hash the same as the
# worktree's code and data (a compiler change must not change the package).
HEAD_CODE_DUMP = r'''rm -rf $W/head && mkdir -p $W/head && git archive HEAD storygame packages data | tar -x -C $W/head
cat > $W/dump.py <<'EOF'
import hashlib
import sys
from pathlib import Path
from storygame.story_package.loader import load_story_package
print(hashlib.sha256(load_story_package(Path(sys.argv[1])).model_dump_json().encode()).hexdigest())
EOF
TOP=$(pwd)
head_hash=$(cd $W/head || exit 1; PYTHONPATH=$W/head:$W/head/packages/worldkeeper/src $TOP/.venv/bin/python $W/dump.py $W/head/data/stories/continuity-initiative)
now_hash=$($PY $W/dump.py data/stories/continuity-initiative)
[ "$head_hash" = "$now_hash" ] || { echo "the compiled package changed under the new code: $head_hash vs $now_hash"; exit 1; }
echo "compiled package byte-identical under HEAD code and new code"
'''
