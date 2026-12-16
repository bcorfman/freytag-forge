from common import *

# E15: the judge packet (tdd.md row "engine-inserted text masked identically in both arms; arm labels absent;
# both orders produced"; design in .plans/outcome-prototype/fun.md section 10b). First step 5 precondition.
SPEC = r'''TASK E15 (free, no model or network call): the judge packet for comparing two matched game replies. Only this one Ringer run is going; use `-n 0` for targeted runs.

Read .plans/outcome-prototype/fun.md section 10b ("Opus pairwise reading of matched samples"). Build it as a new pure, story-agnostic module storygame/runtime/draft_packet.py (stdlib only; no file, network or model access) with tests in the new file tests/test_draft_packet.py. Nothing else imports it yet.

PUBLIC API, exact names:
- `QUESTIONS: tuple[str, ...]` -- the eight question and preference sentences of section 10b, word for word, in order, up to and including "Which reply would a player rather get here? Answer 1, 2, or tie.", then "Quote the words that decided it." (nine strings in all, one per quoted line there).
- `mask_game_text(reply: str, game_texts: Sequence[str]) -> str` -- every occurrence in `reply` of any non-empty string of `game_texts` (text the engine inserted: deliveries, beats, fixed refusals) is wrapped as `[GAME TEXT: <the matched words as they appear in reply>]`. Matching is case-sensitive and literal (regex characters mean themselves), except that any run of whitespace matches any run of whitespace. Longer game texts win: a shorter one inside a longer match is not wrapped again. Matches that overlap, or that touch with only whitespace between them, become ONE span. Empty or whitespace-only game texts are ignored. Text outside the spans is unchanged.
- `@dataclass(frozen=True) class MatchedPair` with fields `pair_id: str`, `command: str`, `context: tuple[str, ...]` (lines shown before the command, identical for both arms), `reply_a: str`, `reply_b: str`, `game_texts: tuple[str, ...]`. The SAME `game_texts` mask both replies.
- `build_packet(pairs: Sequence[MatchedPair], *, seed: int) -> tuple[list[dict[str, object]], dict[str, dict[str, str]]]` -- returns (items, key). Each pair gives exactly two items, one in each order. An item has exactly the keys `item`, `context` (list of str), `command`, `reply_1`, `reply_2`; replies and context lines are masked. `item` is an opaque id `it-` + 8 hex characters from a sha256 of seed, pair id and order; it must not contain the pair id or say which arm is first. Items are shuffled deterministically by `seed` (same input and seed, same output; no global random state). `key[item]` is `{"pair": pair_id, "reply_1": "a" or "b", "reply_2": the other}`. A repeated pair_id raises ValueError.
- `render_sheet(items: Sequence[Mapping[str, object]]) -> str` -- markdown: a short header saying text in `[GAME TEXT: ...]` is fixed and not scored; then per item a `## <item id>` heading, the context lines, `Command: <command>`, `Reply 1:` and `Reply 2:` with the reply quoted on the following lines with `> ` on every line, and then each string of QUESTIONS followed by a blank answer line `Answer:`. It reads only the items, so no arm can leak.
- `combine_preferences(key: Mapping[str, Mapping[str, str]], answers: Mapping[str, str]) -> dict[str, str]` -- `answers` maps item id to "1", "2" or "tie". Per pair the result is "a" or "b" only when BOTH orders prefer that same arm, otherwise "tie". A missing answer for any item of the key, an unknown item id or another answer value raises ValueError.

TESTS in tests/test_draft_packet.py, fake replies only, written first and seen to fail for the stated reason (say what the first failure was), each under 10 s: masking (literal characters, whitespace runs, longer-wins, merged spans, same masking in both arms), no arm label or pair id anywhere in items or sheet, both orders produced, determinism and seed change, combine_preferences agreement, disagreement and every ValueError.
Add the row for tests/test_draft_packet.py to tests/shard_durations.json.
Edit only: storygame/runtime/draft_packet.py, tests/test_draft_packet.py, tests/shard_durations.json. No other file.
'''
CHECK = r'''timeout 300 $PY -m pytest -q -p no:cacheprovider -n 0 tests/test_draft_packet.py > $W/out/focused.log 2>&1 || { tail -30 $W/out/focused.log; exit 1; }
tail -1 $W/out/focused.log
cat > $W/out/accept.py <<'PYEND'
from storygame.runtime.draft_packet import (
    QUESTIONS, MatchedPair, build_packet, combine_preferences, mask_game_text, render_sheet,
)

fun = " ".join(open(".plans/outcome-prototype/fun.md", encoding="utf-8").read().replace("\n> ", "\n").split())
assert len(QUESTIONS) == 9, len(QUESTIONS)
for question in QUESTIONS:
    assert question in fun, f"question not word for word from fun.md: {question!r}"
m = mask_game_text("He waits. The door (left)  is\nshut. Go.", ["The door (left) is shut.", "door", "  ", ""])
assert m == "He waits. [GAME TEXT: The door (left)  is\nshut.] Go.", repr(m)
m = mask_game_text("One two. Three four. five", ["One two.", "Three four."])
assert m == "[GAME TEXT: One two. Three four.] five", repr(m)
m = mask_game_text("abc def ghi", ["abc def", "def ghi"])
assert m == "[GAME TEXT: abc def ghi]", repr(m)
assert mask_game_text("The Door is shut.", ["the door"]) == "The Door is shut."
pairs = [
    MatchedPair("secretpair%d" % i, "Open the drawer.", ("Fixed line.",), "Alpha %d. Fixed line." % i,
                "Beta %d. Fixed line." % i, ("Fixed line.",))
    for i in range(3)
]
items, key = build_packet(pairs, seed=7)
assert len(items) == 6 and len(key) == 6
assert build_packet(pairs, seed=7) == (items, key)
assert [i["item"] for i in build_packet(pairs, seed=8)[0]] != [i["item"] for i in items]
for item in items:
    assert set(item) == {"item", "context", "command", "reply_1", "reply_2"}, set(item)
    assert item["context"] == ["[GAME TEXT: Fixed line.]"]
    assert item["reply_1"].endswith("[GAME TEXT: Fixed line.]") and item["reply_2"].endswith("[GAME TEXT: Fixed line.]")
    assert "secretpair" not in str(item)
    entry = key[item["item"]]
    want = "Alpha" if entry["reply_1"] == "a" else "Beta"
    assert item["reply_1"].startswith(want), (entry, item["reply_1"])
for i in range(3):
    firsts = sorted(e["reply_1"] for e in key.values() if e["pair"] == "secretpair%d" % i)
    assert firsts == ["a", "b"], firsts
sheet = render_sheet(items)
assert "secretpair" not in sheet and sheet.count("\n## it-") == 6
assert sheet.count("Answer:") == 6 * len(QUESTIONS)
prefer_a = {item: ("1" if e["reply_1"] == "a" else "2") for item, e in key.items()}
assert combine_preferences(key, prefer_a) == {"secretpair%d" % i: "a" for i in range(3)}
assert set(combine_preferences(key, {item: "1" for item in key}).values()) == {"tie"}
for bad in ({**prefer_a, "it-00000000": "1"}, {**prefer_a, items[0]["item"]: "3"}, dict(list(prefer_a.items())[1:])):
    try:
        combine_preferences(key, bad)
    except ValueError:
        continue
    raise SystemExit(f"accepted bad answers: {bad}")
try:
    build_packet([pairs[0], pairs[0]], seed=1)
except ValueError:
    pass
else:
    raise SystemExit("repeated pair_id accepted")
print("acceptance passed")
PYEND
PYTHONPATH=$PYTHONPATH $PY $W/out/accept.py || exit 1
grep -q 'test_draft_packet' tests/shard_durations.json || { echo "tests/shard_durations.json has no row for tests/test_draft_packet.py"; exit 1; }
'''
allowed = "^storygame/runtime/draft_packet\\.py$|^tests/test_draft_packet\\.py$|^tests/shard_durations\\.json$"
m = manifest("e15", SPEC, CHECK, allowed, "A judge packet masks engine text the same way in both arms, hides the arms and gives both orders.", [], 2400, 8)
write("e15", m)
