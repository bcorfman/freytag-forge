from storygame.runtime.draft_history import append_records, records_from_log, replace_last_record
from storygame.runtime.draft_record import PieceRecord

MAX_LOG_RECORDS = 400


def rec(**changes) -> PieceRecord:
    value = {
        "line_index": 1,
        "piece_index": 1,
        "command": "Search the room.",
        "scene": "S1",
        "freytag_phase": "exposition",
        "objective_id": "S1",
        "turn_before": 0,
        "turn_after": 1,
        "outcome": "committed",
    }
    value.update(changes)
    return PieceRecord(**value)


def test_the_log_keeps_only_the_newest_records():
    log = ()
    for line_index in range(1, 451):
        log = append_records(log, (rec(line_index=line_index),))

    assert len(log) == MAX_LOG_RECORDS
    assert log[0]["line_index"] == 51
    assert log[-1]["line_index"] == 450


def test_a_log_under_the_cap_keeps_every_record():
    log = append_records((), (rec(line_index=line_index) for line_index in range(1, 11)))

    assert len(log) == 10
    assert [entry["line_index"] for entry in log] == list(range(1, 11))


def test_one_call_with_more_than_the_cap_keeps_the_newest():
    log = append_records((), (rec(line_index=line_index) for line_index in range(1, 451)))

    assert len(log) == MAX_LOG_RECORDS
    assert log[0]["line_index"] == 51
    assert log[-1]["line_index"] == 450


def test_the_next_line_index_still_follows_the_newest_record():
    log = ()
    for line_index in range(1, 451):
        log = append_records(log, (rec(line_index=line_index),))

    assert max(record.line_index for record in records_from_log(log)) + 1 == 451


def test_replace_last_record_still_replaces_only_the_final_entry_on_a_capped_log():
    log = ()
    for line_index in range(1, 451):
        log = append_records(log, (rec(line_index=line_index),))
    replacement = rec(line_index=999)

    replaced = replace_last_record(log, replacement)

    assert len(replaced) == MAX_LOG_RECORDS
    assert replaced[:-1] == log[:-1]
    assert replaced[-1] == {**log[-1], "line_index": 999}
