import json
import subprocess
from copy import deepcopy
from pathlib import Path

import pytest

import scripts.screenplay_sweep_score as sweep
from scripts.screenplay_sweep_score import (
    line_flags,
    main,
    replies_markdown,
    scene_context,
    scene_totals,
    verdicts,
)
from storygame.runtime.draft_screenplay import blocked_terms_for_state
from storygame.runtime.step4_proofs import _STORY_ROOTS
from storygame.story_package.loader import load_story_package

ROOT = Path(__file__).parents[1]
RUN = ROOT / ".plans/new-game-plan/step4-run"


def _row(tag="X", arm="a", sample=1, *, prose="A clean reply.", outcome="committed"):
    return {
        "case": f"m7-sfj-{tag}",
        "sample": sample,
        "command": "Do the thing.",
        "stop": None,
        "published": "Published reply.",
        "records": [
            {
                "outcome": outcome,
                "refusals": [],
                "dropped_moves": [],
                "draft_prose": prose,
            }
        ],
        "_tag": tag,
        "_arm": arm,
        "tag": tag,
        "arm": arm,
        "committed": outcome == "committed",
        "rejected": outcome == "rejected",
        "refusals": [],
        "dropped_moves": [],
        "leak_terms": [],
        "retell": False,
        "carry_standing": False,
        "carry_shown": False,
    }


def _context(tag="1A"):
    cases = json.loads((RUN / "cases-m7-sfj.json").read_text())
    group = next(group for group in cases["groups"] if group["id"].endswith(f"-{tag}"))
    payloads = [
        json.loads(line)
        for line in (RUN / "dry/m7-sfj/payloads.jsonl").read_text().splitlines()
        if json.loads(line)["case"] == group["id"] and json.loads(line)["sample"] == 1
    ]
    return scene_context(group, payloads[0])


def test_line_flags_each_rule():
    context = _context()
    context["shown"] = ["one two three four five six seven eight nine"]
    context["standing"] = ["alpha beta gamma delta epsilon zeta"]
    package = load_story_package(_STORY_ROOTS["continuity-initiative"])
    row = _row()
    flags = line_flags(row, context, package)
    assert flags["committed"] is True
    assert flags["rejected"] is False
    assert flags["refusals"] == []
    assert flags["dropped_moves"] == []
    assert flags["leak_terms"] == []
    assert flags["retell"] is False
    assert flags["carry_standing"] is False
    assert flags["carry_shown"] is False

    changed = deepcopy(row)
    changed["stop"] = "cap"
    assert line_flags(changed, context, package)["committed"] is False
    changed = deepcopy(row)
    changed["records"][0]["outcome"] = "noncommitted"
    assert line_flags(changed, context, package)["committed"] is False
    changed = deepcopy(row)
    changed["records"][0]["refusals"] = [{"code": "bad_reply"}]
    refusal_flags = line_flags(changed, context, package)
    assert refusal_flags["refusals"] == ["bad_reply"]
    assert refusal_flags["committed"] is False
    changed = deepcopy(row)
    changed["records"][0]["outcome"] = "rejected"
    assert line_flags(changed, context, package)["rejected"] is True
    changed = deepcopy(row)
    changed["records"][0]["dropped_moves"] = [{"person": "Kristin", "target": "x", "reason": "no_such_place"}]
    assert line_flags(changed, context, package)["dropped_moves"] == changed["records"][0]["dropped_moves"]

    blocked = sorted(blocked_terms_for_state(package, context["scene"], context["known_ids"]))
    changed = deepcopy(row)
    changed["records"][0]["draft_prose"] = blocked[0]
    assert line_flags(changed, context, package)["leak_terms"] == [blocked[0]]
    shown = context["shown"] or ["already shown words"]
    changed["records"][0]["draft_prose"] = " ".join(shown[0].split()[:8])
    result = line_flags(changed, context, package)
    assert result["retell"] is True and result["carry_shown"] is True
    changed["records"][0]["draft_prose"] = " ".join(shown[0].split()[:7])
    result = line_flags(changed, context, package)
    assert result["retell"] is False and result["carry_shown"] is True
    changed["records"][0]["draft_prose"] = " ".join(shown[0].split()[:5])
    assert line_flags(changed, context, package)["carry_shown"] is True
    changed["records"][0]["draft_prose"] = " ".join(shown[0].split()[:4])
    assert line_flags(changed, context, package)["carry_shown"] is False
    standing = context["standing"] or ["standing fact words for test"]
    changed["records"][0]["draft_prose"] = " ".join(standing[0].split()[:5])
    assert line_flags(changed, context, package)["carry_standing"] is True
    changed["records"][0]["draft_prose"] = " ".join(standing[0].split()[:4])
    assert line_flags(changed, context, package)["carry_standing"] is False
    proof_row = _row("X", "a")
    proof_row.pop("arm")
    proof_row["proof"] = "m7-sfj"
    assert line_flags(proof_row, context, package)["arm"] == "b"
    proof_row["proof"] = "m7-sfi"
    assert line_flags(proof_row, context, package)["arm"] == "a"
    proof_row["arm"] = "invalid"
    assert line_flags(proof_row, context, package)["arm"] == "a"
    none_lists = deepcopy(row)
    none_lists["records"][0]["refusals"] = None
    none_lists["records"][0]["dropped_moves"] = None
    assert line_flags(none_lists, context, package)["refusals"] == []
    assert line_flags(none_lists, context, package)["dropped_moves"] == []


def test_scene_contexts_from_the_real_sweep():
    cases = json.loads((RUN / "cases-m7-sfj.json").read_text())
    payloads = [json.loads(line) for line in (RUN / "dry/m7-sfj/payloads.jsonl").read_text().splitlines()]
    contexts = [
        scene_context(group, next(p for p in payloads if p["case"] == group["id"] and p["sample"] == 1))
        for group in cases["groups"]
    ]
    assert [context["tag"] for context in contexts] == [group["id"].rsplit("-", 1)[-1] for group in cases["groups"]]
    package = load_story_package(_STORY_ROOTS["continuity-initiative"])
    by_tag = {context["tag"]: context for context in contexts}
    assert "facility gate" not in blocked_terms_for_state(package, "2A", by_tag["2A"]["known_ids"])
    assert "c-118-07" in blocked_terms_for_state(package, "1C", by_tag["1C"]["known_ids"])
    p1c = next(p for p in payloads if p["case"].endswith("-1C") and p["sample"] == 1)
    assert by_tag["1C"]["standing"] == p1c["payload"]["standing_facts"]
    altered = next(group for group in cases["groups"] if group["id"].endswith("-1A"))
    altered_payload = next(p for p in payloads if p["case"] == altered["id"] and p["sample"] == 1)
    altered_payload = {**altered_payload, "payload": {**altered_payload["payload"], "already_shown": ["shown text"]}}
    assert scene_context(altered, altered_payload)["shown"] == ["shown text"]
    for group, context in zip(cases["groups"], contexts, strict=True):
        package = load_story_package(_STORY_ROOTS[group["story"]])
        assert context["pacing_texts"] == [
            realization.text
            for event in package.pacing.events
            if event.scene_id == group["scene"]
            for realization in event.realizations
        ]


def test_totals_and_verdicts():
    a = [_row("X", "a")]
    b = [_row("X", "b")]
    b[0]["rejected"] = True
    totals = scene_totals(a + b)
    assert totals["X"]["a"]["lines"] == 1
    assert verdicts(totals)["X"] == {"pass": False, "reasons": ["new rejection"]}
    b[0]["rejected"] = True
    a[0]["rejected"] = True
    assert verdicts(scene_totals(a + b))["X"]["pass"] is True
    a[0]["rejected"] = False
    b[0]["rejected"] = False
    totals["X"]["b"].update({"leak": 1, "retell": 1})
    totals["X"]["b"]["rejected"] = 0
    assert verdicts(totals)["X"]["reasons"] == ["leak", "retelling"]
    totals["Y"] = {"a": {"lines": 1}, "b": {"lines": 0}}
    assert verdicts(totals)["Y"] == {"pass": False, "reasons": ["no lines"]}
    assert verdicts(totals)["overall"] is False
    assert verdicts({})["overall"] is False
    dropped = _row("Z")
    dropped["records"][0]["dropped_moves"] = [{}, {}]
    dropped["dropped_moves"] = dropped["records"][0]["dropped_moves"]
    another = _row("Z")
    another["records"][0]["dropped_moves"] = [{}]
    another["dropped_moves"] = another["records"][0]["dropped_moves"]
    assert scene_totals([dropped, another])["Z"]["a"]["dropped"] == 3


def test_replies_markdown_exact():
    lines = [_row("X", "a", prose="Words exactly."), _row("X", "b", prose="Other words.")]
    for line in lines:
        line["model_words"] = line["records"][0]["draft_prose"]
    lines[1]["records"][0]["dropped_moves"] = [{"reason": "no_such_place"}]
    lines[1]["dropped_moves"] = lines[1]["records"][0]["dropped_moves"]
    lines[1]["_leak_terms"] = ["secret term"]
    # The scorer derives the leak from the supplied context; this row-shaped check pins the rendering contract.
    lines[1]["leak_terms"] = ["secret term"]
    assert replies_markdown(lines) == (
        "## X\n\n### X a sample 1 (committed)\nCOMMAND: Do the thing.\nMODEL WORDS: Words exactly.\n"
        "PUBLISHED: Published reply.\nDROPPED MOVES: []\nFLAGS: none\n\n"
        "### X b sample 1 (committed)\nCOMMAND: Do the thing.\nMODEL WORDS: Other words.\n"
        'PUBLISHED: Published reply.\nDROPPED MOVES: [{"reason": "no_such_place"}]\nFLAGS: secret term\n'
    )


def test_cli_exact(tmp_path, capsys):
    la, lb = tmp_path / "a.jsonl", tmp_path / "b.jsonl"
    a = _row("1A", "a")
    b = _row("1A", "b")
    a["case"], b["case"] = "M7-sfi-1A", "M7-sfj-1A"
    a["records"][0]["draft_prose"] = b["records"][0]["draft_prose"] = "special words"
    la.write_text(json.dumps(a) + "\n")
    lb.write_text(json.dumps(b) + "\n")
    dry = tmp_path / "payloads.jsonl"
    frozen = (RUN / "dry/m7-sfj/payloads.jsonl").read_text().splitlines()
    sample_two = next(
        json.loads(line) for line in frozen if (item := json.loads(line))["case"] == "M7-sfj-1A" and item["sample"] == 1
    )
    sample_two["sample"] = 2
    sample_two["payload"] = {**sample_two["payload"], "standing_facts": ["special words"]}
    dry.write_text("\n".join(frozen + [json.dumps(sample_two)]) + "\n")
    out = tmp_path / "score.json"
    score_args = ["score", "--out", str(out), "--a", str(la), "--b", str(lb), "--dry-b", str(dry)]
    assert main(score_args) == 0
    assert capsys.readouterr().out == "sweep scored: 2 lines, 1 of 1 scenes pass\n"
    assert json.loads(out.read_text())["verdicts"]["1A"]["pass"] is True
    assert out.read_text() == json.dumps(json.loads(out.read_text()), indent=2, sort_keys=True) + "\n"
    assert all(not line["carry_standing"] for line in json.loads(out.read_text())["lines"])
    replies = tmp_path / "replies.md"
    assert main(["replies", "--out", str(replies), "--a", str(la), "--b", str(lb), "--dry-b", str(dry)]) == 0
    assert capsys.readouterr().out == "sweep replies written: 2 lines\n"
    with pytest.raises(SystemExit) as error:
        main([])
    assert error.value.code == 2
    with pytest.raises(SystemExit) as error:
        main(["score"])
    assert error.value.code == 2
    with pytest.raises(SystemExit) as error:
        main(["replies"])
    assert error.value.code == 2 and "--out" in capsys.readouterr().err
    missing = tmp_path / "missing.jsonl"
    with pytest.raises(SystemExit) as error:
        main(["replies", "--out", str(replies), "--a", str(missing), "--b", str(lb)])
    assert error.value.code == 2 and str(missing) in capsys.readouterr().err
    script_out = tmp_path / "subprocess.md"
    result = subprocess.run(
        [
            str(ROOT / ".venv/bin/python"),
            "scripts/screenplay_sweep_score.py",
            "replies",
            "--out",
            str(script_out),
            "--a",
            str(la),
            "--b",
            str(lb),
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0 and script_out.exists()


def test_scene_context_preparation_failure(monkeypatch):
    monkeypatch.setattr(sweep, "_prepare", lambda group, failures: None)
    group = {"id": "M7-sfj-1A", "story": "continuity-initiative", "scene": "1A"}
    with pytest.raises(ValueError, match="could not prepare M7-sfj-1A"):
        scene_context(group, {"payload": {}})
