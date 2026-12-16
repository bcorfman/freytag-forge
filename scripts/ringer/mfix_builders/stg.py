from common import *

# Put the new draft turn on staging (owner, 2026-12-15). Two tasks with disjoint files, run side by side:
# stg-web wires the new turn into the web server; stg-lock adds the locked 3B/3C exits (travel.md D9).

WEB = r'''TASK STG-WEB (no real model or network call): make the STAGING web server play the new draft turn, so the owner can play it in the existing page. Another Ringer run edits story data at the same time; do not touch data/stories, storygame/story_source, storygame/story_cmds or .plans.

TODAY: storygame/web_demo.py serves /api/v1/session, /api/v1/turn and /api/v1/game-break with the old RuntimeEngine turn. The new turn is storygame/runtime/draft_turn.py `run_draft_line(state, line, model)` with `model: Callable[[DraftRequest], str]` (draft_types.py); warnings are resolved by draft_pending.py `resolve_draft_warning(state, "continue"|"go_back")`. Only tests and the proof runner (step4_runner.py `draft_model`) call them.

BUILD:
1. New module storygame/runtime/draft_live.py:
   - `render_request(request: DraftRequest) -> tuple[str, str]` returning (system, user) EXACTLY as step4_runner.draft_model renders them today (review: instructions joined by newlines, user = sorted JSON of the other payload keys, ensure_ascii=False; draft and repair: draft_wire.render_draft). Move that code here and make step4_runner use it, so the game and the proofs send byte-identical requests.
   - `worker_draft_model(url: str, token: str, *, urlopen=urllib.request.urlopen, timeout: float = 60) -> Callable[[DraftRequest], str]`: one POST per call of JSON {"system", "user", "max_tokens": 1024} to url with headers Content-Type, Authorization Bearer and User-Agent = cloudflare.BROWSER_USER_AGENT. Returns the reply's "narration" string. No retry, no hedging. EVERY failure (HTTP error, timeout, bad JSON, missing or blank narration, a "model" other than step4_runner.PINNED_MODEL, empty url) raises DraftTransportError; log it without the token.
2. New module storygame/runtime/draft_web.py: the story-agnostic adapter between the draft turn and the web payloads (keep web_demo.py thin).
3. web_demo.create_demo_app gets `draft_model_factory: Callable[[], Callable[[DraftRequest], str]] | None = None`. The new turn is used when a factory is given, OR when the resolved channel is "staging" AND provider_factory is None AND FREYTAG_TURN_PROVIDER != "scripted"; then the model is worker_draft_model(CLOUDFLARE_WORKER_URL, CLOUDFLARE_WORKER_TOKEN). Every other channel (production above all) behaves byte for byte as today. Do not delete or change the old turn path.
In new-turn mode (response shapes stay those the page already reads; frontend/ is NOT edited, read frontend/src/main.js and clarification.js):
- session: the opening is the scene's authored entry text only (scene_entry_texts with the true facts, as RuntimeEngine.opening does for a scripted opening), segments of kind "narration". NO model call.
- turn: the published text is one narration segment; state, delivery, story_complete, ending_marker as today; save the state with the existing store every time. The test clock and clarifies/clarification_round fields are accepted and ignored.
- "which one?" (result.question): also return `clarification` = {original_command, noun, options:[{id,name}], round: 0} with a non-empty noun (the page rejects a blank one). The player's next typed line is passed to run_draft_line unchanged.
- warning (state.pending_draft after the line): `game_break` = {warning_id, reason}: reason is the warning's text, warning_id is stable for that pending warning and different for a later one. Prose of earlier committed pieces of the same line stays in the narration; the warned candidate's prose never appears. /game-break: "proceed" -> "continue", "return_to_scene" -> "go_back"; a wrong or stale warning_id is 409 and changes nothing.
- the model did not answer (infrastructure stop, empty published text): HTTP 503 with detail "The storyteller did not answer. Type that again." and nothing changed. A composed_rejected stop (also empty): 409 with validation.REJECTED_TURN_MESSAGE. Never a 200 with no text and no warning.
- story already complete: a turn makes no model call and returns the story_complete payload with the ending marker.
- RuntimeStateError from the draft turn: 409 with REJECTED_TURN_MESSAGE, as today. Any other exception: logged, safe 500.

SCENE CHANGES AND THE ENDING (check this carefully, it is the likeliest hole): when a committed line moves the story to the next scene, the player must see that transition's authored bridge text and the new scene's authored entry text in the response, once, after the draft prose; when the story ends, the ending text/marker must show. Drive a real earned transition through the web API with a fake model on the real package (the step4 cases under .plans/new-game-plan/step4-run/ and tests/test_draft_turn*.py show replies that earn one). If run_draft_line does not publish them today, fix that in the draft modules, using the same authored texts the old engine uses, and say so in your final message.

TESTS in new files tests/test_draft_web.py and tests/test_draft_live.py, hermetic (fake model, fake urlopen; TestClient), written first. Required names: test_staging_opening_is_authored_text_without_a_model_call, test_staging_turn_publishes_the_draft_prose, test_production_keeps_the_old_turn, test_staging_transport_failure_returns_503_and_changes_nothing, test_staging_warning_continue_and_go_back, test_staging_which_one_question_is_answered_by_typing, test_staging_scene_crossing_shows_bridge_and_entry_text, test_staging_ending_shows_marker, test_worker_draft_model_sends_the_proof_rendering. Add shard_durations rows for both files.
In your final message list anything you found that would make the game feel broken in play but that this task did not fix.
Edit only: storygame/web_demo.py, storygame/runtime/draft_*.py, storygame/runtime/step4_runner.py, tests/, scripts/mutation_exemptions/stg-web.json.
'''

WEB_CHECK = r'''timeout 400 $PY -m pytest -q -p no:cacheprovider -n 4 tests/test_draft_web.py tests/test_draft_live.py tests/test_web_demo.py > $W/out/focused.log 2>&1 || { tail -30 $W/out/focused.log; exit 1; }
tail -1 $W/out/focused.log
cat > $W/out/accept.py <<'PYEND'
import json, os, tempfile
from pathlib import Path
from fastapi.testclient import TestClient
from storygame.web_demo import create_demo_app
from storygame.runtime.draft_types import DraftTransportError

calls = []
down = []
PROSE = "Kristin looks around the kitchen, taking her time."
def factory():
    def model(request):
        calls.append(request.kind)
        if down:
            raise DraftTransportError("down")
        if request.kind == "review":
            return "no conflicts"
        return json.dumps({"prose": PROSE, "attempt": {"about": [], "relocates": []}, "clarify": [], "additions": [],
                           "changes": [], "commitments": [], "discovery": None})
    return model

tmp = Path(tempfile.mkdtemp())
client = TestClient(create_demo_app(channel="staging", draft_model_factory=factory, store_path=tmp / "a.db"))
made = client.post("/api/v1/session", json={"story_id": "continuity_initiative"})
assert made.status_code == 200, made.text
body = made.json()
assert body["opening"]["text"].strip() and not calls, ("opening called the model", calls)
sid = body["session_id"]
turn = client.post("/api/v1/turn", json={"session_id": sid, "player_input": "Look around the kitchen"})
assert turn.status_code == 200, turn.text
data = turn.json()
assert PROSE in data["lines"][0] and data["segments"][0]["kind"] == "narration", data
assert data["state"]["turn_index"] == 1 and calls, data["state"]
down.append(1)
bad = client.post("/api/v1/turn", json={"session_id": sid, "player_input": "Look around the kitchen"})
assert bad.status_code == 503 and "did not answer" in bad.json()["detail"], (bad.status_code, bad.text)
down.clear()
again = client.post("/api/v1/turn", json={"session_id": sid, "player_input": "Look around the kitchen"}).json()
assert again["state"]["turn_index"] == 2, "a failed call changed the turn count"
assert client.post("/api/v1/game-break", json={"session_id": sid, "warning_id": "x", "decision": "proceed"}).status_code == 409
# staging by default talks to the Worker; point it at a closed port: opening works, a turn fails safely
os.environ["CLOUDFLARE_WORKER_URL"] = "http://127.0.0.1:1"
os.environ.pop("FREYTAG_TURN_PROVIDER", None)
live = TestClient(create_demo_app(channel="staging", store_path=tmp / "b.db"))
made = live.post("/api/v1/session", json={"story_id": "continuity_initiative"})
assert made.status_code == 200, made.text
bad = live.post("/api/v1/turn", json={"session_id": made.json()["session_id"], "player_input": "Look around the kitchen"})
assert bad.status_code == 503 and "did not answer" in bad.json()["detail"], (bad.status_code, bad.text)
print("acceptance passed")
PYEND
PYTHONPATH=$PYTHONPATH timeout 300 $PY $W/out/accept.py || exit 1
grep -q 'render_request' storygame/runtime/step4_runner.py || { echo "step4_runner must use draft_live.render_request"; exit 1; }
[ -z "$(git status --porcelain -- data/stories frontend storygame/story_source storygame/story_cmds)" ] || { echo "files outside this task changed"; exit 1; }
''' + DRY_SAME

LOCK = r'''TASK STG-LOCK (no model or network call): lock the exits of scenes 3B and 3C. Design: .plans/outcome-prototype/travel.md, row D9 and section 3.2 (read them). Another Ringer run edits storygame/web_demo.py and storygame/runtime/draft_*.py at the same time: do not touch them.

BUILD: in the continuity-initiative story add three declared routes (catalog `connections`), each from regional_facility, each needing the existing fact evacuation_route_open:
  to facility_escape    arrival: $player makes it out along the evacuation path to the Los Angeles surface.
  to facility_perimeter arrival: $player comes out along the evacuation path at the facility perimeter.
  to freight_terminal   arrival: $player comes out along the evacuation path into the freight terminal.
Use those arrival words (write $player the way the existing house_to_outside arrival does). Edit story source only with the story CLI (`set` on an address, for example connections.<id>; see `show`, `set --help`). If the CLI cannot add a route or its access fact, add that ability to the CLI test-first (that is travel.md's task TS). Then `.venv/bin/python -m storygame.runtime.entry_snapshots write`.

RESULT REQUIRED, proven by tests on the real compiled package: in 3B and 3C, before evacuation_route_open holds, none of the three destinations (nor anything below them) is reachable and the facility's inside still is; once it holds they are reachable. 1C (already inside the freight terminal) and 2A (already at the facility perimeter) move within their ground as before. Nothing else in the story changes: other scenes' reachable places are unchanged (today closes_when still applies). If the draft path lets a locked destination be reached, that is a defect: say exactly which call in your final message (the draft modules belong to the other run unless the fix is in draft_travel.py or world_queries/worldkeeper travel code, which you may edit).
Required test names, in the new file tests/test_facility_locks.py: test_3b_and_3c_exits_are_shut_until_the_route_opens, test_the_exits_open_when_the_route_fact_holds, test_1c_and_2a_move_within_their_ground. Add its shard_durations row.

''' + REFREEZE_SPEC + r'''
Edit only: data/stories/continuity-initiative/source/catalog.yaml (through the CLI), generated entry snapshots and compiled files the CLI and entry_snapshots write, storygame/story_cmds and storygame/story_source if a CLI ability is missing, storygame/runtime/draft_travel.py and packages/worldkeeper travel code only if a lock does not hold, tests/, .plans/new-game-plan/step4-run (the re-freeze only), .plans/qualification/coverage-ledger.md (only if its test says it is stale), scripts/mutation_exemptions/stg-lock.json.
'''

LOCK_CHECK = r'''cat > $W/out/accept.py <<'PYEND'
from storygame.story_package.default_root import default_package_root
from storygame.story_package.loader import load_story_package
package = load_story_package(default_package_root())
rows = list(package.connections.values()) if isinstance(package.connections, dict) else list(package.connections)
def field(row, *names):
    data = row.model_dump()
    return next((data[n] for n in names if n in data), None)
locked = {field(r, "to", "to_area_id", "destination_id", "to_id") for r in rows
          if field(r, "access_fact_id") == "evacuation_route_open"
          and field(r, "from", "from_area_id", "source_id", "from_id") == "regional_facility"}
assert locked == {"facility_escape", "facility_perimeter", "freight_terminal"}, (locked, [r.model_dump() for r in rows])
print("acceptance passed")
PYEND
PYTHONPATH=$PYTHONPATH $PY $W/out/accept.py || exit 1
$PY -m storygame.runtime.entry_snapshots write > $W/out/snap.log 2>&1 || { tail -20 $W/out/snap.log; exit 1; }
$PY -m storygame.story_cli --story continuity-initiative fmt --help >/dev/null 2>&1 || exit 1
[ -z "$(git status --porcelain -- storygame/web_demo.py frontend)" ] || { echo "files outside this task changed"; exit 1; }
''' + DRY_FROZEN

write("stg-web", manifest("stg-web", WEB, WEB_CHECK,
      r"^storygame/web_demo\.py$|^storygame/runtime/(draft_[a-z_]+|step4_runner)\.py$|^tests/",
      "The staging web server plays the new draft turn; production unchanged", [
          "test_staging_opening_is_authored_text_without_a_model_call", "test_staging_turn_publishes_the_draft_prose",
          "test_production_keeps_the_old_turn", "test_staging_transport_failure_returns_503_and_changes_nothing",
          "test_staging_warning_continue_and_go_back", "test_staging_which_one_question_is_answered_by_typing",
          "test_staging_scene_crossing_shows_bridge_and_entry_text", "test_staging_ending_shows_marker",
          "test_worker_draft_model_sends_the_proof_rendering"], timeout=3600))
write("stg-lock", manifest("stg-lock", LOCK, LOCK_CHECK,
      r"^data/stories/continuity-initiative/|^storygame/(story_cmds|story_source)/|^storygame/runtime/draft_travel\.py$|^storygame/story_cli\.py$|^packages/worldkeeper/|^tests/|^\.plans/new-game-plan/step4-run/|^\.plans/qualification/coverage-ledger\.md$",
      "3B and 3C facility exits are locked until the evacuation route opens", [
          "test_3b_and_3c_exits_are_shut_until_the_route_opens", "test_the_exits_open_when_the_route_fact_holds",
          "test_1c_and_2a_move_within_their_ground"], timeout=3000))
