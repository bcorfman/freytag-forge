#!/bin/bash
# Ringer check: one seeded blind-player run of one scene on staging (default turn cap, no railway change).
# usage: run_scene.sh <scene> <label>
set -u
SCENE="$1"; LABEL="$2"
OUT=/home/bcorfman/dev/ringer-work/middle-playthrough-2; D="$OUT/$LABEL"; mkdir -p "$D"
LEDGER="$OUT/ledger.txt"; CAP_TURNS=345
used=$(awk '{s+=$2} END{print s+0}' "$LEDGER" 2>/dev/null)
[ "${used:-0}" -lt "$CAP_TURNS" ] || { echo "FAIL: turn ledger at $used of $CAP_TURNS; stopping before spending more"; exit 1; }
cd /home/bcorfman/dev/freytag-forge && set -a && . ./.env && set +a
cd /home/bcorfman/dev/freytag-middle
sha=$(curl -s --max-time 20 "$E2E_API_BASE_URL/api/v1/version")
echo "$sha" | grep -q 5ad8e478f18377cbda8f58110caf0f714c3064df || { echo "FAIL: staging is not on the merged SHA: $sha"; exit 1; }
rm -f "$D/done" "$D/log.txt" artifacts/e2e-blind-player.json artifacts/e2e-blind-player.md
cd frontend
setsid nohup bash -c "E2E_TURN_TIMEOUT_MS=90000 E2E_BLIND_SCENE=$SCENE E2E_BLIND_REPLICATES=1 npx playwright test --grep @blind-player > '$D/log.txt' 2>&1; echo \$? > '$D/done'" >/dev/null 2>&1 &
i=0
while [ ! -f "$D/done" ]; do sleep 20; i=$((i+20)); [ $((i % 120)) -eq 0 ] && echo "waiting ${i}s"; [ "$i" -lt 1500 ] || { echo "FAIL: run exceeded 25 minutes (left running; check $D/log.txt)"; exit 1; }; done
rc=$(cat "$D/done"); tail -15 "$D/log.txt"
cd /home/bcorfman/dev/freytag-middle
cp artifacts/e2e-blind-player.json artifacts/e2e-blind-player.md "$D/" 2>/dev/null
[ "$rc" = 0 ] && test -s "$D/e2e-blind-player.json" || { echo "FAIL: playwright rc=$rc or no report"; exit 1; }
python3 - "$D/e2e-blind-player.json" "$LABEL" "$LEDGER" <<'P'
import json,sys
r=json.load(open(sys.argv[1])); n=sum(len(x.get("turns") or []) for x in r.get("replicates",[]))
open(sys.argv[3],"a").write(f"{sys.argv[2]} {n}\n"); print("turns",n)
P
python3 scripts/ringer/affordance/digest.py "$D/e2e-blind-player.json" | head -30 | cut -c1-240
