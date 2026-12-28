from __future__ import annotations

import json

from storygame.runtime.draft_additions import apply_additions
from storygame.runtime.draft_repair import _REASONS
from storygame.runtime.draft_reply import parse_draft_reply
from storygame.runtime.world_model import world_for
from tests.story_words import sw
from tests.test_draft_player_named import addition, reply, run, state_for


def _made_result(command, attempt, additions=(), *, prose=None):
    state = state_for()
    result = run(
        state,
        command,
        [{"kind": "draft", "piece": 1, "reply": reply(prose=prose, attempt=attempt, additions=additions)}],
    )
    return state, result, world_for(state.package, state.facts)


def test_made_thing_with_makes_exists_and_is_held():
    state, result, world = _made_result(
        "Fold a manuscript page into a paper airplane.",
        {"about": ["manuscript pages"], "relocates": [], "makes": ["paper airplane"]},
        [addition("paper airplane", parent=sw("$player.first"), made_from=["manuscript pages"])],
    )
    airplane = world.matching_ids("paper airplane")[0]
    protagonist = state.package.world.protagonist_id
    assert result.records[0].stop is None
    assert world.parent(airplane) == protagonist
    assert world.matching_ids("manuscript pages")
    assert world.can_reach(protagonist, airplane).ok


def test_engine_makes_the_thing_when_the_model_forgets_the_addition():
    state, _, world = _made_result(
        "Fold a manuscript page into a paper airplane.",
        {"about": ["manuscript pages"], "relocates": [], "makes": ["paper airplane"]},
    )
    airplane = world.matching_ids("paper airplane")[0]
    assert world.parent(airplane) == state.package.world.protagonist_id
    assert world.matching_ids("manuscript pages")


def test_engine_fills_made_from_when_the_addition_has_none():
    _, _, world = _made_result(
        "Fold a manuscript page into a paper airplane.",
        {"about": ["manuscript pages"], "relocates": [], "makes": ["paper airplane"]},
        [addition("paper airplane", parent=sw("$player.first"))],
    )
    assert world.matching_ids("paper airplane")


def test_a_torn_strip_is_made_and_the_calendar_stays():
    state, _, world = _made_result(
        "Tear a strip from the wall calendar.",
        {"about": ["wall calendar"], "relocates": [], "makes": ["strip"]},
    )
    strip = world.matching_ids("strip")[0]
    assert world.parent(strip) == state.package.world.protagonist_id
    assert world.matching_ids("wall calendar")


def test_a_named_thing_not_in_makes_is_refused_even_with_made_from():
    _, result, world = _made_result(
        "Put the umbrella by the back door.",
        {"about": ["back door"], "relocates": [], "makes": []},
        [addition("umbrella", parent="kitchen", made_from=["back door"])],
    )
    assert "player_named_creation" in {refusal.code for refusal in result.records[0].refusals}
    assert not world.matching_ids("umbrella")


def test_a_source_out_of_reach_makes_nothing():
    _, _, world = _made_result(
        "Fold the house gate into a paper airplane.",
        {"about": ["house gate"], "relocates": [], "makes": ["paper airplane"]},
    )
    assert not world.matching_ids("paper airplane")


def test_makes_without_a_named_source_makes_nothing():
    _, _, world = _made_result(
        "Fold a paper airplane.",
        {"about": [], "relocates": [], "makes": ["paper airplane"]},
    )
    assert not world.matching_ids("paper airplane")


def test_a_source_that_is_a_person_makes_nothing():
    _, _, world = _made_result(
        sw("Fold $friend.first into a paper airplane."),
        {"about": [sw("$friend.first")], "relocates": [], "makes": ["paper airplane"]},
    )
    assert not world.matching_ids("paper airplane")


def test_makes_listing_an_existing_thing_creates_no_duplicate():
    state = state_for()
    before = world_for(state.package, state.facts).matching_ids("manuscript pages")
    _, _, world = _made_result(
        "Roll the manuscript pages into a tube.",
        {"about": ["manuscript pages"], "relocates": [], "makes": ["manuscript pages"]},
    )
    assert len(world.matching_ids("manuscript pages")) == len(before)
    assert not world.matching_ids("tube")


def test_missing_makes_changes_nothing_for_enrichment():
    _, result, world = _made_result(
        "Look around.",
        {"about": ["workstation"], "relocates": [], "makes": []},
        [addition("loose tile")],
    )
    assert result.records[0].stop is None
    assert world.matching_ids("loose tile")


def test_the_retry_sentence_for_player_named_creation_has_no_made_from_clause():
    assert _REASONS["player_named_creation"] == (
        "The player named that in the command, so do not add it. If it is not here, the attempt fails."
    )


def test_a_dropped_part_name_keeps_the_prose_when_the_thing_was_made():
    bookmark = addition("bookmark", parent=sw("$player.first"))
    bookmark["ref"] = "new2"
    state, result, world = _made_result(
        "Tear a strip from the wall calendar to make a bookmark.",
        {"about": ["wall calendar"], "relocates": [], "makes": ["bookmark"]},
        [
            addition("strip from wall calendar", parent=sw("$player.first")),
            bookmark,
        ],
        prose=sw("$player.first tears a strip from the wall calendar and keeps it as a bookmark."),
    )

    assert world.matching_ids("bookmark")
    assert not world.matching_ids("strip from wall calendar")
    published = result.records[0].text
    assert "keeps it as a bookmark" in published
    assert all(wording not in published for wording in ("finds no", "anywhere", "comes up empty"))


def test_a_dropped_part_is_not_a_source_of_the_thing_made():
    state = state_for()
    bookmark = addition("bookmark", parent=sw("$player.first"), made_from=["strip from wall calendar"])
    bookmark["ref"] = "new2"
    draft_reply = reply(
        prose=sw("$player.first tears a strip from the wall calendar and keeps it as a bookmark."),
        attempt={"about": ["wall calendar"], "relocates": [], "makes": ["bookmark"]},
        additions=[
            addition("strip from wall calendar", parent=sw("$player.first")),
            bookmark,
        ],
    )
    draft_reply["changes"] = [
        {
            "op": "place",
            "thing": "strip from wall calendar",
            "to": sw("$player.first"),
            "by": sw("$player.first"),
        }
    ]

    result = run(
        state,
        "Tear a strip from the wall calendar to make a bookmark.",
        [{"kind": "draft", "piece": 1, "reply": draft_reply}],
    )
    world = world_for(state.package, state.facts)

    assert result.records[0].stop is None
    assert result.records[0].repair is None
    bookmark = world.matching_ids("bookmark")[0]
    protagonist = state.package.world.protagonist_id
    assert world.can_reach(protagonist, bookmark).ok
    assert not world.matching_ids("strip from wall calendar")
    assert "keeps it as a bookmark" in result.records[0].text


def test_a_dropped_named_thing_still_publishes_the_failed_search_line_when_nothing_was_made():
    _, result, world = _made_result(
        "Tear a strip from the wall calendar to make a bookmark.",
        {"about": ["wall calendar"], "relocates": [], "makes": []},
        [addition("strip from wall calendar", parent=sw("$player.first"))],
    )

    published = result.records[0].text
    assert "strip from wall calendar" in published
    assert any(wording in published for wording in ("finds no", "anywhere", "comes up empty"))
    assert "tears a strip" not in published
    assert not world.matching_ids("strip from wall calendar")


def _call_or_none(state, additions, *, command, makes, about):
    try:
        return apply_additions(state, additions, command=command, makes=makes, about=about)
    except ValueError:
        return None


def test_makes_with_an_addition_that_has_no_usable_source_is_refused_not_a_crash():
    command = "Fold the house gate into a paper airplane."
    additions = parse_draft_reply(
        json.dumps(reply(additions=[addition("paper airplane", made_from=["house gate"])]))
    ).additions

    result = _call_or_none(
        state_for(),
        additions,
        command=command,
        makes=["paper airplane"],
        about=["house gate"],
    )

    assert result is not None
    assert result.refusals[0]["code"] == "player_named_creation"
    assert result.made == ()


def test_makes_with_an_addition_and_no_source_at_all_is_refused_not_a_crash():
    command = "Fold a paper airplane."
    additions = parse_draft_reply(json.dumps(reply(additions=[addition("paper airplane")]))).additions

    result = _call_or_none(
        state_for(),
        additions,
        command=command,
        makes=["paper airplane"],
        about=[],
    )

    assert result is not None
    assert result.refusals[0]["code"] == "player_named_creation"
    assert result.made == ()
