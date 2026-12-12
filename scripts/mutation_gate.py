"""Run small, source-local mutation checks against changed Python lines."""

from __future__ import annotations

import argparse
import ast
import json
import os
import signal
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path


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


_active: tuple[Path, bytes] | None = None


def _stop(_signum: int, _frame: object) -> None:
    if _active is not None:
        _active[0].write_bytes(_active[1])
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


def _run_mutant(root: Path, mutant: Mutant, tests: list[str], workers: int, timeout: float) -> bool | None:
    global _active
    path = root / mutant.path
    original = path.read_bytes()
    data = original[: mutant.start] + mutant.replacement.encode("utf-8") + original[mutant.end :]
    try:
        compile(data, str(path), "exec")
    except SyntaxError:
        return None
    _active = (path, original)
    path.write_bytes(data)
    try:
        result = subprocess.run(
            [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-x", "-n", str(workers), *tests],
            cwd=root,
            env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
            timeout=timeout,
        )
        return result.returncode == 0
    except subprocess.TimeoutExpired:
        return False
    finally:
        path.write_bytes(original)
        _active = None


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", required=True)
    parser.add_argument("--tests", nargs="+", required=True)
    parser.add_argument("--exempt")
    parser.add_argument("--max-survivors", type=int, default=0)
    parser.add_argument("--max-mutants", type=int, default=40)
    parser.add_argument("--timeout", type=float, default=30)
    parser.add_argument("--workers", type=int, default=4)
    parser.add_argument("--paths", nargs="+", default=["storygame", "scripts"])
    parser.add_argument("--list", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _parser()
    args = parser.parse_args(argv)
    if args.max_survivors < 0 or args.max_mutants < 1 or args.workers < 1 or args.timeout <= 0:
        parser.error("limits and timeout must be positive")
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
        killed = survived = 0
        for mutant in mutants:
            result = _run_mutant(root, mutant, args.tests, args.workers, args.timeout)
            if result is None:
                continue
            if result:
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
                killed += 1
        total = killed + survived
        print(f"mutation gate: killed {killed}, survived {survived} of {total}")
        return int(survived > args.max_survivors)
    except (OSError, RuntimeError, ValueError, SyntaxError) as error:
        print(f"mutation gate: {error}", file=sys.stderr)
        return 2


signal.signal(signal.SIGTERM, _stop)
signal.signal(signal.SIGINT, _stop)

if __name__ == "__main__":
    raise SystemExit(main())
