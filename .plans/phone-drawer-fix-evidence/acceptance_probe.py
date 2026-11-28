"""Independent acceptance probe for the recent-cue bridge. Run with cwd = a checkout."""
from pathlib import Path
from types import SimpleNamespace as NS

from storygame.runtime.recent_cue import recent_cue_referent_text
from storygame.runtime.state import RuntimeState
from storygame.story_package.loader import load_story_package

package = load_story_package(Path("data/stories/continuity-initiative"))
failures = []


def real(command, reveal_id):
    state = RuntimeState.bootstrap(package)
    state.turn_records = [NS(id="t1", reveal_ids=(reveal_id,), transition_id=None)]
    state.turn_index, state.scene_entered_at_turn = 1, 0
    return recent_cue_referent_text(state, command)


def expect(label, got, want):
    print(f"{'ok  ' if got == want else 'FAIL'} {label}: got {got!r}, want {want!r}")
    if got != want:
        failures.append(label)


PHONE, GAP = "k_sl_1a_j_r1", "k_sl_1a_f_r2"
expect("recorded bag command", real("Search for Josephine's work bag and any clue to where she went.", PHONE), "")
expect("name only", real("Wave to Josephine.", PHONE), "")
expect("shared pronoun only", real("Ask where she went.", PHONE), "")
expect("descriptive word still works", real("Read the text again.", PHONE), "Josephine's phone")
expect("explicit owner already named", real("Check Josephine's phone.", PHONE), "")
expect("gap follow-up", real("Search the gap.", GAP), "drawer")


def entity(eid, name, aliases=()):
    return NS(id=eid, name=name, aliases=tuple(aliases), scoped_aliases=())


def synthetic(command):
    world = NS(
        protagonist_id="bryn",
        locations=(),
        groups=(),
        npcs=(entity("bryn", "Bryn"), entity("orla", "Orla Vale", ("Orla", "the ferrywoman"))),
        items=(entity("lantern", "brass lantern"), entity("satchel", "satchel")),
    )
    record = NS(id="t1", reveal_ids=("r",), transition_id=None)
    entry = NS(delivery_text="Orla's lantern flickers as she hums a tide song.", entity_ids=("lantern",))
    package_ = NS(world=world, knowledge_indexes=NS(by_id={"r": entry}))
    state = NS(package=package_, turn_records=(record,), turn_index=1, scene_entered_at_turn=0)
    return recent_cue_referent_text(state, command)


expect("synthetic possessive name", synthetic("Find Orla's satchel."), "")
expect("synthetic plain name vs possessive", synthetic("Wait for Orla."), "")
expect("synthetic alias role word", synthetic("Greet the ferrywoman."), "")
expect("synthetic pronoun", synthetic("Ask what she wants."), "")
expect("synthetic descriptive word", synthetic("Follow the tide."), "brass lantern")
raise SystemExit(f"{len(failures)} failures: {failures}" if failures else 0)
