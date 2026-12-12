from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

SCRIPT = Path(__file__).parents[1] / "scripts" / "mutation_gate.py"


def _repo(tmp_path: Path, calc: str, test: str) -> None:
    (tmp_path / "pkg").mkdir()
    (tmp_path / "tests").mkdir()
    (tmp_path / "pkg" / "calc.py").write_text(calc)
    (tmp_path / "tests" / "test_calc.py").write_text(test)
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=tmp_path, check=True)
    subprocess.run(["git", "config", "user.name", "Test"], cwd=tmp_path, check=True)
    subprocess.run(["git", "add", "."], cwd=tmp_path, check=True)
    subprocess.run(["git", "commit", "-qm", "base"], cwd=tmp_path, check=True)


def _run(tmp_path: Path, *extra: str, timeout: float = 20) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--base",
            "HEAD",
            "--tests",
            "tests/test_calc.py",
            "--paths",
            "pkg",
            "--workers",
            "1",
            *extra,
        ],
        cwd=tmp_path,
        text=True,
        capture_output=True,
        timeout=timeout,
        env=env,
    )


def _changed_repo(tmp_path: Path, added: str, test: str) -> None:
    _repo(tmp_path, "def unchanged(n):\n    return n\n", test)
    (tmp_path / "pkg" / "calc.py").write_text("def unchanged(n):\n    return n\n\n" + added)


def _sign_test() -> str:
    return """from pkg.calc import sign


def test_sign():
    assert sign(5) == 5
"""


def _one_survivor_sign_test() -> str:
    return """from pkg.calc import sign


def test_sign():
    assert sign(5) is None
"""


def test_a_condition_no_test_pins_survives(tmp_path: Path) -> None:
    _changed_repo(tmp_path, "def sign(n):\n    if n > 0:\n        return n\n", _sign_test())
    result = _run(tmp_path)
    assert "SURVIVED pkg/calc.py:5 condition-true: n > 0 -> True" in result.stdout
    assert result.stdout.endswith("mutation gate: killed 3, survived 1 of 4\n")
    assert result.returncode == 1


def test_every_mutant_is_killed_when_the_tests_pin_the_behaviour(tmp_path: Path) -> None:
    _changed_repo(
        tmp_path,
        "def sign(n):\n    if n > 0:\n        return n\n",
        """from pkg.calc import sign


def test_sign():
    assert sign(5) == 5
    assert sign(-5) is None
""",
    )
    result = _run(tmp_path)
    assert result.stdout.endswith("mutation gate: killed 4, survived 0 of 4\n")
    assert result.returncode == 0


def test_only_added_lines_are_mutated(tmp_path: Path) -> None:
    _changed_repo(tmp_path, "def added(n):\n    return n + 1\n", "")
    result = _run(tmp_path, "--list")
    assert result.returncode == 0
    assert "pkg/calc.py:5" in result.stdout
    assert "pkg/calc.py:2" not in result.stdout


def test_the_working_tree_is_byte_identical_after_a_run(tmp_path: Path) -> None:
    _changed_repo(tmp_path, "def sign(n):\n    if n > 0:\n        return n\n", _sign_test())
    before_file = (tmp_path / "pkg" / "calc.py").read_bytes()
    before_diff = subprocess.run(["git", "diff"], cwd=tmp_path, check=True, capture_output=True).stdout
    _run(tmp_path)
    assert (tmp_path / "pkg" / "calc.py").read_bytes() == before_file
    assert subprocess.run(["git", "diff"], cwd=tmp_path, check=True, capture_output=True).stdout == before_diff


def test_the_file_is_restored_when_the_gate_is_interrupted(tmp_path: Path) -> None:
    _changed_repo(tmp_path, "def value():\n    return 1\n", "import time\n\ndef test_sleep():\n    time.sleep(30)\n")
    expected = (tmp_path / "pkg" / "calc.py").read_bytes()
    process = subprocess.Popen(
        [sys.executable, str(SCRIPT), "--base", "HEAD", "--tests", "tests/test_calc.py", "--paths", "pkg"],
        cwd=tmp_path,
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
    )
    time.sleep(0.5)
    process.send_signal(signal.SIGTERM)
    assert process.wait(timeout=10) == 130
    assert (tmp_path / "pkg" / "calc.py").read_bytes() == expected


def test_an_exemption_by_file_and_text_is_not_counted(tmp_path: Path) -> None:
    _changed_repo(tmp_path, "def sign(n):\n    if n > 0:\n        return n\n", _sign_test())
    exemption = tmp_path / "exempt.json"
    exemption.write_text(
        json.dumps([{"file": "pkg/calc.py", "text": "n > 0", "reason": "covered by a wider integration check"}])
    )
    result = _run(tmp_path, "--exempt", str(exemption))
    assert "EXEMPT pkg/calc.py:5 condition-true: covered by a wider integration check" in result.stdout
    assert result.returncode == 0
    exemption.write_text(json.dumps([{"file": "pkg/calc.py", "text": "n > 0"}]))
    result = _run(tmp_path, "--exempt", str(exemption))
    assert result.returncode == 2


def test_max_survivors_sets_the_exit_code(tmp_path: Path) -> None:
    _changed_repo(tmp_path, "def sign(n):\n    if n > 0:\n        return n  # nomutate\n", _one_survivor_sign_test())
    assert _run(tmp_path, "--max-survivors", "2").returncode == 0
    assert _run(tmp_path, "--max-survivors", "0").returncode == 1


def test_a_delete_raise_mutant_is_generated_and_killed_by_a_test_that_expects_the_error(tmp_path: Path) -> None:
    test = """import pytest
from pkg.calc import must_fail


def test_fail():
    with pytest.raises(ValueError):
        must_fail()
"""
    _changed_repo(
        tmp_path,
        'def must_fail():\n    raise ValueError("boom")\n',
        test,
    )
    listed = _run(tmp_path, "--list")
    assert "pkg/calc.py:5 delete-raise" in listed.stdout
    result = _run(tmp_path)
    assert result.stdout.endswith("mutation gate: killed 1, survived 0 of 1\n")
    assert result.returncode == 0


def test_a_newline_separator_mutant_changes_a_blank_line_into_one_newline(tmp_path: Path) -> None:
    _changed_repo(
        tmp_path,
        'def join(a, b):\n    return "\\n\\n".join((a, b))\n',
        'from pkg.calc import join\n\ndef test_join():\n    assert join("a", "b") == "a\\n\\nb"\n',
    )
    exact = _run(tmp_path)
    assert exact.returncode == 0
    assert exact.stdout.endswith("mutation gate: killed 2, survived 0 of 2\n")
    (tmp_path / "tests" / "test_calc.py").write_text(
        'from pkg.calc import join\n\ndef test_join():\n    assert "a" in join("a", "b")\n'
    )
    weak = _run(tmp_path)
    assert weak.returncode == 1
    assert "flip-constant" in weak.stdout


def test_mutants_that_do_not_compile_are_skipped(tmp_path: Path) -> None:
    _changed_repo(
        tmp_path,
        'def value():\n    return """a\n\nb"""\n',
        'from pkg.calc import value\n\ndef test_value():\n    assert value() == "a\\n\\nb"\n',
    )
    result = _run(tmp_path)
    assert result.returncode == 0
    assert result.stdout.endswith("mutation gate: killed 2, survived 0 of 2\n")


def test_sampling_keeps_an_evenly_spaced_deterministic_subset(tmp_path: Path) -> None:
    _changed_repo(
        tmp_path,
        "def values(a, b):\n    if a and b:\n        return True\n    return False\n",
        "from pkg.calc import values\n\ndef test_values():\n    assert values(True, True)\n",
    )
    first = _run(tmp_path, "--list", "--max-mutants", "3")
    second = _run(tmp_path, "--list", "--max-mutants", "3")
    assert "sampled 3 of" in first.stdout
    assert first.stdout == second.stdout
    assert len([line for line in first.stdout.splitlines() if line.startswith("pkg/")]) == 3


def test_a_return_none_that_is_already_none_is_not_a_mutant(tmp_path: Path) -> None:
    _changed_repo(tmp_path, "def already_none():\n    return None\n", "")
    result = _run(tmp_path, "--list")
    assert result.returncode == 0
    assert "pkg/calc.py:5 return-none" not in result.stdout


def test_a_returned_bool_constant_gets_a_flip_but_no_return_none(tmp_path: Path) -> None:
    _changed_repo(tmp_path, "def value():\n    return False\n", "")
    result = _run(tmp_path, "--list")
    assert result.returncode == 0
    assert "pkg/calc.py:5 flip-constant" in result.stdout
    assert "pkg/calc.py:5 return-none" not in result.stdout


def test_no_mutant_equals_the_original_text(tmp_path: Path) -> None:
    _changed_repo(
        tmp_path,
        "def values(a, b):\n    if a and b:\n        return False\n    return 1\n",
        "from pkg.calc import values\n\ndef test_values():\n    assert values(True, True) is False\n",
    )
    result = _run(tmp_path)
    assert result.returncode == 1
    survivors = [line for line in result.stdout.splitlines() if line.startswith("SURVIVED ")]
    assert survivors
    for line in survivors:
        original, replacement = line.split(": ", 1)[1].split(" -> ")
        assert original != replacement
