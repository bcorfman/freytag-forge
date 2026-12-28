from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from storygame.audit import _markdown, audit_package
from tests.story_source.helpers import compiled_story_copy
from tests.story_words import sw


def _package(tmp_path: Path, *, plot: str = "The house is quiet.", **files: object) -> Path:
    root = tmp_path / "package"
    root.mkdir()
    (root / "plot.md").write_text("## Scene 1A — House\n---\n" + plot, encoding="utf-8")
    defaults = {
        "knowledge.yaml": {"knowledge": [], "scene_frames": []},
        "world.yaml": {"protagonist_id": "player", "npcs": [], "locations": [], "items": []},
        "pacing.yaml": {"scenes": []},
        "storylet-routes.yaml": {"storylets": []},
        "storylets.md": "",
    }
    defaults.update(files)
    for name, value in defaults.items():
        path = root / name
        path.write_text(value if isinstance(value, str) else yaml.safe_dump(value), encoding="utf-8")
    return root


def _checks(report: dict) -> set[str]:
    return {finding["check"] for finding in report["findings"]}


def test_real_package_covers_all_scenes(tmp_path: Path) -> None:
    report = audit_package(compiled_story_copy(tmp_path))
    assert report["scenes"] == ["1A", "1B", "1C", "2A", "2B", "2C", "3A", "3B", "3C"]


def test_unattested_detail_fixture(tmp_path: Path) -> None:
    root = _package(tmp_path, **{"knowledge.yaml": {"knowledge": [{"id": "k", "statement": "A ziggurat."}]}})
    report = audit_package(root)
    assert "unattested_detail" in _checks(report)
    assert "ziggurat" in str(report["findings"])


def _phones(*owners: str) -> dict:
    role_ids = {sw("$friend.first"): "friend", sw("$player.first"): "player"}
    return {"items": [{"id": f"phone_{role_ids[owner]}", "name": f"{owner}'s phone"} for owner in owners]}


def _scene_plot(item_ids: list[str], details: str) -> str:
    return f"scene_id: 1A\nitem_ids: [{', '.join(item_ids)}]\n---\n### Scene 1A.1 — Arrival\n**Details:** {details}\n"


def _owned_findings(root: Path) -> list[dict]:
    return [item for item in audit_package(root)["findings"] if item["check"] == "ambiguous_owned_item"]


def test_two_owned_things_of_one_kind_in_a_scene_are_ambiguous_when_the_owner_is_unnamed(tmp_path: Path) -> None:
    root = _package(
        tmp_path,
        plot=_scene_plot(["phone_friend", "phone_player"], "kitchen floor phone; open drawer; back door"),
        **{"world.yaml": _phones(sw("$friend.first"), sw("$player.first"))},
    )
    matching = _owned_findings(root)
    assert matching and matching[0]["scene_id"] == "1A"
    assert "phone" in matching[0]["detail"]


def test_a_lone_owned_thing_in_a_scene_needs_no_owner_named(tmp_path: Path) -> None:
    root = _package(
        tmp_path,
        plot=_scene_plot(["phone_friend"], "kitchen floor phone; open drawer; back door"),
        **{"world.yaml": _phones(sw("$friend.first"), sw("$player.first"))},
    )
    assert _owned_findings(root) == []


def test_an_owned_thing_in_another_scene_does_not_make_this_scene_ambiguous(tmp_path: Path) -> None:
    plot = (
        _scene_plot(["phone_friend"], "kitchen floor phone; open drawer; back door")
        + "## Scene 1B — Park\n---\nscene_id: 1B\nitem_ids: [phone_player]\n---\n### Scene 1B.1 — Bench\n"
        "**Details:** park bench; a phone; open lawn\n"
    )
    root = _package(tmp_path, plot=plot, **{"world.yaml": _phones(sw("$friend.first"), sw("$player.first"))})
    assert _owned_findings(root) == []


def test_naming_one_owner_in_the_same_unit_settles_it(tmp_path: Path) -> None:
    root = _package(
        tmp_path,
        plot=_scene_plot(
            ["phone_friend", "phone_player"], sw("$friend.first's phone on the kitchen floor; open drawer; back door")
        ),
        **{"world.yaml": _phones(sw("$friend.first"), sw("$player.first"))},
    )
    assert _owned_findings(root) == []


def test_knowledge_statements_use_the_same_scene_rule(tmp_path: Path) -> None:
    knowledge = {
        "knowledge": [{"id": "k", "statement": "The phone rings.", "available_in_scenes": ["1A"]}],
        "scene_frames": [],
    }
    (tmp_path / "both").mkdir()
    (tmp_path / "one").mkdir()
    both = _package(
        tmp_path / "both",
        plot=_scene_plot(["phone_friend", "phone_player"], "back door; open drawer; kitchen floor"),
        **{"world.yaml": _phones(sw("$friend.first"), sw("$player.first")), "knowledge.yaml": knowledge},
    )
    one = _package(
        tmp_path / "one",
        plot=_scene_plot(["phone_friend"], "back door; open drawer; kitchen floor"),
        **{"world.yaml": _phones(sw("$friend.first"), sw("$player.first")), "knowledge.yaml": knowledge},
    )
    assert any(item["detail"].startswith("Knowledge statement") for item in _owned_findings(both))
    assert _owned_findings(one) == []


def test_real_package_has_no_ambiguous_owned_item(tmp_path: Path) -> None:
    report = audit_package(compiled_story_copy(tmp_path))
    assert "ambiguous_owned_item" not in _checks(report)


def test_legacy_and_compiled_reports_match(tmp_path: Path) -> None:
    legacy = audit_package(Path("data/stories/continuity-initiative"))
    compiled = audit_package(compiled_story_copy(tmp_path))
    assert legacy == compiled


@pytest.mark.parametrize(
    ("plot", "files", "expected_finding"),
    [
        pytest.param(
            "The phone remains on the floor undamaged.",
            {"knowledge.yaml": {"scene_frames": [{"scene_id": "1A", "situation": "The phone is facedown."}]}},
            "frame_beat_conflict",
            id="frame_conflict_fixture",
        ),
        pytest.param(
            "### Scene 1A.1 — One\nA.\n### Scene 1A.2 — Two\nB.",
            {"pacing.yaml": {"scenes": [{"scene_id": "1A", "handoff_after_turns": 1}]}},
            "beats_without_turns",
            id="beats_without_turns_fixture",
        ),
    ],
)
def test_audit_reports_inconsistent_scene_structure(
    tmp_path: Path, plot: str, files: dict[str, object], expected_finding: str
) -> None:
    root = _package(tmp_path, plot=plot, **files)
    assert expected_finding in _checks(audit_package(root))


def test_absent_speaker_fixture(tmp_path: Path) -> None:
    root = _package(
        tmp_path,
        plot=sw("participant_ids: [friend]\n$friend.first is missing."),
        **{"world.yaml": {"protagonist_id": "player", "npcs": [{"id": "friend", "name": sw("$friend.first")}]}},
    )
    assert "absent_speaker" in _checks(audit_package(root))


def test_overprojection_fixture(tmp_path: Path) -> None:
    storylets = """### SL-1A-A — Early
**Source beats:** [Early](plot.md#scene-1a1--early)
**Pacing window**
- earliest: `turn 0`
- latest: `turn 1`

### SL-1A-B — Late
**Source beats:** [Early](plot.md#scene-1a1--early)
**Pacing window**
- earliest: `turn 2`
- latest: `turn 2`
"""
    routes = {
        "storylets": [
            {"id": "SL-1A-A", "activation": {"pacing": {"earliest_turn": 0}}},
            {"id": "SL-1A-B", "activation": {"pacing": {"earliest_turn": 2}}},
        ]
    }
    root = _package(
        tmp_path,
        plot="### Scene 1A.1 — Early\nA beat.",
        **{"storylets.md": storylets, "storylet-routes.yaml": routes},
    )
    assert "beat_overprojection" in _checks(audit_package(root))


def test_prompt_hygiene_fixture(tmp_path: Path) -> None:
    root = _package(tmp_path, plot='entry_text: "hello\\n\\n"\nA house.')
    assert "prompt_hygiene" in _checks(audit_package(root))


def test_markdown_report_is_grouped_by_scene(tmp_path: Path) -> None:
    root = _package(tmp_path)
    markdown = _markdown(audit_package(root))
    assert markdown.index("## Scene 1A") < markdown.index("No findings.")


def test_concrete_detail_filter_keeps_blood_and_drops_abstractions(tmp_path: Path) -> None:
    root = _package(
        tmp_path,
        **{
            "knowledge.yaml": {
                "knowledge": [
                    {"id": "physical", "statement": "Blood stains the floor."},
                    {"id": "abstract", "statement": "Deliberate doubt proves the solution is a match."},
                ]
            }
        },
    )
    findings = audit_package(root)["findings"]
    assert any("blood" in item["detail"] for item in findings)
    assert not any(word in str(findings) for word in ("deliberate", "doubt", "solution", "match"))


def test_package_prompt_finding_is_emitted_once(tmp_path: Path) -> None:
    runtime = tmp_path.parent.parent.parent / "storygame" / "runtime" / "cloudflare.py"
    del runtime
    root = _package(tmp_path)
    findings = audit_package(root)["findings"]
    prompt_findings = [item for item in findings if "boilerplate" in item["detail"]]
    assert len(prompt_findings) <= 1


def test_present_protagonist_and_authored_participant_are_not_absent(tmp_path: Path) -> None:
    root = _package(
        tmp_path,
        plot=sw(
            "participant_ids: [player, theorist]\n$theorist.first meets $player.first and help"
            "s her; $theorist.first is not missing."
        ),
        **{
            "world.yaml": {
                "protagonist_id": "player",
                "npcs": [
                    {"id": "player", "name": sw("$player.first")},
                    {"id": "theorist", "name": sw("$theorist.first")},
                ],
            }
        },
    )
    assert "absent_speaker" not in _checks(audit_package(root))
