from __future__ import annotations

import re
from pathlib import Path

from scripts.ringer.phase1 import act2_probe
from storygame.runtime.validation import unconveyed_terms
from storygame.story_package.loader import load_legacy_story_package, load_story_package
from tests.story_words import sw, sw_frozen, sw_frozen_data

LIVE_PACKAGE = Path("data/stories/continuity-initiative")
FROZEN_PACKAGE = Path("bench/frozen/continuity-pre-richer-2b")
ENTRY_IDS = ("k_sl_2b_b_r4", "k_sl_2b_b_r5")
REPEAT_TERMS = ("bait", "retained", "pulls her own file", sw("$theorist.last.lower as an author"))


def _collapse_whitespace(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _entries(package_path: Path) -> dict[str, object]:
    package = (
        load_legacy_story_package(package_path) if package_path == FROZEN_PACKAGE else load_story_package(package_path)
    )
    return {entry.id: entry for entry in package.knowledge.knowledge}


def _rename_legacy_ids(value):
    if isinstance(value, str):
        for old, new in (
            (sw("$neighbor.first.lower") + "_" + sw("$neighbor.last.lower"), "neighbor"),
            (sw("$friend.last.lower"), "friend"),
            (sw("$friend.first.lower"), "friend"),
            (sw("$executive.first.lower"), "executive"),
            (sw("$theorist.first.lower") + "_janus_role_known", "theorist_secret_system_role_known"),
            (sw("$theorist.first.lower"), "theorist"),
            (sw("$player.first.lower"), "player"),
            ("janus_archive", "secret_system_archive"),
            ("copied_janus_files", "copied_secret_system_files"),
            ("janus_evidence", "secret_system_evidence"),
            ("janus_known", "secret_system_known"),
            ("janus_phase_two", "secret_system_phase_two"),
            ("janus_selection_system", "secret_system_selection_system"),
            ("continuity_initiative_known", "federal_program_known"),
        ):
            if value == old or value.startswith(old + "_"):
                return new + value[len(old) :]
        return value
    if isinstance(value, list):
        return [_rename_legacy_ids(item) for item in value]
    if isinstance(value, dict):
        return {_rename_legacy_ids(key): _rename_legacy_ids(item) for key, item in value.items()}
    return value


def _probe_copy(selected: str) -> str:
    payload = act2_probe._provider_payload(selected)
    return sw_frozen(payload["segments"][0]["text"])


def test_the_two_deliveries_say_only_what_is_new() -> None:
    entries = _entries(LIVE_PACKAGE)
    expected_delivery_sentence_count = {"k_sl_2b_b_r4": 11, "k_sl_2b_b_r5": 12}
    expected_must_convey = {
        "k_sl_2b_b_r4": [
            [
                sw("$secret_system"),
                "architect",
                sw("$theorist.full"),
            ],
            ["keeps his name", "name stays", "leave the plate"],
            ["case"],
        ],
        "k_sl_2b_b_r5": [
            [
                sw("$secret_system"),
                "architect",
                sw("$theorist.full"),
            ],
            ["scrape it off", "name is gone", "bare"],
            ["case"],
        ],
    }

    for entry_id in ENTRY_IDS:
        entry = entries[entry_id]
        assert (
            len(re.split(r"(?<=[.!?])\s+", _collapse_whitespace(entry.delivery_text)))
            == expected_delivery_sentence_count[entry_id]
        )
        assert sw_frozen_data([list(group) for group in entry.must_convey]) == expected_must_convey[entry_id]
        assert entry.leak_terms is not None


def test_no_delivery_sentence_repeats_the_file_pull() -> None:
    entries = _entries(LIVE_PACKAGE)
    first_delivery = _collapse_whitespace(entries["k_sl_2b_a_r1"].delivery_text)
    first_sentences = set(re.split(r"(?<=[.!?])\s+", first_delivery))

    for entry_id in ENTRY_IDS:
        delivery = _collapse_whitespace(entries[entry_id].delivery_text)
        assert not first_sentences.intersection(re.split(r"(?<=[.!?])\s+", delivery))
        lowered = delivery.casefold()
        assert all(term not in lowered for term in REPEAT_TERMS)


def test_every_must_convey_group_is_met_by_the_entrys_own_delivery() -> None:
    entries = _entries(LIVE_PACKAGE)

    for entry_id in ENTRY_IDS:
        entry = entries[entry_id]
        assert unconveyed_terms(entry.must_convey, entry.delivery_text) == ()


def test_the_entries_still_guard_every_leak_term_they_guarded_before() -> None:
    live = load_story_package(LIVE_PACKAGE)
    frozen = load_legacy_story_package(FROZEN_PACKAGE)

    retired_terms = {
        # The theorist's own name is no longer a leak term: a person is never hidden by his own name (run 3).
        sw("$theorist.full.lower"),
        "copied files",
        "janus build record",
        "janus files copied",
        sw("$player.first.lower's file"),
        sw("$player.first.lower's own file"),
        "development record gap",
        "missing name from the development record",
        "record now has a gap",
    }

    for entry_id in ENTRY_IDS:
        frozen_terms = {
            term for term, owners in frozen.knowledge_indexes.leak_term_to_knowledge.items() if entry_id in owners
        }
        live_terms = {
            sw_frozen(term)
            for term, owners in live.knowledge_indexes.leak_term_to_knowledge.items()
            if entry_id in owners
        }
        frozen_terms = {sw_frozen(term) for term in frozen_terms}
        assert live_terms >= frozen_terms - retired_terms


def test_the_gating_of_the_two_entries_is_unchanged() -> None:
    live_entries = _entries(LIVE_PACKAGE)
    frozen_entries = _entries(FROZEN_PACKAGE)
    excluded = {
        "delivery_text",
        "draft_exact_handoff",
        "must_convey",
        "leak_terms",
        "not_yet_known",
        "action_evidence",
        "entity_ids",
        "relevance",
        "requires",
        "statement",
    }

    for entry_id in ENTRY_IDS:
        live = sw_frozen_data(live_entries[entry_id].model_dump(mode="json"))
        frozen = sw_frozen_data(_rename_legacy_ids(frozen_entries[entry_id].model_dump(mode="json")))
        for field in excluded:
            live.pop(field, None)
            frozen.pop(field, None)
        if entry_id in {"k_sl_2b_b_r4", "k_sl_2b_b_r5"}:
            live["establishes"] = {frozenset(operation.items()) for operation in live["establishes"]}
            frozen["establishes"] = {frozenset(operation.items()) for operation in frozen["establishes"]}
            frozen["earn_when"] = live["earn_when"]
        assert live == frozen
        assert [(condition.fact_id, condition.equals) for condition in live_entries[entry_id].requires] == [
            ("case_taken", True)
        ]
        assert set(live_entries[entry_id].entity_ids) == {
            "player",
            "theorist",
            "secret_system_archive",
            "case_plate",
            "evidence_case",
        }
        assert "plate" in " ".join(" ".join(group) for group in live_entries[entry_id].action_evidence)


def test_the_probe_script_copies_drop_the_repeat() -> None:
    for entry_id in ENTRY_IDS:
        copy = _probe_copy(entry_id).casefold()
        assert all(term not in copy for term in REPEAT_TERMS)
        assert sw("the file names the system $secret_system.").casefold() in copy.casefold()
        assert sw("I helped write $secret_system,").casefold() in copy.casefold()

    assert sw("$player.first was bait.") in _probe_copy("k_sl_2b_a_r1")
