from __future__ import annotations

import argparse
import ast
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Symbol:
    name: str
    qualified_name: str
    kind: str
    node: ast.AST


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Print a compact source outline for a spec.")
    parser.add_argument("paths", nargs="+", type=Path)
    parser.add_argument("--symbols", nargs="*", default=[])
    return parser


def _symbols(tree: ast.Module) -> list[Symbol]:
    result: list[Symbol] = []
    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            result.append(Symbol(node.name, node.name, "class", node))
            for member in node.body:
                if isinstance(member, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    result.append(Symbol(member.name, f"{node.name}.{member.name}", "method", member))
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            result.append(Symbol(node.name, node.name, "function", node))
    return result


def _arguments(node: ast.FunctionDef | ast.AsyncFunctionDef) -> str:
    arguments = node.args
    positional = [*arguments.posonlyargs, *arguments.args]
    default_start = len(positional) - len(arguments.defaults)
    parts = []
    for index, argument in enumerate(positional):
        suffix = f" = {ast.unparse(arguments.defaults[index - default_start])}" if index >= default_start else ""
        parts.append(f"{ast.unparse(argument)}{suffix}")
    if arguments.posonlyargs:
        parts = parts[: len(arguments.posonlyargs)] + ["/"] + parts[len(arguments.posonlyargs) :]
    if arguments.vararg:
        parts.append(f"*{ast.unparse(arguments.vararg)}")
    elif arguments.kwonlyargs:
        parts.append("*")
    parts.extend(
        f"{ast.unparse(argument)}{f' = {ast.unparse(default)}' if default else ''}"
        for argument, default in zip(arguments.kwonlyargs, arguments.kw_defaults, strict=False)
    )
    if arguments.kwarg:
        parts.append(f"**{ast.unparse(arguments.kwarg)}")
    return ", ".join(parts)[:80]


def _docline(node: ast.AST) -> str:
    docstring = ast.get_docstring(node)
    return f" - {docstring.splitlines()[0]}" if docstring else ""


def _outline(symbol: Symbol) -> str:
    arguments = "" if symbol.kind == "class" else _arguments(symbol.node)  # type: ignore[arg-type]
    return (
        f"{symbol.node.lineno}-{symbol.node.end_lineno} {symbol.kind} "
        f"{symbol.qualified_name}({arguments}){_docline(symbol.node)}"
    )


def _print_file(path: Path, requested: list[str]) -> bool:
    text = path.read_text(encoding="utf-8")
    print(f"== {path} ({len(text.splitlines())} lines)")
    if path.suffix != ".py":
        return True
    symbols = _symbols(ast.parse(text))
    if not requested:
        for symbol in symbols:
            print(_outline(symbol))
        return True
    by_name = {symbol.qualified_name: symbol for symbol in symbols}
    by_name.update({symbol.name: symbol for symbol in symbols if symbol.name not in by_name})
    successful = True
    lines = text.splitlines()
    for name in requested:
        symbol = by_name.get(name)
        if symbol is None:
            print(f"missing symbol: {name}")
            successful = False
            continue
        for line_number in range(symbol.node.lineno, symbol.node.end_lineno + 1):
            print(f"{line_number}: {lines[line_number - 1]}")
    return successful


def main() -> int:
    args = _parser().parse_args()
    successful = all(_print_file(path, args.symbols) for path in args.paths)
    return 0 if successful else 1


if __name__ == "__main__":
    raise SystemExit(main())
