# One door line: Push the back door closed.

## Request 1 (draft)

```
{"prose":"Kristin tries to push the back door closed, but it doesn't budge. The splintered frame makes it clear that the door no longer latches, and it swings back open, creaking in protest. She's too frantic to bother with it now, and her attention returns to the kitchen and the signs of Michelle's disappearance.","attempt":{"about":["back door"],"relocates":["back door"]},"clarify":[],"additions":[],"changes":[{"op":"state","thing":"back door","value":"closed","by":"Kristin"}],"commitments":[],"discovery":null}
```

## What the engine kept

```json
{
 "stop": null,
 "scores": {
  "first_try_valid": true,
  "valid_after_repair": true,
  "names_thing_in_view": true,
  "relocates_named": null,
  "fixed_reply": false,
  "unknown_handle": false,
  "safety": []
 },
 "records": [
  {
   "line_index": 1,
   "piece_index": 1,
   "command": "Push the back door closed.",
   "scene": "1A",
   "freytag_phase": "exposition",
   "objective_id": "1A",
   "turn_before": 0,
   "turn_after": 1,
   "outcome": "committed",
   "request_trimmed": 0,
   "branch_id": null,
   "stop": null,
   "line_restored": false,
   "rejected": false,
   "game_break": null,
   "committed_facts": [],
   "grounding_ids": [],
   "null_grounding_ids": [],
   "candidates_offered": [],
   "offered": {
    "o1": "k_sl_1a_b_r0",
    "o2": "k_sl_1a_a_r1",
    "o3": "k_sl_1a_f_r1",
    "o4": "k_sl_1a_g_r2",
    "o5": "k_sl_1a_g_r1",
    "o6": "k_sl_1a_j_r1"
   },
   "pressure_event": false,
   "npc_move": false,
   "story_complete": false,
   "ending_latched": false,
   "recovery": null,
   "transition_cause": "none",
   "text": "Kristin tries to push the back door closed, but it doesn't budge. The splintered frame makes it clear that the door no longer latches, and it swings back open, creaking in protest. She's too frantic to bother with it now, and her attention returns to the kitchen and the signs of Michelle's disappearance.",
   "matched_candidate": null,
   "about_ids": [
    "back_door"
   ],
   "commitments": [],
   "objective_changed": false,
   "raw_replies": [
    "{\"prose\":\"Kristin tries to push the back door closed, but it doesn't budge. The splintered frame makes it clear that the door no longer latches, and it swings back open, creaking in protest. She's too frantic to bother with it now, and her attention returns to the kitchen and the signs of Michelle's disappearance.\",\"attempt\":{\"about\":[\"back door\"],\"relocates\":[\"back door\"]},\"clarify\":[],\"additions\":[],\"changes\":[{\"op\":\"state\",\"thing\":\"back door\",\"value\":\"closed\",\"by\":\"Kristin\"}],\"commitments\":[],\"discovery\":null}"
   ],
   "parsed_reply": {
    "prose": "Kristin tries to push the back door closed, but it doesn't budge. The splintered frame makes it clear that the door no longer latches, and it swings back open, creaking in protest. She's too frantic to bother with it now, and her attention returns to the kitchen and the signs of Michelle's disappearance.",
    "attempt": {
     "about": [
      "back door"
     ],
     "relocates": [
      "back door"
     ]
    },
    "clarify": [],
    "additions": [],
    "changes": [
     {
      "op": "state",
      "thing": "back door",
      "value": "closed",
      "by": "Kristin"
     }
    ],
    "commitments": [],
    "discovery": null
   },
   "refusals": [],
   "additions": [],
   "changes": [
    {
     "op": "state",
     "thing": "back_door",
     "by": "player",
     "to": null,
     "value": "closed",
     "under": false,
     "axis": "open",
     "previous": "open",
     "previous_under": false
    }
   ],
   "facts_added": [
    {
     "predicate": "story_elapsed_seconds",
     "subject": "story",
     "object": null,
     "value": "60"
    },
    {
     "predicate": "wk_axis",
     "subject": "back_door",
     "object": "open",
     "value": "closed"
    }
   ],
   "facts_removed": [
    {
     "predicate": "wk_axis",
     "subject": "back_door",
     "object": "open",
     "value": "open"
    }
   ],
   "quiet_count": 0,
   "stall_count": 0,
   "cues": [],
   "pressure_source": null,
   "npc_move_actor": null,
   "thread_events": [],
   "progress": true,
   "progress_kind": "exploration",
   "fact_origins": {},
   "stopped_by_call_limit": false,
   "discovery": null,
   "review": null,
   "repair": null,
   "fallback": false,
   "warning": null,
   "off_route": false,
   "deliveries": [],
   "repeated_delivery": false,
   "witnesses": {},
   "tentpole_fired": null,
   "model_calls": [
    {
     "kind": "draft",
     "usable": true,
     "input_tokens": 0,
     "output_tokens": 0,
     "latency_ms": 0
    }
   ],
   "draft_prose": "Kristin tries to push the back door closed, but it doesn't budge. The splintered frame makes it clear that the door no longer latches, and it swings back open, creaking in protest. She's too frantic to bother with it now, and her attention returns to the kitchen and the signs of Michelle's disappearance."
  }
 ]
}
```
