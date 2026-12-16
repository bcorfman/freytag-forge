import re

import pytest
import yaml

import bench.core as bench_core
from storygame.story_source.variables import VariableError, resolve_source_text
from tests.story_source.helpers import compiled_story_copy, load_compiled_copy


def test_a_scene_file_resolves_its_own_lines_and_drops_the_block():
    source = (
        "schema: 1\n"
        "lines:\n"
        '  greeting: "Hello $place."\n'
        '  farewell: "$lines.greeting Goodbye."\n'
        "record:\n"
        '  first: "$lines.farewell"\n'
        '  second: "$lines.greeting"\n'
        "tail: unchanged\n"
    )

    result = resolve_source_text(source, {"names": {"place": {"name": "Town"}}})

    assert result == ('schema: 1\nrecord:\n  first: "Hello Town. Goodbye."\n  second: "Hello Town."\ntail: unchanged\n')
    assert "lines:" not in result
    assert yaml.safe_load(result)["record"] == {"first": "Hello Town. Goodbye.", "second": "Hello Town."}


def test_a_match_file_takes_the_lines_it_is_given():
    result = resolve_source_text(
        'claim: "$lines.greeting"\n',
        {},
        lines={"greeting": "The gate is cold."},
    )

    assert result == 'claim: "The gate is cold."\n'
    assert resolve_source_text('- "$lines.greeting"\n', {}, lines={"greeting": "The gate is cold."}) == (
        '- "The gate is cold."\n'
    )


def test_text_without_lines_is_resolved_exactly_as_before():
    source = 'text: "$place"\n'
    catalog = {"names": {"place": {"name": "Town"}}}

    assert resolve_source_text(source, catalog) == 'text: "Town"\n'
    protected = 'from:\n  - "$place"\ntext: "$place"\n'
    assert resolve_source_text(protected, catalog) == 'from:\n  - "$place"\ntext: "Town"\n'
    with pytest.raises(VariableError, match=r"unknown story variable \$lines\.missing"):
        resolve_source_text('text: "$lines.missing"\n', catalog)
    with pytest.raises(VariableError, match=r"unknown story variable \$lines\.bad"):
        resolve_source_text('text: "$lines.bad"\n', catalog, lines={"bad": 3})
    assert resolve_source_text('lines: not-a-map\ntext: "$place"\n', catalog) == ('lines: not-a-map\ntext: "Town"\n')


def test_the_bench_override_reads_text_that_lives_in_a_scene_line(tmp_path):
    package = compiled_story_copy(tmp_path)
    scene_path = package / "source" / "scenes" / "2A.yaml"
    source = scene_path.read_text(encoding="utf-8")
    source = source.replace("lines:\n", "lines:\n  bench_greeting: A singular bench override sentence.\n", 1)
    source = re.sub(r"^entry:.*$", 'entry: "$lines.bench_greeting"', source, count=1, flags=re.MULTILINE)
    scene_path.write_text(source, encoding="utf-8")

    effective = bench_core.materialize_package(
        package,
        {
            "source/scenes/2A.yaml": {
                "replacements": [
                    {
                        "old": "A singular bench override sentence.",
                        "new": "A changed bench override sentence.",
                    }
                ]
            }
        },
    )

    assert "A changed bench override sentence." in (effective / "source" / "scenes" / "2A.yaml").read_text(
        encoding="utf-8"
    )
    load_compiled_copy(effective)
