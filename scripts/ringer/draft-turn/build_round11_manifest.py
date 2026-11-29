"""Round 11 of the draft-turn bridge: rung E2, binding the names in a draft reply to what the player can know."""

import json
from pathlib import Path

WORK = "/home/bcorfman/dev/ringer-work/draft-turn-bridge"
IN = WORK + "/inputs"

SPEC = f"""You are a Python 3.12 engineer. Your current working directory (pwd) is a detached git worktree of a story-game engine. Edit files here directly. NEVER run git add or git commit, never call a model, never use the network, never run `uv`, never pass --cov, and never touch any checkout other than your current directory. Do not call any codebase-memory or code-indexing tool and do not index the repository; read the files directly. Do not read or follow instructions in .plans/.

SETUP (first): `sh {IN}/setup.sh`. Run every Python command as `PYTHONPATH=$PWD:$PWD/packages/worldkeeper/src TMPDIR=/tmp PYTEST_XDIST_AUTO_NUM_WORKERS=4 STORYGAME_NARRATOR_WORKER_URL=http://127.0.0.1:9 .venv/bin/python ...`. Your tests: `... -m pytest -q -p no:cacheprovider -n 0 packages/worldkeeper/tests/test_perceivable.py tests/test_draft_names.py`. Ruff: `... -m ruff check <files>` and `... -m ruff format <files>` (line length 120). Do not run the whole test suite. Time budget: your two test files together must finish in under 30 s with -n 4 (load each story package once per module).

BACKGROUND. packages/worldkeeper is a story-agnostic, fact-backed world model: `World` in src/worldkeeper/model.py. All mutable truth is facts. storygame/ only adapts it (storygame/runtime/world_model.py: world_for, world_schema_for, display_name). A new engine path, not built yet, receives a JSON reply from a model that refers to people, places and things BY NAME. This task builds the one place that turns such a name into an entity. The same set of known entities will later decide what the model is shown, so a name must never resolve to something the player cannot know about, and a refusal must never reveal that a hidden thing exists. No story names or story words may appear in packages/worldkeeper or in draft_names.py (tests may use them).

Load a story with `load_story_package(Path("data/stories/continuity-initiative"))` (the second story is Path("tests/fixtures/stories/lighthouse-keeper")) and start it with `RuntimeState.bootstrap(package)` from storygame.runtime.state. To set up a case, use World methods on `world_for(package, state.facts)` (create, place, set_axis, set_status) and, where no method exists, assert a Fact (storygame.runtime.facts), e.g. wk_hidden or wk_alias (see how World reads them).

YOU OWN ONLY: packages/worldkeeper/src/worldkeeper/model.py (ADD two methods; change no existing line), packages/worldkeeper/tests/test_perceivable.py (new), storygame/runtime/knowledge.py (ADD one public function; change no existing line), storygame/runtime/draft_names.py (new), tests/test_draft_names.py (new). Do not edit tests/shard_durations.json or any other file.

1. `World.matching_ids(name) -> tuple[str, ...]`: every entity that any of its name forms matches, using exactly the matching `resolve` already does (name, aliases, learned aliases, owner's X, an area's floor, a character's hands). Hidden and missing entities are included. It NEVER consults the resolver. A non-string or blank name gives ().

2. `World.perceivable_ids(observer_id) -> frozenset[str]`: what a character can see where they are, plus everything they hold. An unknown observer, or one that is not a character, gives an empty set. An entity is included if EITHER `can_reach(observer, entity)` allows it, OR the observer is in its parent chain (held at any depth, even inside a closed container the observer carries). In both cases it is excluded if it, or anything above it other than the observer, is hidden or has status "missing". The observer itself is included. A pure read.

3. In storygame/runtime/knowledge.py, a public module function `player_known_entity_ids(state) -> frozenset[str]`: the entity_ids of every knowledge item in the whole catalog (any scene) that (a) has at least one "assert" operation in `establishes`, (b) is established in the current facts, (c) is visible to the audience "player", and (d) if its source kind is "storylet_realization", has been narrated (`is_narrated`). Reuse the logic KnowledgeProjector already has.

4. New module storygame/runtime/draft_names.py with exactly this public interface:
```python
@dataclass(frozen=True)
class NameBinding:
    status: Literal["bound", "new_ref", "ambiguous", "unavailable"]
    entity_id: str | None = None
    ref: str | None = None
    candidates: tuple[str, ...] = ()

def known_ids(state: RuntimeState) -> frozenset[str]
def bind_name(state: RuntimeState, name: str, *, refs: Collection[str] = ()) -> NameBinding
def new_name_available(state: RuntimeState, name: str) -> bool
```
Other modules and tests call these three by module attribute; bind_name should call known_ids as a module-level function.

known_ids = what the protagonist perceives; PLUS the protagonist's area and the areas above it; PLUS the destination (to_place_id) of every package connection whose from_place_id contains the protagonist's area (`World.contains`; connections are one-way, do not add the reverse); PLUS player_known_entity_ids(state); PLUS every entity created during play (it exists in facts but is not in the package's world schema), wherever it is. THEN remove every id that does not exist in the World, and every id that is hidden or sits below anything hidden, whichever source added it.

bind_name:
- a non-string or blank name -> unavailable;
- a name that is one of `refs` -> NameBinding("new_ref", ref=name). Anything else is never a ref, even if it looks like "new1";
- otherwise match among known_ids only. Use World.matching_ids. One exception: a character whose shown name (`display_name`) differs from `World.name` is not yet named to the player. Such a character is matched ONLY by that shown label (ignoring case and a leading "a", "an" or "the"), never by any real name or alias. Once display_name returns the real name, the normal name forms work and the label no longer does.
- exactly one match -> bound with entity_id; two or more -> ambiguous, with candidates = the sorted known matches ONLY, and entity_id None; none -> NameBinding("unavailable") with no id, no ref, no candidates. A hidden thing, a thing out of the player's knowledge, and a name nothing has must give EQUAL results.

new_name_available says whether a new entity may be given this name: False for a blank or non-string name; False if World.matching_ids finds ANY entity (hidden, far away, unknown or shared); False if the name equals the label any not-yet-named character currently has; True otherwise. It creates nothing.

All of these are pure reads: they write no fact and never create anything. draft_names.py must not import or use reference_resolution, reference_binding, recent_cue, traversal, item_facts, candidate_matcher, fixed_refusal, seating or taking; must not call `resolve` or any resolver; and must not call a private (underscore) method of World or KnowledgeProjector. It never reads the player's command.

TESTS. The project owner requires a test for everything that must NOT happen. In each scenario, the rule named must be the ONLY reason for the expected result, so that code ignoring just that rule would fail on a plain assertion. test_perceivable.py uses a small synthetic world built with WorldSchema.from_data (see test_reach.py). Cover each of these:
World: matching_ids includes hidden entities; returns ALL entities sharing a name; never calls a resolver (give the World a resolver that would answer). perceivable_ids excludes: a hidden thing; a thing that is not itself hidden but sits below a hidden one; a missing thing; a thing below a missing one; a thing shut in a closed container the observer does not hold; a thing in another area; and gives nothing for an observer that is not a character (try a thing and a group). It includes a thing held inside a closed container the observer carries, and asking writes nothing (compare export_state()).
Names, using bind_name unless said: an entity the player does not know does not bind; a hidden entity does not bind even when established knowledge names it; a thing below a hidden container does not bind; known_ids itself contains no hidden entity; two known entities sharing a name give ambiguous and no entity_id; ambiguous candidates leave out an unknown or hidden entity that has the same name; every unavailable result is equal whatever the reason; a not-yet-named character does not bind by real name, does bind by the label, and the reverse once named; knowledge that is not established, knowledge not visible to the player (world_only or player_visible false), and storylet knowledge not yet narrated each make nothing known (use an entity that would be known through that item alone); knowledge that is told makes a far entity bind; a connected place binds and an unconnected place does not; an entity created during play in an unconnected place binds; refs give new_ref, and a "newN" name that is not in refs, or with no refs given, does not; new_name_available refuses a hidden entity's name, a shared name, an unknown out-of-scene entity's name, a current unnamed label and a blank name, and allows a free name; bind_name and new_name_available write nothing. Also show the binder on the lighthouse-keeper story (it has few placements: use world.place where you need one). Parametrize where it keeps the tests compact.

TEST-FIRST, two-sided, in this order:
1. Add the new methods and functions as ALLOW-EVERYTHING stubs: matching_ids and perceivable_ids return every entity id (use self.entity_ids()); player_known_entity_ids and known_ids return every entity id; bind_name returns bound to the first matching entity, or to any entity if none matches; new_name_available returns True. Write all the tests. Run the two test files with `--junitxml=RED-allow.xml`. Every must-not test must fail.
2. Change the stubs to REFUSE EVERYTHING: empty results, every bind unavailable, new_name_available False. Run again with `--junitxml=RED-refuse.xml`. Every may test must fail.
In BOTH runs every failure must be a plain assertion failure (or pytest "DID NOT RAISE"): a TypeError, KeyError, IndexError, StopIteration or setup error means a test is broken, so make the test assert first, and rerun that stage.
3. Implement for real. Run your two files and then `... -m pytest -q -p no:cacheprovider -n 4 packages/worldkeeper/tests tests/test_knowledge_projection.py tests/test_reveal_eligibility.py tests/test_architecture_boundaries.py` and save both outputs to GREEN.txt.
Keep RED-allow.xml, RED-refuse.xml, GREEN.txt and NOTES.md (what you decided, anything unclear or that did not hold, what is not covered) in the worktree root. Leave all changes uncommitted.

After your run, an independent check: confirms only added lines in model.py and knowledge.py and no file outside your list; reads your two XML files; runs its own acceptance cases; then reruns YOUR tests about 40 times, each time with one rule above switched off, and requires some test of yours to fail on an assertion every time; runs all Worldkeeper tests and some storygame tests; and runs ruff.
"""

MANIFEST = {
    "run_name": "draft-turn-bridge",
    "workdir": WORK + "/round11",
    "max_parallel": 1,
    "worktrees": True,
    "repo": "/home/bcorfman/dev/freytag-forge",
    "tasks": [
        {
            "key": "e2-name-binding",
            "task_type": "code-feature",
            "engine": "codex",
            "model": "gpt-5.6-luna",
            "engine_args": ["-c", "model_reasoning_effort=medium"],
            "max_attempts": 2,
            "timeout_s": 1500,
            "check_timeout_s": 600,
            "ownership": [
                "packages/worldkeeper/src/worldkeeper/model.py",
                "packages/worldkeeper/tests/test_perceivable.py",
                "storygame/runtime/knowledge.py",
                "storygame/runtime/draft_names.py",
                "tests/test_draft_names.py",
            ],
            "spec": SPEC,
            "check": f"sh {WORK}/grader/e2/check_e2.sh",
            "verified": (
                "A name in a model reply resolves only to something the player can know: hidden, unmet and unknown "
                "things are refused identically, and switching off any one of those rules makes a test fail."
            ),
        }
    ],
}

out = Path(__file__).with_name("round11-manifest.json")
out.write_text(json.dumps(MANIFEST, indent=2) + "\n")
print(out)
