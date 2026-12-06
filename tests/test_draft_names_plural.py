from __future__ import annotations

import json

from storygame.runtime.draft_additions import _validate_command_named_additions
from storygame.runtime.draft_fake_model import FakeModel
from storygame.runtime.draft_names import bind_name, new_name_available
from storygame.runtime.draft_reply import Addition
from storygame.runtime.draft_turn import run_draft_line
from storygame.runtime.step4_proofs import _prepare_group
from storygame.runtime.world_model import world_for
from tests.test_draft_additions import addition, reply

COMMAND = "Fold a manuscript page into a paper airplane."


def _state():
    with open(".plans/new-game-plan/step4-run/cases.json") as cases_file:
        group = json.load(cases_file)["m8"]
    return _prepare_group(group, [])


def _crafting_addition(source_name: str) -> Addition:
    return Addition(
        ref="new1",
        name="paper airplane",
        kind="thing",
        parent="Kristin",
        under=False,
        fixed=False,
        description="A paper airplane folded from a manuscript page.",
        role="scenery",
        points_to=None,
        person=None,
        connects_to=(),
        made_from=(source_name,),
    )


def test_still_exact_name_still_binds():
    """Pins exact binding of the plural manuscript-pages name."""
    state = _state()
    world = world_for(state.package, state.facts)

    assert bind_name(state, "manuscript pages").entity_id == "manuscript_pages"
    assert world.name("manuscript_pages") == "manuscript pages"


def test_still_made_from_plural_name_still_passes():
    """Pins the existing accepted crafting form using the exact plural name."""
    state = _state()

    assert _validate_command_named_additions(state, (_crafting_addition("manuscript pages"),), COMMAND) is None


def test_new_singular_name_binds_to_the_plural_thing():
    """Pins singular manuscript-page binding to the plural-named thing."""
    state = _state()

    assert bind_name(state, "manuscript page").entity_id == "manuscript_pages"


def test_new_plural_name_binds_to_the_singular_thing():
    """Pins plural binding to a singular-named scene thing."""
    state = _state()
    world = world_for(state.package, state.facts)
    lake_photograph_ids = world.matching_ids("lake photograph")
    assert len(lake_photograph_ids) == 1
    lake_photograph_id = next(iter(lake_photograph_ids))

    assert bind_name(state, "lake photographs").entity_id == lake_photograph_id
    assert bind_name(state, "lake photograph").entity_id == lake_photograph_id


def test_still_variant_of_an_unknown_thing_stays_unavailable():
    """Pins singular and plural variants of an unknown thing as unavailable."""
    state = _state()

    assert bind_name(state, "stapler").status == "unavailable"
    assert bind_name(state, "staplers").status == "unavailable"


def test_new_new_name_available_refuses_the_singular_of_a_listed_thing():
    """Pins a singular variant of an existing listed name as unavailable."""
    state = _state()

    assert new_name_available(state, "manuscript page") is False


def test_new_made_from_singular_name_passes():
    """Pins crafting validation after a singular source name binds loosely."""
    state = _state()

    assert _validate_command_named_additions(state, (_crafting_addition("manuscript page"),), COMMAND) is None


def test_new_paper_airplane_with_singular_made_from_is_accepted():
    """Pins the full draft turn accepting a paper airplane made from a singular source name."""
    state = _state()
    draft = reply(
        additions=[
            dict(
                addition(
                    name="paper airplane",
                    parent="Kristin",
                ),
                made_from=["manuscript page"],
            )
        ]
    )
    result = run_draft_line(
        state,
        COMMAND,
        FakeModel([{"kind": "draft", "piece": 1, "reply": draft}]),
        repair_used=True,
    )

    assert result.records[0].outcome == "committed"
    world = world_for(state.package, state.facts)
    assert any(world.name(entity_id) == "paper airplane" for entity_id in world.entity_ids())
    assert all(refusal.code != "player_named_creation" for refusal in result.records[0].refusals)
