from __future__ import annotations

import argparse
import ast
import re
import subprocess
from collections import defaultdict
from pathlib import Path

_NAME_PATTERN = re.compile(r"\b[A-Za-z_]\w*\b")


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Find tests mentioning names defined by changed files.")
    parser.add_argument("--files", nargs="+", required=True, type=Path)
    parser.add_argument("--names", nargs="*", default=[])
    parser.add_argument("--base")
    parser.add_argument("--tests-only", action="store_true")
    parser.add_argument("--max-lines", type=int, default=3)
    return parser


def _definitions(text: str) -> dict[str, tuple[str, ...]]:
    tree = ast.parse(text)
    definitions: defaultdict[str, list[str]] = defaultdict(list)

    def add(name: str, node: ast.AST) -> None:
        definitions[name].append(ast.dump(node, include_attributes=False))

    for node in tree.body:
        if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            add(node.name, node)
        elif isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            for target in targets:
                if isinstance(target, ast.Name):
                    add(target.id, node)
        if isinstance(node, ast.ClassDef):
            for member in node.body:
                if isinstance(member, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    add(member.name, member)
                elif isinstance(member, ast.AnnAssign) and isinstance(member.target, ast.Name):
                    add(member.target.id, member)
    return {name: tuple(values) for name, values in definitions.items()}


def _read_at_base(repo_path: Path, base: str, path: Path) -> str:
    relative = path if not path.is_absolute() else path.relative_to(repo_path)
    result = subprocess.run(
        ["git", "show", f"{base}:{relative.as_posix()}"],
        cwd=repo_path,
        check=False,
        capture_output=True,
        text=True,
    )
    return result.stdout if result.returncode == 0 else ""


def _names(files: list[Path], explicit: list[str], base: str | None, repo_path: Path) -> list[str]:
    selected = set(explicit)
    for path in files:
        current = _definitions(path.read_text(encoding="utf-8"))
        if base is None:
            selected.update(current)
            continue
        previous_text = _read_at_base(repo_path, base, path)
        previous = _definitions(previous_text) if previous_text else {}
        selected.update(name for name, value in current.items() if previous.get(name) != value)
    return sorted(name for name in selected if len(name) >= 5 and not (name.startswith("__") and name.endswith("__")))


def _matching_lines(text: str, names: list[str], max_lines: int) -> list[tuple[int, str]]:
    patterns = {name: re.compile(rf"\b{re.escape(name)}\b") for name in names}
    candidates: list[tuple[int, int, str]] = []
    for line_number, line in enumerate(text.splitlines(), 1):
        found = [name for name, pattern in patterns.items() if pattern.search(line)]
        if not found:
            continue
        score = len(found) * 10 + (5 if any(mark in line for mark in "[](){}") else 0)
        candidates.append((score, line_number, line.strip()[:120]))
    candidates.sort(key=lambda item: (-item[0], item[1]))
    return [(line_number, line) for _, line_number, line in candidates[:max_lines]]


def main() -> int:
    args = _parser().parse_args()
    repo_path = Path.cwd()
    names = _names(args.files, args.names, args.base, repo_path)
    mentions: dict[Path, list[tuple[int, str]]] = {}
    mentioned_names: set[str] = set()
    file_names: dict[Path, list[str]] = {}
    test_paths = sorted(Path("tests").rglob("*.py"))
    if not args.tests_only:
        test_paths += sorted(Path("tests").rglob("*.json"))
    for test_path in test_paths:
        text = test_path.read_text(encoding="utf-8")
        found = [name for name in names if re.search(rf"\b{re.escape(name)}\b", text)]
        if found:
            mentioned_names.update(found)
            file_names[test_path] = found
            mentions[test_path] = _matching_lines(text, names, max(0, args.max_lines))
    broad_files = {
        name: sum(name in names_in_file for names_in_file in file_names.values()) for name in mentioned_names
    }
    broad_names = {name for name, count in broad_files.items() if count > 40}
    if args.tests_only:
        for path in sorted(mentions):
            print(path.as_posix())
        return 0
    print(f"impact scan: {len(mentions)} test files mention {len(mentioned_names)} names")
    for name in sorted(broad_names):
        print(f"broad name: {name} ({broad_files[name]} files)")
    for path in sorted(mentions):
        names_in_file = [name for name in file_names[path] if name not in broad_names]
        if not names_in_file:
            continue
        print(f"{path.as_posix()}: {', '.join(names_in_file)}")
        for line_number, line in _matching_lines(
            path.read_text(encoding="utf-8"), names_in_file, max(0, args.max_lines)
        ):
            print(f"  {line_number}: {line}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
