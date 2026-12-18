from light import *

# Owner, 2026-12-17: the story CLI's `set` cannot address outline beats, whose ids contain a dot (1A.1).
SPEC = r'''TASK CLI-OUTLINE (no real model or network call). BUG: `python -m storygame.story_cli --story continuity-initiative set "outline:1A.1.prose" "<yaml value>"` fails with "unknown address or missing field", although `show outline:1A.1.prose` works. Outline beats are the only records whose id contains a dot (1A.1, 1A.2, 1B.1 ...), and `_parse_address` in storygame/story_cmds/cmd_set.py splits the id at the FIRST dot, so the id becomes "1A" and the field list starts with "1". The read side already handles this: storygame/story_source/lookup.py `_parse` treats the first field after an `outline:` id as part of the id ("1A" + "1" -> "1A.1") when more fields follow. Make `set` do the same.

THE CHANGE (this is ONE change; fix nothing else): in storygame/story_cmds/cmd_set.py `_parse_address`, when kind is "outline" and the text after the id has a further dotted part, join the first two dotted parts into the id ("outline:1A.1.prose" -> kind "outline", id "1A.1", fields [("prose", None)]; "outline:1A.1.details[0]" -> id "1A.1", fields [("details", 0)]). Every other kind keeps today's parse, and a bare "outline:1A.1" (no field) must parse as id "1A.1" with no fields (today it parses as id "1A" with field "1"). Check that `_find_record` then finds the outline entry by its id (it already compares `item.get("id") == identifier` for kind outline), that `set` writes the value, and that `--add`/`--drop` on a list field such as `details` work with the dotted id. Also check storygame/story_cmds/cmd_drop.py: if it builds its address parse from the same `_parse_address`, it gets the fix for free (add one test for `drop outline:1A.1.<field>` only if it does); if it has its own parser, leave it alone and say so in your final message. No story-specific name in the code.

TESTS FIRST (see them fail for the stated reason before the code; say what each first failure was). Add to the existing file tests/story_source/test_cli_edit_addresses.py, using its `copy_source` helper and `main`, exactly these assertions:
 - test_set_edits_an_outline_beat_field_by_its_dotted_id: in a copy of the source, `main(["set", "outline:1A.1.title", "Edited outline title"]) == 0`, and afterwards `load_document(root / "scenes/1A.yaml")["outline"][0]["title"] == "Edited outline title"` and the first outline entry's id is still "1A.1".
 - test_set_adds_to_an_outline_beat_list_by_its_dotted_id: `main(["set", "outline:1A.1.details", "--add", "a new detail"]) == 0` and the last entry of that outline entry's `details` list is "a new detail".
 - test_set_refuses_an_unknown_dotted_outline_id: `main(["set", "outline:1A.9.title", "x"]) == 2` and the 1A.yaml bytes are unchanged.
 - test_parse_address_joins_a_dotted_outline_id: `_parse_address("outline:1A.1.prose") == ("outline", "1A.1", [("prose", None)])`, `_parse_address("outline:1A.1") == ("outline", "1A.1", [])` and `_parse_address("scene:1A.title") == ("scene", "1A", [("title", None)])` (import `_parse_address` from storygame.story_cmds.cmd_set like the file already imports `_find_record`).
Old tests that pin the old behaviour of a bare "outline:..." address, if any, are updated. No new test file, so no shard_durations row. Time each new test; say in your final message if any takes over 10 seconds.

Edit only: storygame/story_cmds/cmd_set.py, tests/story_source/test_cli_edit_addresses.py (and storygame/story_cmds/cmd_drop.py only if it must change, which it should not). Run targeted tests with `-n 0`: `.venv/bin/python -m pytest -q -p no:cacheprovider -n 0 tests/story_source/test_cli_edit_addresses.py tests/story_source/test_cli_set.py tests/story_source/test_cli_drop.py tests/story_source/test_cli_core.py`.
'''
names = ["test_set_edits_an_outline_beat_field_by_its_dotted_id",
         "test_set_adds_to_an_outline_beat_list_by_its_dotted_id",
         "test_set_refuses_an_unknown_dotted_outline_id",
         "test_parse_address_joins_a_dotted_outline_id"]
CHECK = r'''timeout 400 $PY -m pytest -q -p no:cacheprovider -n 6 tests/story_source > $W/out/old.log 2>&1 || { tail -40 $W/out/old.log; exit 1; }
tail -1 $W/out/old.log
$PY -m storygame.story_cli --story continuity-initiative fmt --check || { echo "story source changed"; exit 1; }
[ -z "$(git status --porcelain -- data frontend packages)" ] || { echo "files outside this task changed"; exit 1; }
'''
light("cli-outline", SPEC, CHECK,
      r"^storygame/story_cmds/(cmd_set|cmd_drop)\.py$|^tests/story_source/test_cli_edit_addresses\.py$",
      "The story CLI's set command can edit an outline beat by its dotted id", names)
