"""Run small, source-local mutation checks against changed Python lines."""

from __future__ import annotations

import argparse
import ast
import concurrent.futures
import json
import os
import queue
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
from collections.abc import Callable
from dataclasses import dataclass
from math import ceil
from pathlib import Path
from time import monotonic


@dataclass(frozen=True)
class Mutant:
    path: str
    line: int
    column: int
    operator: str
    start: int
    end: int
    original: str
    replacement: str


@dataclass(frozen=True)
class TestResult:
    returncode: int | None
    output: str


_active_processes: set[subprocess.Popen[str]] = set()
_active_lock = threading.Lock()


def _stop(_signum: int, _frame: object) -> None:
    with _active_lock:
        processes = list(_active_processes)
    for process in processes:
        try:
            if os.name == "posix":
                os.killpg(process.pid, signal.SIGTERM)
            else:
                process.terminate()
        except (ProcessLookupError, OSError):
            pass
    raise SystemExit(130)


def _git(args: list[str], cwd: Path) -> str:
    result = subprocess.run(["git", *args], cwd=cwd, text=True, capture_output=True)
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or "git command failed")
    return result.stdout


def _ranges(diff: str) -> dict[str, set[int]]:
    result: dict[str, set[int]] = {}
    current: str | None = None
    for line in diff.splitlines():
        if line.startswith("+++ b/"):
            current = line[6:]
            result.setdefault(current, set())
        elif line.startswith("@@") and current is not None:
            plus = line.split("+")[1].split(" ")[0]
            start, _, count = plus.partition(",")
            first = int(start)
            result[current].update(range(first, first + (int(count) if count else 1)))
    return result


def _changed_lines(root: Path, base: str, prefixes: list[str]) -> dict[str, set[int]]:
    diff = _git(["diff", "-U0", "--no-color", base, "--", *prefixes], root)
    changed = _ranges(diff)
    for prefix in prefixes:
        candidate = root / prefix
        if candidate.is_file() and candidate.suffix == ".py" and not prefix.startswith("tests/"):
            tracked = _git(["ls-files", "--", prefix], root) if candidate.exists() else ""
            if not tracked.strip():
                changed[prefix] = set(range(1, len(candidate.read_bytes().splitlines()) + 1))
        elif candidate.is_dir():
            for path in candidate.rglob("*.py"):
                relative = path.relative_to(root).as_posix()
                if relative.startswith("tests/"):
                    continue
                tracked = _git(["ls-files", "--", relative], root)
                if not tracked.strip():
                    changed[relative] = set(range(1, len(path.read_bytes().splitlines()) + 1))
    return changed


def _offsets(source: str) -> list[int]:
    offsets = [0]
    for line in source.splitlines(keepends=True):
        offsets.append(offsets[-1] + len(line.encode("utf-8")))
    return offsets


def _slice(source: str, offsets: list[int], node: ast.AST) -> tuple[int, int, str]:
    start = offsets[node.lineno - 1] + node.col_offset
    end = offsets[node.end_lineno - 1] + node.end_col_offset
    raw = source.encode("utf-8")[start:end]
    return start, end, raw.decode("utf-8")


def _in_slice(node: ast.AST, parents: dict[ast.AST, ast.AST]) -> bool:
    parent = parents.get(node)
    while parent is not None:
        if isinstance(parent, (ast.Subscript, ast.Slice)):
            return True
        parent = parents.get(parent)
    return False


def _generator_functions(tree: ast.AST) -> set[ast.AST]:
    generators: set[ast.AST] = set()
    for function in (node for node in ast.walk(tree) if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))):
        if any(isinstance(node, ast.Yield) for node in ast.walk(function)):
            generators.add(function)
    return generators


def _mutants(path: str, source: str, added: set[int]) -> list[Mutant]:
    tree = ast.parse(source, filename=path)
    offsets = _offsets(source)
    parents = {child: parent for parent in ast.walk(tree) for child in ast.iter_child_nodes(parent)}
    generators = _generator_functions(tree)
    docstrings = {
        statement.value
        for parent in ast.walk(tree)
        if isinstance(parent, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
        and parent.body
        and isinstance((statement := parent.body[0]), ast.Expr)
        and isinstance(statement.value, ast.Constant)
        and isinstance(statement.value.value, str)
    }
    annotations = {annotation for node in ast.walk(tree) for annotation in (getattr(node, "annotation", None),)}
    result: list[Mutant] = []

    def add(node: ast.AST, operator: str, replacement: str) -> None:
        if not hasattr(node, "lineno") or node.lineno not in added:
            return
        line = source.splitlines()[node.lineno - 1]
        if "# nomutate" in line:
            return
        start, end, original = _slice(source, offsets, node)
        if original == replacement:
            return
        result.append(Mutant(path, node.lineno, node.col_offset, operator, start, end, original, replacement))

    for node in ast.walk(tree):
        if isinstance(node, (ast.If, ast.While)):
            add(node.test, "negate-condition", f"(not ({_slice(source, offsets, node.test)[2]}))")
            add(node.test, "condition-false", "False")
            add(node.test, "condition-true", "True")
        elif isinstance(node, ast.IfExp):
            add(node.test, "negate-condition", f"(not ({_slice(source, offsets, node.test)[2]}))")
        elif isinstance(node, ast.BoolOp):
            operator = " and " if isinstance(node.op, ast.And) else " or "
            for operand in node.values:
                text = _slice(source, offsets, operand)[2]
                add(operand, "negate-condition", f"(not ({text}))")
            if len(node.values) > 2 or len(node.values) == 2:
                for index in range(len(node.values)):
                    remaining = [_slice(source, offsets, value)[2] for i, value in enumerate(node.values) if i != index]
                    add(node, "drop-operand", operator.join(remaining))
        elif isinstance(node, ast.Constant):
            if node in docstrings or node in annotations:
                continue
            if _in_slice(node, parents) and isinstance(node.value, int) and node.value in (0, 1):
                continue
            replacement: str | None = None
            if node.value is True:
                replacement = "False"
            elif node.value is False:
                replacement = "True"
            elif isinstance(node.value, int) and not isinstance(node.value, bool) and node.value != 0:
                replacement = str(node.value + 1)
            elif isinstance(node.value, str) and "\n" in node.value:
                replacement = repr(node.value.replace("\n\n", "\n").replace("\n", ""))
            if replacement is not None:
                add(node, "flip-constant", replacement)
        elif (
            isinstance(node, ast.Return)
            and node.value is not None
            and not (isinstance(node.value, ast.Constant) and isinstance(node.value.value, bool))
        ):
            function = node
            while function not in generators and not isinstance(function, (ast.FunctionDef, ast.AsyncFunctionDef)):
                function = parents.get(function)  # type: ignore[assignment]
                if function is None:
                    break
            if function not in generators:
                add(node, "return-none", "return None")
        elif isinstance(node, ast.Raise):
            add(node, "delete-raise", "pass")
        elif isinstance(node, ast.Expr) and isinstance(node.value, ast.Call):
            add(node, "delete-call-statement", "pass")

    return sorted(
        result, key=lambda mutant: (mutant.path, mutant.line, mutant.column, mutant.operator, mutant.original)
    )


def _short(text: str) -> str:
    text = text.replace("\n", "\\n")
    return text if len(text) <= 100 else text[:97] + "..."


def _sample(mutants: list[Mutant], maximum: int) -> tuple[list[Mutant], str | None]:
    if len(mutants) <= maximum:
        return mutants, None
    indexes = (
        sorted({round(index * (len(mutants) - 1) / (maximum - 1)) for index in range(maximum)}) if maximum > 1 else [0]
    )
    return [mutants[index] for index in indexes], f"sampled {len(indexes)} of {len(mutants)} mutants"


def _load_exemptions(path: str | None) -> list[dict[str, str]]:
    if path is None:
        return []
    entries = json.loads(Path(path).read_text())
    if not isinstance(entries, list) or any(
        not isinstance(entry, dict) or not entry.get("reason") for entry in entries
    ):
        raise ValueError("each exemption must have a reason")
    return entries


def _pytest_command(tests: list[str], workers: int) -> list[str]:
    command = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-o", "addopts=", "-x"]
    if workers > 1:
        command.extend(["-n", str(workers)])
    command.extend(tests)
    return command


def default_jobs(cpu_count: int | None = None) -> int:
    cores = os.cpu_count() if cpu_count is None else cpu_count
    return max(1, (cores or 2) // 2)


def default_baseline_workers(cpu_count: int | None = None) -> int:
    return default_jobs(cpu_count)


def derive_timeout(baseline_seconds: float, workers: int, min_timeout: float) -> int | float:
    return max(min_timeout, ceil(3 * baseline_seconds * workers))


def _run_pytest(root: Path, tests: list[str], workers: int, timeout: float) -> TestResult:
    process = subprocess.Popen(
        _pytest_command(tests, workers),
        cwd=root,
        env={
            **os.environ,
            "PYTHONDONTWRITEBYTECODE": "1",
            "PYTHONPATH": os.pathsep.join((str(root), str(root / "packages/worldkeeper/src"))),
        },
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        start_new_session=True,
    )
    with _active_lock:
        _active_processes.add(process)
    try:
        try:
            output, _ = process.communicate(timeout=timeout)
        except subprocess.TimeoutExpired as error:
            if os.name == "posix":
                os.killpg(process.pid, signal.SIGTERM)
            else:
                process.terminate()
            output, _ = process.communicate()
            output = output or str(error)
            return TestResult(None, output)
        return TestResult(process.returncode, output)
    finally:
        with _active_lock:
            _active_processes.discard(process)


def _failed_test_ids(output: str) -> list[str]:
    result: list[str] = []
    seen: set[str] = set()
    for line in output.splitlines():
        if not line.startswith("FAILED "):
            continue
        test_id = line[7:].split(" - ", 1)[0]
        if test_id not in seen:
            seen.add(test_id)
            result.append(test_id)
    return result


def _pre_run_tests(first_tests: list[str], killer_ids: list[str]) -> list[str]:
    return list(dict.fromkeys([*first_tests, *killer_ids]))


def _run_mutant(
    root: Path,
    mutant: Mutant,
    tests: list[str],
    workers: int,
    timeout: float,
    killer_ids: list[str] | None = None,
    on_pre_killed: Callable[[], None] | None = None,
    on_full_result: Callable[[TestResult], None] | None = None,
    first_tests: list[str] | None = None,
) -> TestResult | None:
    path = root / mutant.path
    original = path.read_bytes()
    data = original[: mutant.start] + mutant.replacement.encode("utf-8") + original[mutant.end :]
    try:
        compile(data, str(path), "exec")
    except SyntaxError:
        return None
    path.write_bytes(data)
    try:
        pre_run_tests = _pre_run_tests(first_tests or [], killer_ids or [])
        if pre_run_tests:
            pre_run = _run_pytest(root, pre_run_tests, 1, timeout)
            if pre_run.returncode == 1:
                if on_pre_killed is not None:
                    on_pre_killed()
                return pre_run
        result = _run_pytest(root, tests, workers, timeout)
        if on_full_result is not None:
            on_full_result(result)
        return result
    finally:
        path.write_bytes(original)


def _copy_paths(root: Path, destination: Path) -> None:
    paths = _git(["ls-files", "-z", "--cached", "--others", "--exclude-standard"], root).split("\0")
    _copy_paths_from_names(root, destination, paths)


def _copy_paths_from_names(root: Path, destination: Path, paths: list[str]) -> None:
    for name in paths:
        if not name or name == ".venv":
            continue
        source = root / name
        if source.is_dir():
            continue
        target = destination / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
    venv = root / ".venv"
    if venv.exists() or venv.is_symlink():
        (destination / ".venv").symlink_to(venv.resolve())


def _give_copy_a_git_repository(copy: Path) -> None:
    """Make a throwaway repository so tests that run git (rev-parse HEAD and the like) pass in a copy."""
    identity = ["-c", "user.name=gate", "-c", "user.email=gate@example.invalid"]
    subprocess.run(["git", "init", "-q"], cwd=copy, check=True, capture_output=True)
    subprocess.run(
        ["git", *identity, "commit", "-q", "--allow-empty", "-m", "scratch"], cwd=copy, check=True, capture_output=True
    )


def _make_scratch_copies(
    root: Path, jobs: int, on_first_copy: Callable[[Path], None] | None = None
) -> tuple[Path, list[Path]]:
    scratch = Path(tempfile.mkdtemp(prefix="mutgate."))
    copies = [scratch / f"copy-{index}" for index in range(jobs)]
    try:
        paths = _git(["ls-files", "-z", "--cached", "--others", "--exclude-standard"], root).split("\0")

        def make_copy(copy: Path) -> Path:
            copy.mkdir()
            _copy_paths_from_names(root, copy, paths)
            _give_copy_a_git_repository(copy)
            return copy

        with concurrent.futures.ThreadPoolExecutor(max_workers=jobs) as executor:
            futures = [executor.submit(make_copy, copy) for copy in copies]
            if on_first_copy is not None:
                on_first_copy(futures[0].result())
            for future in futures:
                future.result()
    except BaseException:
        shutil.rmtree(scratch, ignore_errors=True)
        raise
    return scratch, copies


def _run_parallel(
    root: Path,
    mutants: list[Mutant],
    tests: list[str],
    workers: int,
    jobs: int,
    baseline_timeout: float,
    explicit_timeout: float | None,
    min_timeout: float,
    first_tests: list[str] | None = None,
) -> tuple[dict[Mutant, TestResult | None], TestResult, float, float, float, int]:
    actual_jobs = min(jobs, len(mutants))
    baseline_workers = default_baseline_workers() if workers == 1 else workers
    baseline_started = 0.0
    baseline_seconds = 0.0
    baseline: TestResult | None = None

    def run_baseline(copy: Path) -> None:
        nonlocal baseline, baseline_started, baseline_seconds
        baseline_started = monotonic()
        baseline = _run_pytest(copy, tests, baseline_workers, baseline_timeout)
        baseline_seconds = monotonic() - baseline_started

    scratch, copies = _make_scratch_copies(root, actual_jobs, run_baseline)
    try:
        assert baseline is not None
        if baseline.returncode != 0:
            return {}, baseline, baseline_seconds, 0, 0, 0
        timeout = (
            explicit_timeout
            if explicit_timeout is not None
            else derive_timeout(baseline_seconds, baseline_workers, min_timeout)
        )
        print(
            f"baseline passed in {baseline_seconds:.1f} s with {baseline_workers} workers; "
            f"mutant timeout {_seconds_text(timeout)} s; {actual_jobs} jobs"
        )
        mutant_queue: queue.SimpleQueue[Mutant] = queue.SimpleQueue()
        for mutant in mutants:
            mutant_queue.put(mutant)

        killer_ids: list[str] = []
        killer_lock = threading.Lock()
        pre_run_kills = 0

        def add_full_result(result: TestResult) -> None:
            if result.returncode != 1:
                return
            failed_ids = _failed_test_ids(result.output)
            with killer_lock:
                for test_id in reversed(failed_ids):
                    if test_id in killer_ids:
                        killer_ids.remove(test_id)
                    killer_ids.insert(0, test_id)
                del killer_ids[8:]

        def mark_pre_run_kill() -> None:
            nonlocal pre_run_kills
            with killer_lock:
                pre_run_kills += 1

        def run_worker(copy: Path) -> list[tuple[Mutant, TestResult | None]]:
            results = []
            while True:
                try:
                    mutant = mutant_queue.get_nowait()
                except queue.Empty:
                    return results
                with killer_lock:
                    current_killers = list(killer_ids)
                if not current_killers and not first_tests:
                    result = _run_mutant(copy, mutant, tests, workers, timeout)
                    if result is not None:
                        add_full_result(result)
                else:
                    result = _run_mutant(
                        copy,
                        mutant,
                        tests,
                        workers,
                        timeout,
                        current_killers,
                        mark_pre_run_kill,
                        add_full_result,
                        first_tests,
                    )
                results.append((mutant, result))

        executor = concurrent.futures.ThreadPoolExecutor(max_workers=actual_jobs)
        mutants_started = monotonic()
        try:
            futures = [executor.submit(run_worker, copy) for copy in copies]
            results = {}
            for future in futures:
                results.update(future.result())
            mutants_seconds = monotonic() - mutants_started
            return results, baseline, baseline_seconds, timeout, mutants_seconds, pre_run_kills
        finally:
            executor.shutdown(wait=True, cancel_futures=True)
    finally:
        shutil.rmtree(scratch, ignore_errors=True)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", required=True)
    parser.add_argument("--tests", nargs="+")
    parser.add_argument("--first-tests", nargs="+", default=[])
    parser.add_argument("--exempt")
    parser.add_argument("--max-survivors", type=int, default=0)
    parser.add_argument("--max-mutants", type=int, default=40)
    parser.add_argument("--timeout", type=float, default=None)
    parser.add_argument("--baseline-timeout", type=float, default=900)
    parser.add_argument("--min-timeout", type=float, default=30)
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--jobs", type=int, default=default_jobs())
    parser.add_argument("--paths", nargs="+", default=["storygame", "scripts"])
    parser.add_argument("--list", action="store_true")
    return parser


def _collection_error_for_mutant(mutant: Mutant, output: str) -> bool:
    return any("error" in line.lower() and mutant.path in line for line in output.splitlines())


def _seconds_text(seconds: float) -> str:
    return str(int(seconds)) if seconds.is_integer() else f"{seconds:g}"


def main(argv: list[str] | None = None) -> int:
    parser = _parser()
    args = parser.parse_args(argv)
    if (
        args.max_survivors < 0
        or args.max_mutants < 1
        or args.workers < 1
        or args.jobs < 1
        or (args.timeout is not None and args.timeout <= 0)
        or args.baseline_timeout <= 0
        or args.min_timeout <= 0
    ):
        parser.error("limits and timeout must be positive")
    if not args.list and not args.tests:
        parser.error("the following arguments are required: --tests")
    root = Path.cwd()
    try:
        exemptions = _load_exemptions(args.exempt)
        changed = _changed_lines(root, args.base, args.paths)
        mutants: list[Mutant] = []
        for path, lines in sorted(changed.items()):
            if not path.endswith(".py") or path.startswith("tests/"):
                continue
            source = (root / path).read_text()
            mutants.extend(_mutants(path, source, lines))
        mutants, sample_message = _sample(mutants, args.max_mutants)
        if sample_message:
            print(sample_message)
        if args.list:
            for mutant in mutants:
                print(f"{mutant.path}:{mutant.line} {mutant.operator}")
            return 0
        killed = survived = errors = 0
        baseline_seconds = mutants_seconds = 0.0
        pre_run_kills = 0
        if mutants:
            results, baseline, baseline_seconds, _, mutants_seconds, pre_run_kills = _run_parallel(
                root,
                mutants,
                args.tests,
                args.workers,
                args.jobs,
                args.baseline_timeout,
                args.timeout,
                args.min_timeout,
                args.first_tests,
            )
            if baseline.returncode is None:
                print(
                    f"baseline timed out after {_seconds_text(args.baseline_timeout)} s: "
                    "raise --baseline-timeout or pass fewer or faster tests"
                )
                print("\n".join(baseline.output.splitlines()[-30:]))
                return 2
            if baseline.returncode != 0:
                print("baseline failed: the tests do not pass without any mutation, so no mutant result can be trusted")
                print("\n".join(baseline.output.splitlines()[-30:]))
                return 2
        else:
            results = {}
        for mutant in mutants:
            result = results[mutant]
            if result is None:
                continue
            if (
                result.returncode is None
                or result.returncode == 1
                or (result.returncode == 2 and _collection_error_for_mutant(mutant, result.output))
            ):
                killed += 1
            elif result.returncode == 0:
                survived += 1
                exempt = next(
                    (
                        entry
                        for entry in exemptions
                        if entry["file"] == mutant.path and entry["text"] == mutant.original
                    ),
                    None,
                )
                if exempt:
                    survived -= 1
                    print(f"EXEMPT {mutant.path}:{mutant.line} {mutant.operator}: {exempt['reason']}")
                else:
                    print(
                        f"SURVIVED {mutant.path}:{mutant.line} {mutant.operator}: "
                        f"{_short(mutant.original)} -> {_short(mutant.replacement)}"
                    )
            else:
                errors += 1
                print(f"ERROR {mutant.path}:{mutant.line} {mutant.operator}: pytest exited {result.returncode}")
        total = killed + survived + errors
        print(
            f"gate timing: baseline {baseline_seconds:.1f} s, mutants {mutants_seconds:.1f} s, "
            f"{pre_run_kills} of {len(mutants)} mutants killed by the pre-run"
        )
        if errors:
            print(f"mutation gate: killed {killed}, survived {survived}, errors {errors} of {total}")
            return 2
        print(f"mutation gate: killed {killed}, survived {survived} of {total}")
        return int(survived > args.max_survivors)
    except (OSError, RuntimeError, ValueError, SyntaxError) as error:
        print(f"mutation gate: {error}", file=sys.stderr)
        return 2


signal.signal(signal.SIGTERM, _stop)
signal.signal(signal.SIGINT, _stop)

if __name__ == "__main__":
    raise SystemExit(main())
