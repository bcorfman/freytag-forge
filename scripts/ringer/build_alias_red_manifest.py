"""Ringer manifest: red test for the narrated-name aliases (Opus design 2026-12-22, defect 6)."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import middle_act_common as c  # noqa: E402

BODY = """FIRST read docs/world-model-grounding.md, tests/test_richer_2c.py (it already pins some 2C aliases), tests/test_late_scene_repro.py (how it builds a state from a scene's entry snapshot: `load_entry_snapshot(STORY, scene)` and `state_from_snapshot(PACKAGE, snapshot, STORY)` from storygame/runtime/entry_snapshots.py) and storygame/runtime/draft_names.py (`bind_name(state, name)` returns a NameBinding with `.status` ("bound" or "unavailable") and `.entity_id`).

PROBLEM. The narration names things the world does not know by that name, so the narrator denies them ("That name is not available"). A sweep of the entry states of the real story (data/stories/continuity-initiative, loaded with load_story_package) shows these names do NOT bind today: scene 2B: "cart of binders", "cart", "steel case"; scene 2C: "twin"; scene 3C: "relay". The intended fix (done later by someone else; DO NOT edit anything under data/ or storygame/) is catalog scoped aliases: `binder_cart` gets "cart" and "cart of binders", `evidence_case` gets "steel case", `decoy_case` gets "twin", and the place `broadcast_relay` gets "relay".

WRITE tests/test_narrated_name_aliases.py with at least 4 tests, all behavioural from the real compiled story and real entry states:
1. Parametrized table (must FAIL now): for each (scene, name, expected entity id) in [("2B","cart of binders","binder_cart"), ("2B","cart","binder_cart"), ("2B","steel case","evidence_case"), ("2C","twin","decoy_case"), ("3C","relay","broadcast_relay")], `bind_name(state, name)` on that scene's entry state has status "bound" and `entity_id` equal to the expected id.
2. Control (must PASS now): in the same states these already bind to the same entities as before: ("2B","brass plate"), ("2C","data case") (read the expected entity ids from what bind_name returns today and pin them).
3. No-leak (must FAIL now only if it checks the new alias; otherwise it is a control): in scenes 1A and 3A and 3B entry states "cart" and "steel case" must not bind to `binder_cart` or `evidence_case` unless those things are placed in that scene (check with the real world model: the item's visible/placed state in that entry state). Build the expectation from the world, not from a hard-coded list.
4. Collision guard (control; must PASS now and after): across ALL nine scenes' entry states, none of the five new names resolves to MORE than one entity (status never "ambiguous"); assert the status for each (scene, name) pair is in {"bound","unavailable"} and never ambiguous. Use whatever status values bind_name really returns; read the file.
Each test must run in well under 10 s. Run the file with `-n 0`."""

manifest = {
    "run_name": "alias-red",
    "workdir": c.WORK,
    "max_parallel": 1,
    "worktrees": True,
    "repo": c.REPO,
    "tasks": [c.red_task("alias-red", "tests/test_narrated_name_aliases.py", 3, BODY)],
}
Path(__file__).with_name("alias-red-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
