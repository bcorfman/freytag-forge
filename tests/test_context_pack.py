from __future__ import annotations

import subprocess
from pathlib import Path

ROOT = Path(__file__).parents[1]
SCRIPT = ROOT / "scripts" / "context_pack.py"


def _run(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [str(ROOT / ".venv" / "bin" / "python"), str(SCRIPT), *args],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
    )


def test_context_pack_outlines_classes_functions_and_methods(tmp_path: Path) -> None:
    source = tmp_path / "sample.py"
    source.write_text(
        "class Box:\n"
        '    """A container."""\n\n'
        "    def open(self, force: bool = False):\n"
        '        """Open it."""\n'
        "        return force\n\n\n"
        "def build(size: int) -> Box:\n"
        '    """Build a box."""\n'
        "    return Box()\n",
        encoding="utf-8",
    )

    result = _run(str(source))

    assert result.returncode == 0
    assert result.stdout.splitlines() == [
        f"== {source} (11 lines)",
        "1-6 class Box() - A container.",
        "4-6 method Box.open(self, force: bool = False) - Open it.",
        "9-11 function build(size: int) - Build a box.",
    ]


def test_context_pack_symbols_prints_numbered_source_and_flags_a_missing_symbol(tmp_path: Path) -> None:
    source = tmp_path / "sample.py"
    source.write_text("class Box:\n    def open(self):\n        return True\n", encoding="utf-8")

    result = _run(str(source), "--symbols", "Box.open", "Missing")

    assert result.returncode == 1
    assert result.stdout.splitlines() == [
        f"== {source} (3 lines)",
        "2:     def open(self):",
        "3:         return True",
        "missing symbol: Missing",
    ]


def test_context_pack_is_deterministic_and_handles_non_python_files(tmp_path: Path) -> None:
    text = tmp_path / "notes.txt"
    text.write_text("one\ntwo\n", encoding="utf-8")

    first = _run(str(text))
    second = _run(str(text))

    assert first.returncode == second.returncode == 0
    assert first.stdout == second.stdout == f"== {text} (2 lines)\n"
