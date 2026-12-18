from __future__ import annotations

import json
import os
import re
import shutil
import signal
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from scripts.mutation_gate import (
    Mutant,
    _failed_test_ids,
    _pre_run_tests,
    _run_parallel,
    default_baseline_workers,
    default_jobs,
    derive_timeout,
)
from scripts.mutation_gate import (
    TestResult as _TestResult,
)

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


def _run_with_env(
    tmp_path: Path, *extra: str, env: dict[str, str] | None = None, timeout: float = 20
) -> subprocess.CompletedProcess[str]:
    combined = os.environ.copy()
    combined["PYTHONDONTWRITEBYTECODE"] = "1"
    if env:
        combined.update(env)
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
            *extra,
        ],
        cwd=tmp_path,
        text=True,
        capture_output=True,
        timeout=timeout,
        env=combined,
    )


def _run_test_paths(
    tmp_path: Path, tests: list[str], *extra: str, timeout: float = 20
) -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return subprocess.run(
        [
            sys.executable,
            str(SCRIPT),
            "--base",
            "HEAD",
            "--tests",
            *tests,
            "--paths",
            "pkg",
            "--jobs",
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
    assert sign(5) == 5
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


def test_the_real_tree_is_never_written_while_mutants_run(tmp_path: Path) -> None:
    calc = tmp_path / "pkg" / "calc.py"
    real_path = str(calc)
    original = "def unchanged(n):\n    return n\n\ndef value():\n    return 1\n"
    _changed_repo(
        tmp_path,
        "def value():\n    return 1\n",
        f"from pathlib import Path\n\n\ndef test_real_tree_is_unchanged():\n"
        f"    assert Path({real_path!r}).read_text() == {original!r}\n",
    )
    result = _run(tmp_path, "--jobs", "2")
    assert result.returncode == 1
    assert result.stdout.endswith("mutation gate: killed 0, survived 2 of 2\n")
    assert calc.read_text() == original


def test_jobs_run_mutants_at_the_same_time(tmp_path: Path, monkeypatch) -> None:
    timestamps = tmp_path / "timestamps.txt"
    test = f"""import time
from pkg.calc import value


def test_value():
    start = time.time()
    with open({str(timestamps)!r}, "a") as file:
        file.write(f"{{start}} start\\n")
    time.sleep(0.1)
    with open({str(timestamps)!r}, "a") as file:
        file.write(f"{{time.time()}} end\\n")
    value()
"""
    _changed_repo(tmp_path, "def value():\n    1 + 2\n", test)

    import scripts.mutation_gate as gate

    mutants = [
        Mutant("pkg/calc.py", 2, 5, "constant", 17, 18, "1", "2"),
        Mutant("pkg/calc.py", 2, 9, "constant", 21, 22, "2", "1"),
    ]

    def run(jobs: int) -> subprocess.CompletedProcess[str]:
        baseline_pending = True

        def fake_run_pytest(root, tests, workers, timeout):
            nonlocal baseline_pending
            if baseline_pending:
                baseline_pending = False
                return gate.TestResult(0, "")
            with open(timestamps, "a") as file:
                file.write(f"{time.time()} start\n")
            time.sleep(0.1)
            with open(timestamps, "a") as file:
                file.write(f"{time.time()} end\n")
            return gate.TestResult(1, "")

        monkeypatch.setattr(gate, "_run_pytest", fake_run_pytest)

        def fake_run_mutant(*args):
            with open(timestamps, "a") as file:
                file.write(f"{time.time()} start\n")
            time.sleep(0.2)
            with open(timestamps, "a") as file:
                file.write(f"{time.time()} end\n")
            return gate.TestResult(1, "")

        monkeypatch.setattr(gate, "_run_mutant", fake_run_mutant)
        _results, baseline, *_ = gate._run_parallel(tmp_path, mutants, ["tests/test_calc.py"], 1, jobs, 10, 10, 1)
        assert baseline.returncode == 0
        return subprocess.CompletedProcess([], 1)

    parallel_start = time.monotonic()
    parallel = run(2)
    parallel_elapsed = time.monotonic() - parallel_start
    assert parallel.returncode == 1
    assert parallel_elapsed < 4.0
    lines = timestamps.read_text().splitlines()
    starts = [float(line.split()[0]) for line in lines if line.endswith("start")]
    ends = [float(line.split()[0]) for line in lines if line.endswith("end")]
    assert max(starts[1:]) < min(ends[1:])
    timestamps.write_text("")
    serial_start = time.monotonic()
    serial = run(1)
    serial_elapsed = time.monotonic() - serial_start
    assert serial.returncode == 1
    assert serial_elapsed >= 0.35
    serial_lines = timestamps.read_text().splitlines()
    serial_events = [(float(line.split()[0]), line.endswith("start")) for line in serial_lines]
    assert serial_events[1][0] <= serial_events[2][0]


def test_results_are_identical_for_one_and_for_many_jobs(tmp_path: Path) -> None:
    _changed_repo(tmp_path, "def sign(n):\n    if n > 0:\n        return n\n", _sign_test())
    one = _run(tmp_path, "--jobs", "1")
    many = _run(tmp_path, "--jobs", "3")
    assert one.returncode == many.returncode
    assert one.stdout.splitlines()[-1] == many.stdout.splitlines()[-1]
    assert one.stderr == many.stderr


def test_the_scratch_copies_are_removed_after_a_run_and_after_an_interrupt(tmp_path: Path) -> None:
    _changed_repo(tmp_path, "def value():\n    return 1\n", "import time\n\ndef test_sleep():\n    time.sleep(30)\n")
    scratch_parent = tmp_path / "scratch-parent"
    scratch_parent.mkdir()
    result = _run_with_env(
        tmp_path, "--jobs", "2", "--baseline-timeout", "1", "--timeout", "1", env={"TMPDIR": str(scratch_parent)}
    )
    assert result.returncode == 2
    assert not list(scratch_parent.glob("mutgate.*"))
    process = subprocess.Popen(
        [sys.executable, str(SCRIPT), "--base", "HEAD", "--tests", "tests/test_calc.py", "--paths", "pkg"],
        cwd=tmp_path,
        env={**os.environ, "TMPDIR": str(scratch_parent), "PYTHONDONTWRITEBYTECODE": "1"},
    )
    time.sleep(0.5)
    process.send_signal(signal.SIGTERM)
    assert process.wait(timeout=10) == 130
    assert not list(scratch_parent.glob("mutgate.*"))


def test_list_does_not_require_tests(tmp_path: Path) -> None:
    _changed_repo(tmp_path, "def value():\n    return 1\n", "")
    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--base", "HEAD", "--paths", "pkg", "--list"],
        cwd=tmp_path,
        text=True,
        capture_output=True,
        check=False,
    )
    assert result.returncode == 0
    assert "pkg/calc.py:5" in result.stdout


def test_a_failing_baseline_aborts_with_exit_2_and_no_killed_line(tmp_path: Path) -> None:
    _changed_repo(
        tmp_path,
        "def value():\n    return 1\n",
        "from pkg.calc import value\n\n\ndef test_value():\n    assert value() == 2\n",
    )
    result = _run(tmp_path)
    assert result.returncode == 2
    assert (
        "baseline failed: the tests do not pass without any mutation, so no mutant result can be trusted"
        in result.stdout
    )
    assert "mutation gate: killed" not in result.stdout


def test_a_data_file_outside_the_package_is_available_in_the_scratch_copy(tmp_path: Path) -> None:
    _changed_repo(
        tmp_path,
        "from pathlib import Path\n\n\ndef value():\n"
        '    if Path("docs/data.txt").read_text() == "data" and Path(".plans/x.json").read_text() == "plan":\n'
        "        return 2\n"
        "    return 3\n",
        "from pathlib import Path\nfrom pkg.calc import value\n\n\ndef test_files_are_available():\n"
        '    assert Path("docs/data.txt").read_text() == "data"\n'
        '    assert Path(".plans/x.json").read_text() == "plan"\n',
    )
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "data.txt").write_text("data")
    (tmp_path / ".plans").mkdir()
    (tmp_path / ".plans" / "x.json").write_text("plan")
    subprocess.run(["git", "add", "docs/data.txt", ".plans/x.json"], cwd=tmp_path, check=True)
    subprocess.run(["git", "commit", "-qm", "fixtures"], cwd=tmp_path, check=True)

    weak = _run(tmp_path)
    assert weak.returncode == 1
    assert "SURVIVED pkg/calc.py" in weak.stdout

    (tmp_path / "tests" / "test_calc.py").write_text(
        "from pathlib import Path\nfrom pkg.calc import value\n\n\ndef test_files_are_available():\n"
        '    assert Path("docs/data.txt").read_text() == "data"\n'
        '    assert Path(".plans/x.json").read_text() == "plan"\n'
        "    assert value() == 2\n"
        "\n\ndef test_other_data_is_handled(monkeypatch):\n"
        "    original_read_text = Path.read_text\n"
        '    monkeypatch.setattr(Path, "read_text", lambda path: "other"\n'
        '        if path.name == "data.txt" else original_read_text(path))\n'
        "    assert value() == 3\n"
        "\n\ndef test_other_plan_is_handled(monkeypatch):\n"
        "    original_read_text = Path.read_text\n"
        '    monkeypatch.setattr(Path, "read_text", lambda path: "other"\n'
        '        if path.name == "x.json" else original_read_text(path))\n'
        "    assert value() == 3\n"
    )
    strong = _run(tmp_path)
    assert strong.returncode == 0
    assert "survived 0 of" in strong.stdout
    assert strong.stdout.splitlines()[-1].startswith("mutation gate: killed ")


def test_a_mutant_that_breaks_the_import_counts_as_killed(tmp_path: Path) -> None:
    _changed_repo(
        tmp_path,
        "def value():\n    if False:\n        import definitely_missing\n    return 1\n",
        "from pkg.calc import value\n\n\ndef test_value():\n    assert value() == 1\n",
    )
    result = _run(tmp_path)
    assert result.returncode == 0
    assert result.stdout.splitlines()[-1].startswith("mutation gate: killed ")
    assert "survived 0 of" in result.stdout


def test_pytest_exit_code_other_than_1_is_an_error_not_a_kill(tmp_path: Path) -> None:
    _changed_repo(
        tmp_path,
        "from pathlib import Path\n\nVALUE = 1\nif VALUE == 2:  # nomutate\n"
        '    Path("marker").write_text("created")  # nomutate\n\n\ndef value():\n'
        "    return VALUE  # nomutate\n",
        "from pkg.calc import value\n\nvalue()\n\n\ndef test_value():\n    assert value() == 1\n",
    )
    (tmp_path / "conftest.py").write_text(
        "from pathlib import Path\nimport pytest\n\n\ndef pytest_collection_modifyitems(session, config, items):\n"
        '    if Path("marker").exists():\n'
        '        Path("marker").unlink()\n'
        '        pytest.exit("boom", returncode=3)\n'
    )
    subprocess.run(["git", "add", "conftest.py"], cwd=tmp_path, check=True)
    subprocess.run(["git", "commit", "-qm", "conftest"], cwd=tmp_path, check=True)
    result = _run(tmp_path)
    assert result.returncode == 2
    assert "ERROR pkg/calc.py:" in result.stdout
    assert "mutation gate: killed 0, survived 0 of 1" not in result.stdout
    assert "errors 1 of 1" in result.stdout


def test_a_baseline_slower_than_the_old_default_timeout_still_passes(tmp_path: Path) -> None:
    _changed_repo(
        tmp_path,
        "def value():\n    return 1\n",
        "import time\nfrom pkg.calc import value\n\n\ndef test_value():\n"
        "    time.sleep(1.5)\n    assert value() == 1\n",
    )
    result = _run(tmp_path, "--min-timeout", "1", "--max-mutants", "1", timeout=20)
    assert result.returncode == 0
    assert re.search(r"baseline passed in \d+\.\d s with \d+ workers; mutant timeout \d+ s; \d+ jobs", result.stdout)


def test_a_baseline_timeout_is_reported_as_a_timeout_not_a_failure(tmp_path: Path) -> None:
    _changed_repo(
        tmp_path,
        "def value():\n    return 1\n",
        "import time\n\n\ndef test_value():\n    time.sleep(3)\n",
    )
    result = _run(tmp_path, "--baseline-timeout", "1", timeout=8)
    assert result.returncode == 2
    assert "baseline timed out after 1 s" in result.stdout
    assert "baseline failed" not in result.stdout
    assert "mutation gate: killed" not in result.stdout


def test_a_failing_baseline_always_prints_the_tail_of_its_output(tmp_path: Path) -> None:
    _changed_repo(
        tmp_path,
        "def value():\n    return 1\n",
        "from pkg.calc import value\n\n\ndef test_value():\n"
        "    assert value() == 2, 'baseline tail assertion message'\n",
    )
    result = _run(tmp_path)
    assert result.returncode == 2
    assert result.stdout.index("baseline failed") < result.stdout.index("baseline tail assertion message")


def test_an_explicit_timeout_overrides_the_derived_one(tmp_path: Path) -> None:
    _changed_repo(
        tmp_path,
        "def value():\n    return 1\n",
        "from pkg.calc import value\n\n\ndef test_value():\n    assert value() == 1\n",
    )
    result = _run(tmp_path, "--timeout", "2", "--min-timeout", "30")
    assert result.returncode == 0
    assert "baseline passed in" in result.stdout
    assert "mutant timeout 2 s" in result.stdout


def test_test_paths_run_in_the_order_given(tmp_path: Path) -> None:
    order = tmp_path / "order.txt"
    _changed_repo(
        tmp_path,
        "def value(n):\n    if n > 0:\n        return 1\n    return 0\n",
        f"from pkg.calc import value\n\ndef test_first():\n"
        f"    with open({str(order)!r}, 'a') as file:\n"
        "        file.write('first\\n')\n    assert value(1) == 1\n",
    )
    (tmp_path / "tests" / "test_second.py").write_text(
        f"from pkg.calc import value\n\ndef test_second():\n"
        f"    with open({str(order)!r}, 'a') as file:\n"
        "        file.write('second\\n')\n    assert value(-1) == 0\n"
    )
    subprocess.run(["git", "add", "tests/test_second.py"], cwd=tmp_path, check=True)
    subprocess.run(["git", "commit", "-qm", "second test"], cwd=tmp_path, check=True)
    result = _run_test_paths(tmp_path, ["tests/test_calc.py", "tests/test_second.py"])
    assert result.returncode == 0
    lines = order.read_text().splitlines()
    assert set(lines[:2]) == {"first", "second"}
    assert "mutation gate: killed" in result.stdout


def test_the_default_jobs_is_half_the_cores_and_copies_match_the_jobs_used(tmp_path: Path, monkeypatch) -> None:
    _repo(tmp_path, "def value():\n    return 1\n", "")
    assert default_jobs(16) == 8
    assert default_jobs(1) == 1
    assert default_jobs(3) == 1
    assert default_baseline_workers(16) == 8
    mutants = [
        Mutant("pkg/calc.py", 1, 0, "test", 0, 0, "", ""),
        Mutant("pkg/calc.py", 2, 0, "test", 0, 0, "", ""),
    ]
    copied: list[Path] = []
    monkeypatch.setattr(
        "scripts.mutation_gate._copy_paths_from_names", lambda root, destination, paths: copied.append(destination)
    )
    monkeypatch.setattr("scripts.mutation_gate._run_pytest", lambda root, tests, workers, timeout: _TestResult(0, ""))
    monkeypatch.setattr(
        "scripts.mutation_gate._run_mutant", lambda root, mutant, tests, workers, timeout: _TestResult(0, "")
    )
    _run_parallel(tmp_path, mutants, [], 1, 4, 10, 1, 1)
    assert len(copied) == 2


def test_the_baseline_runs_under_xdist_and_the_line_reports_workers_and_jobs(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    _repo(tmp_path, "def value():\n    return 1\n", "")
    mutant = Mutant("pkg/calc.py", 1, 0, "test", 0, 0, "", "")
    monkeypatch.setattr("scripts.mutation_gate.default_baseline_workers", lambda: 8)
    monkeypatch.setattr("scripts.mutation_gate._copy_paths_from_names", lambda root, destination, paths: None)
    calls: list[int] = []

    def run_pytest(root, tests, workers, timeout):
        calls.append(workers)
        return _TestResult(0, "")

    monkeypatch.setattr("scripts.mutation_gate._run_pytest", run_pytest)
    monkeypatch.setattr("scripts.mutation_gate._run_mutant", lambda *args: _TestResult(0, ""))
    _run_parallel(tmp_path, [mutant], [], 1, 1, 10, 1, 1)
    assert calls == [8]
    assert re.search(
        r"baseline passed in \d+\.\d s with \d+ workers; mutant timeout \d+ s; \d+ jobs",
        capsys.readouterr().out,
    )


def test_the_mutant_timeout_scales_with_baseline_workers() -> None:
    assert derive_timeout(10.0, 4, 30) == 120
    assert derive_timeout(0.5, 8, 30) == 30
    assert derive_timeout(1.1, 3, 5) == 10


def test_failed_test_ids_come_from_the_short_summary_lines() -> None:
    output = """FAILED tests/test_calc.py::test_late - assert 1 == 2
PASSED tests/test_calc.py::test_ok
FAILED tests/test_calc.py::test_late - repeated
FAILED tests/test_calc.py::test_other
"""
    assert _failed_test_ids(output) == [
        "tests/test_calc.py::test_late",
        "tests/test_calc.py::test_other",
    ]


def test_a_second_mutant_caught_by_the_same_test_skips_the_full_run(tmp_path: Path, monkeypatch) -> None:
    test = "from pkg.calc import value\n\n\ndef test_value():\n    assert value() == 1\n"
    _repo(
        tmp_path,
        "def value():\n    return 1\n",
        test,
    )
    source = (tmp_path / "pkg" / "calc.py").read_bytes()
    start = source.index(b"1")
    mutants = [
        Mutant("pkg/calc.py", 2, 11, "constant", start, start + 1, "1", "2"),
        Mutant("pkg/calc.py", 2, 11, "constant", start, start + 1, "1", "3"),
    ]
    calls: list[list[str]] = []
    import scripts.mutation_gate as gate

    real_run_pytest = gate._run_pytest

    def record(root, tests, workers, timeout):
        calls.append(tests)
        return real_run_pytest(root, tests, workers, timeout)

    monkeypatch.setattr(gate, "_run_pytest", record)
    results, _, _, _, _, _ = _run_parallel(tmp_path, mutants, ["tests/test_calc.py"], 1, 1, 10, 10, 1)
    assert all(result and result.returncode == 1 for result in results.values())
    assert calls.count(["tests/test_calc.py"]) == 2
    assert any(call == ["tests/test_calc.py::test_value"] for call in calls)


def test_a_survivor_still_runs_the_full_list_after_a_pre_run(tmp_path: Path, monkeypatch) -> None:
    test = "from pkg.calc import value\n\n\ndef test_value():\n    assert value() == 1\n"
    _repo(
        tmp_path,
        "def value():\n    return 1\n",
        test,
    )
    source = (tmp_path / "pkg" / "calc.py").read_bytes()
    start = source.index(b"1")
    mutants = [
        Mutant("pkg/calc.py", 2, 11, "constant", start, start + 1, "1", "2"),
        Mutant("pkg/calc.py", 2, 11, "constant", start, start + 1, "1", "1"),
    ]
    import scripts.mutation_gate as gate

    monkeypatch.setattr(gate, "default_baseline_workers", lambda: 1)
    results, _, _, _, _, _ = _run_parallel(tmp_path, mutants, ["tests/test_calc.py"], 1, 1, 10, 10, 1)
    assert results[mutants[0]].returncode == 1
    assert results[mutants[1]].returncode == 0
    reported = tmp_path / "reported"
    reported.mkdir()
    _changed_repo(reported, "def sign(n):\n    if n > 0:\n        return n\n", _sign_test())
    gate_result = _run(reported, "--max-mutants", "4")
    assert "SURVIVED pkg/calc.py" in gate_result.stdout
    assert gate_result.returncode == 1


def test_a_pre_run_that_does_not_fail_falls_back_to_the_full_list(tmp_path: Path, monkeypatch) -> None:
    test = "from pkg.calc import value\n\n\ndef test_value():\n    assert value() == 1\n"
    _repo(
        tmp_path,
        "def value():\n    return 1\n",
        test,
    )
    mutant = Mutant("pkg/calc.py", 2, 11, "constant", 25, 26, "1", "2")
    import scripts.mutation_gate as gate

    calls: list[list[str]] = []
    outcomes = iter([_TestResult(0, ""), _TestResult(2, ""), _TestResult(None, "")])

    def record(root, tests, workers, timeout):
        calls.append(tests)
        return next(outcomes)

    monkeypatch.setattr(gate, "_run_pytest", record)
    results, _, _, _, _, _ = _run_parallel(tmp_path, [mutant], ["tests/test_calc.py"], 1, 1, 10, 10, 1)
    assert results[mutant] == _TestResult(2, "")
    assert calls == [["tests/test_calc.py"], ["tests/test_calc.py"]]


def test_first_tests_are_tried_before_the_full_list_for_the_very_first_mutant(tmp_path: Path, monkeypatch) -> None:
    test = "from pkg.calc import value\n\n\ndef test_value():\n    assert value() == 1\n"
    _repo(tmp_path, "def value():\n    return 1\n", test)
    source = (tmp_path / "pkg" / "calc.py").read_bytes()
    start = source.index(b"1")
    mutant = Mutant("pkg/calc.py", 2, 11, "constant", start, start + 1, "1", "2")
    import scripts.mutation_gate as gate

    calls: list[list[str]] = []
    real_run_pytest = gate._run_pytest

    def record(root, tests, workers, timeout):
        calls.append(tests)
        return real_run_pytest(root, tests, workers, timeout)

    monkeypatch.setattr(gate, "_run_pytest", record)
    results, _, _, _, _, _ = _run_parallel(
        tmp_path,
        [mutant],
        ["tests/test_calc.py"],
        1,
        1,
        10,
        10,
        1,
        ["tests/test_calc.py::test_value"],
    )
    assert calls[1] == ["tests/test_calc.py::test_value"]
    assert calls.count(["tests/test_calc.py"]) == 1
    assert results[mutant] and results[mutant].returncode == 1


def test_first_tests_that_do_not_kill_fall_back_to_the_full_list(tmp_path: Path, monkeypatch) -> None:
    test = "from pkg.calc import value\n\n\ndef test_value():\n    assert value() == 1\n"
    _repo(tmp_path, "def value():\n    return 1\n", test)
    source = (tmp_path / "pkg" / "calc.py").read_bytes()
    start = source.index(b"1")
    mutant = Mutant("pkg/calc.py", 2, 11, "constant", start, start + 1, "1", "1")
    import scripts.mutation_gate as gate

    calls: list[list[str]] = []
    real_run_pytest = gate._run_pytest

    def record(root, tests, workers, timeout):
        calls.append(tests)
        return real_run_pytest(root, tests, workers, timeout)

    monkeypatch.setattr(gate, "_run_pytest", record)
    results, _, _, _, _, _ = _run_parallel(
        tmp_path,
        [mutant],
        ["tests/test_calc.py"],
        1,
        1,
        10,
        10,
        1,
        ["tests/test_calc.py::test_value"],
    )
    assert calls[1:] == [["tests/test_calc.py::test_value"], ["tests/test_calc.py"]]
    assert results[mutant] and results[mutant].returncode == 0


def test_results_match_with_and_without_first_tests_for_one_and_many_jobs(tmp_path: Path) -> None:
    _changed_repo(tmp_path, "def sign(n):\n    if n > 0:\n        return n\n", _sign_test())

    def relevant(result):
        return [
            line
            for line in result.stdout.splitlines()
            if line.startswith(("SURVIVED ", "ERROR ", "EXEMPT ", "mutation gate: "))
        ]

    cases = [(jobs, first) for jobs in (1, 4) for first in (False, True)]
    case_paths = [tmp_path / f"case-{index}" for index in range(len(cases))]
    for case_path in case_paths:
        shutil.copytree(tmp_path, case_path, ignore=shutil.ignore_patterns("case-*"))

    def run(case: tuple[int, bool], case_path: Path) -> subprocess.CompletedProcess[str]:
        jobs, first = case
        args = ["--jobs", str(jobs), "--max-mutants", "2"]
        if first:
            args.extend(["--first-tests", "tests/test_calc.py::test_sign"])
        return _run(
            case_path,
            *args,
        )

    with ThreadPoolExecutor(max_workers=len(cases)) as executor:
        results = list(executor.map(run, cases, case_paths))

    by_case = dict(zip(cases, results, strict=True))
    for jobs in (1, 4):
        without = by_case[(jobs, False)]
        with_first = by_case[(jobs, True)]
        assert with_first.returncode == without.returncode
        assert relevant(with_first) == relevant(without)


def test_first_tests_come_before_learned_killer_ids_without_duplicates() -> None:
    assert _pre_run_tests(["first", "shared"], ["shared", "learned", "first"]) == [
        "first",
        "shared",
        "learned",
    ]


def test_results_match_with_one_job_and_with_many_after_the_pre_run(tmp_path: Path) -> None:
    _changed_repo(tmp_path, "def sign(n):\n    if n > 0:\n        return n\n", _sign_test())
    one = _run(tmp_path, "--workers", "2", "--jobs", "1", "--max-mutants", "2")
    many = _run(tmp_path, "--workers", "2", "--jobs", "4", "--max-mutants", "2")

    def relevant(result):
        return [
            line
            for line in result.stdout.splitlines()
            if line.startswith(("SURVIVED ", "ERROR ", "EXEMPT ", "mutation gate: "))
        ]

    assert one.returncode == many.returncode
    assert relevant(one) == relevant(many)


def test_the_timing_line_comes_before_the_summary_line(tmp_path: Path) -> None:
    _changed_repo(tmp_path, "def sign(n):\n    if n > 0:\n        return n\n", _sign_test())
    result = _run(tmp_path)
    lines = result.stdout.splitlines()
    timing = [line for line in lines if line.startswith("gate timing: ")]
    assert len(timing) == 1
    assert lines[-1].startswith("mutation gate: ")
    assert lines.index(timing[0]) == len(lines) - 2


def test_a_test_that_runs_git_passes_in_the_scratch_copy(tmp_path: Path) -> None:
    _changed_repo(
        tmp_path,
        "def sign(n):\n    if n > 0:\n        return 1\n    return 0\n",
        "import subprocess\n\nfrom pkg.calc import sign\n\n\ndef test_git_head_exists_and_sign_is_pinned():\n"
        '    assert subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True).returncode == 0\n'
        "    assert sign(2) == 1\n    assert sign(-1) == 0\n    assert sign(0) == 0\n",
    )
    result = _run(tmp_path)
    assert "baseline failed" not in result.stdout
    assert result.returncode == 0
