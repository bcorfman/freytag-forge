#!/bin/bash
# Ringer check: one scripted staging run of one scene (fixed commands), logs turns to the shared ledger.
# usage: run_scene_replay19.sh <scene> <label>
set -u
SCENE="$1"; LABEL="$2"
OUT=/home/bcorfman/dev/ringer-work/middle-playthrough-2; D="$OUT/$LABEL"; mkdir -p "$D"
LEDGER="$OUT/ledger.txt"; CAP_TURNS=480
used=$(awk '{s+=$2} END{print s+0}' "$LEDGER" 2>/dev/null)
[ "${used:-0}" -lt "$CAP_TURNS" ] || { echo "FAIL: turn ledger at $used of $CAP_TURNS"; exit 1; }
cd /home/bcorfman/dev/freytag-forge && set -a && . ./.env && set +a
sha=$(curl -s --max-time 20 "$E2E_API_BASE_URL/api/v1/version")
echo "$sha" | grep -q 98f3342148b931924fca3895774e30d895ca6fd4 || { echo "FAIL: staging not on the expected SHA: $sha"; exit 1; }
cd /home/bcorfman/dev/freytag-middle
python3 scripts/ringer/middle-playthrough/scripted_resume_3a.py "$D" /home/bcorfman/dev/ringer-work/middle-playthrough-2/replay21-3A/session.txt > "$D/log.txt" 2>&1 || { tail -20 "$D/log.txt"; echo "FAIL: scripted run"; exit 1; }
cat "$D/log.txt" | cut -c1-600
python3 - "$D/scripted.json" "$LABEL" "$LEDGER" <<'P'
import json,sys
r=json.load(open(sys.argv[1])); open(sys.argv[3],"a").write(f"{sys.argv[2]} {len(r['turns'])+1}\n"); print("turns",len(r["turns"]))
P
