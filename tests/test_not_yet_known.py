from __future__ import annotations

from pathlib import Path

import pytest
import yaml

import tests.test_request_lists as request_lists
from storygame.runtime.draft_screenplay import BRIEFING_LINES
from storygame.runtime.draft_wire import render_draft
from storygame.runtime.facts import Fact
from storygame.runtime.knowledge import KnowledgeProjector
from storygame.runtime.reveal_eligibility import PLAYER_AUDIENCE
from storygame.runtime.state import RuntimeState
from storygame.story_cli import main
from storygame.story_package.loader import StoryPackageError, _validate_not_yet_known, load_story_package
from storygame.story_source import check_source_tree
from storygame.story_source.compiler import compile_source_tree
from storygame.story_source.convert_reveals import _claim_fields
from storygame.story_source.convert_scene import _claim_record

ROOT = Path(__file__).parents[1]
PACKAGE = load_story_package(ROOT / "data/stories/continuity-initiative")


def _package_with_claims(*claims):
    knowledge = PACKAGE.knowledge.model_copy(update={"knowledge": tuple(claims)})
    return PACKAGE.model_copy(update={"knowledge": knowledge})


def _bare_package():
    return _package_with_claims(
        *(claim.model_copy(update={"not_yet_known": None}) for claim in PACKAGE.knowledge.knowledge)
    )


def _use_package(monkeypatch, package):
    import storygame.runtime.step4_proofs as step4_proofs

    monkeypatch.setattr(step4_proofs, "load_story_package", lambda _root: package)


def _claim(identifier: str, **updates):
    claim = next(item for item in PACKAGE.knowledge.knowledge if item.id == identifier)
    return claim.model_copy(update=updates)


def _payload_with_list():
    payload, _ = request_lists._request(0)
    payload["not_known_yet"] = ["A hidden possibility."]
    return payload


def test_a_claim_without_the_field_adds_no_list(monkeypatch):
    _use_package(monkeypatch, _bare_package())
    payload, _ = request_lists._request(0)
    assert "not_known_yet" not in payload
    assert all(
        line not in payload["instructions"]
        for key in ("not_known_yet", "not_known_yet_opportunity")
        for line in BRIEFING_LINES[key]
    )


def test_the_list_holds_this_scenes_unknown_claims_in_scene_order(monkeypatch):
    claims = list(_bare_package().knowledge.knowledge)
    first = next(index for index, item in enumerate(claims) if item.id == "k_sl_1c_b_r1")
    second = next(index for index, item in enumerate(claims) if item.id == "k_sl_1c_b_r2")
    claims[first] = claims[first].model_copy(update={"not_yet_known": "First unknown possibility."})
    claims[second] = claims[second].model_copy(update={"not_yet_known": "Second unknown possibility."})
    _use_package(monkeypatch, _package_with_claims(*claims))
    payload, _ = request_lists._request(0)
    assert payload["not_known_yet"] == [
        "First unknown possibility.",
        "Second unknown possibility.",
    ]


def test_a_line_two_claims_share_is_listed_once(monkeypatch):
    claims = list(_bare_package().knowledge.knowledge)
    updates = {
        "k_sl_1c_b_r1": "Shared unknown possibility.",
        "k_sl_1c_b_r2": "Shared unknown possibility.",
        "k_bridge_1c_infiltration": "Another unknown possibility.",
    }
    claims = [claim.model_copy(update={"not_yet_known": updates.get(claim.id)}) for claim in claims]
    _use_package(monkeypatch, _package_with_claims(*claims))
    payload, _ = request_lists._request(0)
    assert payload["not_known_yet"] == ["Shared unknown possibility.", "Another unknown possibility."]


def test_the_opportunity_sentence_is_sent_only_with_a_listed_opportunity(monkeypatch):
    bare_package = _bare_package()
    claim = next(item for item in bare_package.knowledge.knowledge if item.id == "k_sl_1a_b_r0")
    package = _package_with_claims(
        *(
            item.model_copy(update={"not_yet_known": "A hidden possibility."}) if item.id == claim.id else item
            for item in bare_package.knowledge.knowledge
        )
    )
    _use_package(monkeypatch, package)
    state = RuntimeState.bootstrap(package)
    state.active_event_ids.update({"SL-1A-E", "SL-1A-F"})
    for reveal_id in ("k_sl_1a_f_r1", "k_sl_1a_f_r3"):
        reveal = PACKAGE.knowledge_indexes.by_id[reveal_id]
        for effect in reveal.establishes:
            state.facts.assert_fact(Fact(predicate=effect.fact_id, subject="story", value=str(effect.value).lower()))
        state.facts.assert_fact(Fact(predicate="knowledge_narrated", subject=reveal_id, value="true"))
        state.fired_event_ids.add(reveal.source.storylet_id)
    projection = KnowledgeProjector().project(state, PLAYER_AUDIENCE, "")
    payload = request_lists.draft_request.build_draft_payload(
        state, command="Inspect the drawer.", projection=projection
    )
    opportunity_line = BRIEFING_LINES["not_known_yet_opportunity"][0]
    assert opportunity_line in payload["instructions"]

    plain_state = RuntimeState.bootstrap(package)
    plain_projection = KnowledgeProjector().project(plain_state, PLAYER_AUDIENCE, "")
    plain_payload = request_lists.draft_request.build_draft_payload(
        plain_state, command="Inspect the room.", projection=plain_projection
    )
    assert opportunity_line not in plain_payload["instructions"]
    assert all(line in plain_payload["instructions"] for line in BRIEFING_LINES["not_known_yet"])


def test_a_known_claim_leaves_the_list(monkeypatch):
    claims = list(PACKAGE.knowledge.knowledge)
    index = next(index for index, item in enumerate(claims) if item.id == "k_scene_1c_entry")
    claims[index] = claims[index].model_copy(update={"not_yet_known": "Already known possibility."})
    _use_package(monkeypatch, _package_with_claims(*claims))
    payload, _ = request_lists._request(0)
    assert "Already known possibility." not in payload.get("not_known_yet", [])


def test_a_claim_from_another_scene_is_not_listed(monkeypatch):
    claim = _claim("k_sl_1a_b_r0", not_yet_known="Another scene possibility.")
    claims = [claim if item.id == claim.id else item for item in PACKAGE.knowledge.knowledge]
    _use_package(monkeypatch, _package_with_claims(*claims))
    payload, _ = request_lists._request(0)
    assert "Another scene possibility." not in payload.get("not_known_yet", [])


def test_the_briefing_never_tells_the_model_to_be_unclear():
    assert BRIEFING_LINES["not_known_yet"] == (
        "NOT KNOWN YET is what nobody here knows yet. Do not say it.",
        "Do not let any character guess it.",
    )
    assert all("unclear" not in line.casefold() for line in BRIEFING_LINES["not_known_yet"])


def test_render_draft_renders_not_known_yet_after_already_shown():
    payload = _payload_with_list()
    payload["already_shown"] = ["Already shown."]
    _system, user = render_draft(payload)
    assert user.index("ALREADY SHOWN:") < user.index("NOT KNOWN YET:")
    assert "NOT KNOWN YET:\n- A hidden possibility." in user


def test_a_line_with_a_blocked_term_is_refused_at_load():
    claim = _claim("k_sl_1c_b_r1", not_yet_known="The code C-118-07 is still hidden.")
    with pytest.raises(StoryPackageError, match=r"k_sl_1c_b_r1.*c-118-07"):
        _validate_not_yet_known(_package_with_claims(claim, *PACKAGE.knowledge.knowledge[1:]))


def test_a_blank_line_is_refused_at_load():
    claim = _claim("k_sl_1c_b_r1", not_yet_known=" ")
    with pytest.raises(StoryPackageError, match="k_sl_1c_b_r1.*blank"):
        _validate_not_yet_known(_package_with_claims(claim, *PACKAGE.knowledge.knowledge[1:]))


def test_a_claims_own_leak_term_in_its_line_is_refused_at_load():
    claim = _claim("k_sl_1a_b_r0", not_yet_known="The memory card is still hidden.")
    with pytest.raises(StoryPackageError, match=r"k_sl_1a_b_r0.*memory card"):
        _validate_not_yet_known(_package_with_claims(claim, *PACKAGE.knowledge.knowledge[1:]))


def test_a_claim_without_leak_terms_loads_with_a_clean_line():
    claim = _claim("k_scene_1a_entry", not_yet_known="A clean possibility remains unknown.")
    _validate_not_yet_known(_package_with_claims(claim, *PACKAGE.knowledge.knowledge[1:]))


def test_the_real_loader_refuses_a_revealing_or_blank_line(tmp_path):
    import shutil

    for line, expected in (("The memory card is still hidden.", "memory card"), (" ", "blank")):
        package = tmp_path / expected
        shutil.copytree(ROOT / "tests/fixtures/continuity_initiative_pre_3c_adoption", package)
        knowledge_path = package / "knowledge.yaml"
        knowledge = yaml.safe_load(knowledge_path.read_text())
        claim = next(item for item in knowledge["knowledge"] if item["id"] == "k_sl_1a_b_r0")
        claim["not_yet_known"] = line
        knowledge_path.write_text(yaml.safe_dump(knowledge, sort_keys=False))
        with pytest.raises(StoryPackageError, match=rf"k_sl_1a_b_r0.*{expected}"):
            load_story_package(package)


def test_a_one_character_line_is_accepted():
    claim = _claim("k_sl_1a_b_r0")
    claim = type(claim).model_validate(claim.model_dump() | {"not_yet_known": "x"})
    package = _package_with_claims(claim, *PACKAGE.knowledge.knowledge[1:])
    restored = type(package).model_validate_json(package.model_dump_json())
    restored_claim = next(item for item in restored.knowledge.knowledge if item.id == claim.id)
    assert restored_claim.not_yet_known == "x"


def test_the_cli_can_set_the_field(tmp_path, monkeypatch):
    import shutil

    source = tmp_path / "source"
    shutil.copytree(ROOT / "data/stories/continuity-initiative/source", source)
    monkeypatch.chdir(source)
    assert main(["set", "claim:k_sl_1a_b_r0.not_yet_known", "A future possibility."]) == 0
    assert "not_yet_known: A future possibility." in (source / "scenes/1A.match.yaml").read_text()


def test_the_field_survives_source_compile_and_the_package_round_trip(tmp_path):
    import shutil

    source = tmp_path / "source"
    shutil.copytree(ROOT / "data/stories/continuity-initiative/source", source)
    monkeypatch = pytest.MonkeyPatch()
    try:
        monkeypatch.chdir(source)
        assert main(["set", "claim:k_sl_1a_b_r0.not_yet_known", "A future possibility."]) == 0
        compiled = compile_source_tree(source)
        claim = next(item for item in compiled.knowledge.knowledge if item.id == "k_sl_1a_b_r0")
        assert claim.not_yet_known == "A future possibility."
        restored = type(compiled).model_validate_json(compiled.model_dump_json())
        restored_claim = next(item for item in restored.knowledge.knowledge if item.id == claim.id)
        assert restored_claim.not_yet_known == claim.not_yet_known

        assert "not_yet_known" in _claim_record(claim)
        assert "not_yet_known" in _claim_fields(claim, {})
        absent = next(item for item in compiled.knowledge.knowledge if item.not_yet_known is None)
        assert "not_yet_known" not in _claim_record(absent)
        assert "not_yet_known" not in _claim_fields(absent, {})

        match_path = source / "scenes/1A.match.yaml"
        match_document = yaml.safe_load(match_path.read_text())
        match_document["claims"]["k_sl_1a_b_r0"]["not_yet_known"] = "The memory card is hidden."
        match_path.write_text(yaml.safe_dump(match_document, sort_keys=False))
        with pytest.raises(Exception, match="not_yet_known"):
            compile_source_tree(source)

        match_document = yaml.safe_load(match_path.read_text())
        match_document["claims"]["k_sl_1a_b_r0"]["not_yet_known"] = ["not a string"]
        match_path.write_text(yaml.safe_dump(match_document, sort_keys=False))
        diagnostics = check_source_tree(source)
        assert any(diagnostic.field == "not_yet_known" for diagnostic in diagnostics)
    finally:
        monkeypatch.undo()


def test_a_listed_line_with_a_blocked_term_is_refused_in_the_request(monkeypatch):
    claim = _claim("k_sl_1c_b_r1", not_yet_known="A future possibility.")
    claims = [claim if item.id == claim.id else item for item in PACKAGE.knowledge.knowledge]
    _use_package(monkeypatch, _package_with_claims(*claims))
    monkeypatch.setattr(
        request_lists.draft_request,
        "contains_blocked",
        lambda text, _blocked: "blocked term" if "future possibility" in text else None,
    )
    with pytest.raises(ValueError, match="not known yet line contains a blocked term: 'blocked term'"):
        request_lists._request(0)
