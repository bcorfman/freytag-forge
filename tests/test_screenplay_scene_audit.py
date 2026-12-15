from __future__ import annotations

from types import SimpleNamespace

import pytest

from scripts import screenplay_scene_audit as audit
from storygame.runtime.draft_request import REQUEST_LIMIT_BYTES


def test_flags_for_each_rule():
    base = dict(
        standing_facts=["The lamp room is here."],
        already_shown=["The door is closed."],
        not_known_yet=["The number under the hooded woman's hood."],
        situation="The lamp room is here.",
        blocked={"forbidden word"},
        a_size=10,
        b_size=10,
        a_trimmed=0,
        b_trimmed=0,
    )
    assert audit.flags_for(**base) == []
    assert audit.flags_for(**{**base, "standing_facts": ["Someone waits here."]}) == ["sub-position"]
    for quote in ('"quoted"', "“quoted", "quoted”"):
        assert audit.flags_for(**{**base, "already_shown": [quote]}) == ["quoted-line"]
    for key in ("standing_facts", "already_shown", "not_known_yet"):
        if key == "standing_facts":
            assert audit.flags_for(**{**base, key: ["forbidden word"], "situation": "forbidden word"}) == ["leak"]
        else:
            assert audit.flags_for(**{**base, key: ["forbidden word"]}) == ["leak"]
    assert audit.flags_for(**{**base, "b_size": REQUEST_LIMIT_BYTES + 1}) == ["size"]
    assert audit.flags_for(**{**base, "b_trimmed": 1}) == ["size"]
    assert audit.flags_for(**{**base, "b_size": REQUEST_LIMIT_BYTES, "b_trimmed": 0}) == []
    assert audit.flags_for(**{**base, "not_known_yet": []}) == ["no-not-known"]
    assert audit.flags_for(
        standing_facts=["Someone waits here.", "forbidden word"],
        already_shown=['He says "wait".'],
        not_known_yet=[],
        situation="Someone waits here.",
        blocked={"forbidden word"},
        a_size=1,
        b_size=REQUEST_LIMIT_BYTES + 1,
        a_trimmed=0,
        b_trimmed=1,
    ) == ["sub-position", "quoted-line", "leak", "size", "no-not-known"]


def test_audit_covers_every_scene():
    groups = audit.audit_groups()
    assert len(groups) == 17
    assert all(group["samples"] == 1 for group in groups)
    assert {(group["story"], group["scene"]) for group in groups} == {
        *(("continuity-initiative", scene) for scene in ("1A", "1B", "1C", "2A", "2B", "2C", "3A", "3B", "3C")),
        ("lighthouse-keeper-discovery", "1A"),
        ("lighthouse-keeper-discovery", "1B"),
    }
    assert groups[-1]["id"] == "S-LH1B-entry"


def _remove_blocks(text: str, headings: tuple[str, ...], baseline: list[str]) -> list[str]:
    result = []
    skipping = False
    for line in text.splitlines():
        if line in headings:
            skipping = True
            continue
        if skipping and not line:
            skipping = False
            if result and result[-1] and result[-1].endswith((".", ":")):
                result.append("")
            continue
        if skipping and line.startswith("- ") and line not in baseline:
            continue
        if skipping and line in baseline:
            result.append(line)
            continue
        if line.endswith(":") and line in {"CHARACTERS:", "THINGS:", "PLACES:"}:
            skipping = False
        if not skipping:
            result.append(line)
    return result


def test_audit_rows_are_a_plus_only_the_new_lines():
    for group in audit.audit_groups():
        row = audit.audit_row(group)
        assert row["error"] is None
        a_lines = row["a_user"].splitlines()
        assert (
            _remove_blocks(row["b_user"], ("STANDING FACTS:", "ALREADY SHOWN:", "NOT KNOWN YET:"), a_lines) == a_lines
        )
        assert [line for line in row["b_system"].splitlines() if line not in audit.BRIEFING_LINES_FLAT] == row[
            "a_system"
        ].splitlines()
        assert audit.audit_row(group)["a_user"] == row["a_user"]
        assert row["not_known_yet"] == audit.not_known_yet_for(group["story"], group["scene"])
        if group["scene"] == "1C" and group["story"] == "continuity-initiative":
            assert "no-not-known" not in row["flags"]
        else:
            assert "no-not-known" in row["flags"]


def test_render_markdown_and_main(tmp_path, capsys, monkeypatch):
    rows = [
        {
            "id": "one",
            "story": "story",
            "scene": "1A",
            "visit": "first",
            "command": "Look.",
            "a_user": "A",
            "b_user": "B",
            "a_system": "AS",
            "b_system": "BS",
            "standing_facts": ["fact"],
            "already_shown": [],
            "not_known_yet": ["unknown"],
            "flags": ["size"],
            "error": None,
        },
        {
            "id": "two",
            "story": "story",
            "scene": "1B",
            "visit": "second",
            "command": "Go.",
            "a_user": "",
            "b_user": "",
            "a_system": "",
            "b_system": "",
            "standing_facts": [],
            "already_shown": ["shown"],
            "not_known_yet": [],
            "flags": ["error"],
            "error": "bad B",
        },
    ]
    expected = (
        "# Screenplay form audit: every scene\n\n"
        "| id | story | scene | visit | command | standing | shown | not known | flags |\n"
        "|---|---|---|---|---|---:|---:|---:|---|\n"
        "| one | story | 1A | first | Look. | 1 | 0 | 1 | size |\n"
        "| two | story | 1B | second | Go. | 0 | 1 | 0 | error |\n\n"
        "## one\n\nCOMMAND: Look.\n\nSTANDING FACTS:\n- fact\n\nALREADY SHOWN:\n\nNOT KNOWN YET:\n- unknown\n\n"
        "## two\n\nCOMMAND: Go.\n\nERROR: bad B\n"
    )
    assert audit.render_markdown(rows) == expected
    assert "none" in audit.render_markdown([{**rows[0], "flags": []}])

    out = tmp_path / "audit.md"
    assert audit.main(["--out", str(out)]) == 0
    assert capsys.readouterr().out == "audit written: 17 rows, 0 errors\n"
    assert out.read_text() == audit.render_markdown([audit.audit_row(group) for group in audit.audit_groups()])

    original = audit.audit_row
    calls = 0

    def failing(group):
        nonlocal calls
        calls += 1
        if calls == 1:
            raise ValueError("broken")
        return original(group)

    monkeypatch.setattr(audit, "audit_row", failing)
    assert audit.main(["--out", str(tmp_path / "error.md")]) == 1
    assert capsys.readouterr().out == "audit written: 17 rows, 1 errors\n"
    with pytest.raises(SystemExit) as error:
        audit.main([])
    assert error.value.code == 2


def test_audit_defensive_paths(monkeypatch):
    group = audit.audit_groups()[0]
    monkeypatch.setattr(audit, "_prepare", lambda _group, _failures: None)
    with pytest.raises(RuntimeError, match="could not prepare"):
        audit.audit_row(group)

    monkeypatch.setattr(audit, "run_draft_line", lambda *_args, **_kwargs: None)
    with pytest.raises(RuntimeError, match="no draft request"):
        audit._run(object(), "Look.", group, None)


def test_audit_model_answers_review_requests(monkeypatch):
    group = audit.audit_groups()[0]
    state = SimpleNamespace(draft_log=({"request_trimmed": 0},))
    seen = []

    def fake_run(_state, _text, model):
        review = model(audit.DraftRequest(kind="review", piece=1, payload={}, handles={}))
        draft = model(audit.DraftRequest(kind="draft", piece=1, payload={}, handles={}))
        seen.extend((review, draft))

    monkeypatch.setattr(audit, "run_draft_line", fake_run)
    monkeypatch.setattr(audit, "render_draft", lambda _payload: ("system", "user"))
    audit._run(state, "Look.", group, None)
    assert seen[0] == audit._review_reply()
    assert isinstance(seen[1], str)
