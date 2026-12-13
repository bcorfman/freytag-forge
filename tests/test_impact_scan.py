from __future__ import annotations

import subprocess
from pathlib import Path

ROOT = Path(__file__).parents[1]
SCRIPT = ROOT / "scripts" / "impact_scan.py"


def _git_repo(tmp_path: Path, source: str, tests: dict[str, str]) -> tuple[Path, str]:
    (tmp_path / "src").mkdir()
    (tmp_path / "tests").mkdir()
    (tmp_path / "src" / "model.py").write_text(source, encoding="utf-8")
    for name, contents in tests.items():
        (tmp_path / "tests" / name).write_text(contents, encoding="utf-8")
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=tmp_path, check=True)
    subprocess.run(["git", "config", "user.name", "Test"], cwd=tmp_path, check=True)
    subprocess.run(["git", "add", "."], cwd=tmp_path, check=True)
    subprocess.run(["git", "commit", "-qm", "base"], cwd=tmp_path, check=True)
    base = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=tmp_path, check=True, capture_output=True, text=True
    ).stdout.strip()
    return tmp_path, base


def _run(repo: Path, *args: str) -> list[str]:
    result = subprocess.run(
        [str(ROOT / ".venv" / "bin" / "python"), str(SCRIPT), *args],
        cwd=repo,
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout.splitlines()


def test_impact_scan_lists_the_tests_that_mention_an_added_name(tmp_path: Path) -> None:
    repo, _ = _git_repo(tmp_path, "class AddedRecord:\n    pass\n", {"test_a.py": "value = AddedRecord\n"})
    (repo / "src" / "model.py").write_text(
        "class AddedRecord:\n    pass\n\ndef new_value():\n    pass\n", encoding="utf-8"
    )

    assert _run(repo, "--files", "src/model.py") == [
        "impact scan: 1 test files mention 1 names",
        "tests/test_a.py: AddedRecord",
        "  1: value = AddedRecord",
    ]


def test_impact_scan_ignores_unchanged_names_when_a_base_is_given(tmp_path: Path) -> None:
    repo, base = _git_repo(tmp_path, "class StableThing:\n    pass\n", {"test_a.py": "StableThing\n"})
    (repo / "src" / "model.py").write_text(
        "class StableThing:\n    pass\n\ndef new_value():\n    pass\n", encoding="utf-8"
    )

    assert _run(repo, "--files", "src/model.py", "--base", base) == ["impact scan: 0 test files mention 0 names"]


def test_impact_scan_prefers_lines_with_a_list_literal(tmp_path: Path) -> None:
    repo, _ = _git_repo(
        tmp_path,
        "class RecordThing:\n    pass\n",
        {"test_a.py": "RecordThing\nitems = [RecordThing, RecordThing]\n"},
    )

    assert _run(repo, "--files", "src/model.py", "--max-lines", "1") == [
        "impact scan: 1 test files mention 1 names",
        "tests/test_a.py: RecordThing",
        "  2: items = [RecordThing, RecordThing]",
    ]


def test_impact_scan_tests_only_prints_sorted_paths(tmp_path: Path) -> None:
    repo, _ = _git_repo(
        tmp_path,
        "class AddedThing:\n    pass\n",
        {"test_z.py": "AddedThing\n", "test_a.py": "AddedThing\n"},
    )

    assert _run(repo, "--files", "src/model.py", "--tests-only") == ["tests/test_a.py", "tests/test_z.py"]


def test_impact_scan_tests_only_ignores_json_fixtures(tmp_path: Path) -> None:
    repo, _ = _git_repo(
        tmp_path,
        "class AddedThing:\n    pass\n",
        {"test_a.py": "AddedThing\n", "fixture.json": '{"value": "AddedThing"}\n'},
    )

    assert _run(repo, "--files", "src/model.py", "--tests-only") == ["tests/test_a.py"]


def test_impact_scan_reports_a_broad_name_once(tmp_path: Path) -> None:
    tests = {f"test_{index:02}.py": "BroadThing\n" for index in range(41)}
    repo, _ = _git_repo(tmp_path, "class BroadThing:\n    pass\n", tests)

    assert _run(repo, "--files", "src/model.py") == [
        "impact scan: 41 test files mention 1 names",
        "broad name: BroadThing (41 files)",
    ]
