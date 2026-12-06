"""Judge a junit report: test_still_* must pass; test_new_* must fail on an assertion only."""
import re
import sys
import xml.etree.ElementTree as ET

REQUIRED_STILL = {
    "tests/test_draft_guard_pins.py": [
        "bad_parent", "fixed_thing_moved", "unconnected_new_place", "move_character_to_a_thing_in_another_place",
        "move_character_onto_a_plain_thing", "placing_under_a_thing_that_cannot_hold", "placing_on_a_thing_in_another_place",
        "placing_on_a_thing_a_character_holds", "placing_on_a_hidden_thing", "placing_on_a_thing_in_a_closed_container",
        "allows_a_new_thing_in_a_reachable_place",
    ],
}
REQUIRED_NEW = {
    "tests/test_draft_guard_new.py": [
        "placing_on_a_plain_thing_lands_where_that_thing_is", "redirect_is_recorded", "plain_thing_inside_an_open_container",
        "new_thing_in_an_unreachable_place_is_refused",
    ],
    "packages/worldkeeper/tests/test_destination_redirect.py": [
        "holding_destination_uses_the_things_own_place", "holding_destination_uses_an_open_container",
    ],
}
path = sys.argv[1]
cases = ET.parse(path).getroot().iter("testcase")
seen = {}
problems = []
for case in cases:
    name = case.get("name")
    fail = case.find("failure")
    err = case.find("error")
    skipped = case.find("skipped")
    status = "pass"
    if skipped is not None:
        status = "skip"
    elif err is not None:
        status = "error"
    elif fail is not None:
        status = "fail"
    text = ((fail.text or "") + (fail.get("message") or "")) if fail is not None else ""
    seen[name] = (status, text, case.get("classname", ""))
for name, (status, text, cls) in sorted(seen.items()):
    if name.startswith("test_still_"):
        if status != "pass":
            problems.append(f"{name}: expected pass (pins today's behaviour), got {status}\n{text[:600]}")
    elif name.startswith("test_new_"):
        if status != "fail":
            problems.append(f"{name}: expected a red failure before the build, got {status}")
            continue
        lines = [ln for ln in text.splitlines() if re.match(r"^E\s+\S", ln)]
        other = [ln for ln in lines if re.match(r"^E\s+\w*(Error|Exception)\b", ln) and not ln.lstrip("E ").startswith("AssertionError")]
        if other:
            problems.append(f"{name}: failed for a reason other than an assertion: {other[0].strip()}")
        elif not any(re.match(r"^E\s+(assert\b|AssertionError)", ln) for ln in lines):
            problems.append(f"{name}: failure text shows no assertion\n{text[:400]}")
    else:
        problems.append(f"{name}: test names must start with test_still_ or test_new_")
for table in (REQUIRED_STILL, REQUIRED_NEW):
    for _file, parts in table.items():
        for part in parts:
            if not any(part in n for n in seen):
                problems.append(f"missing a test whose name contains: {part}")
still = sum(1 for n in seen if n.startswith("test_still_"))
new = sum(1 for n in seen if n.startswith("test_new_"))
print(f"still={still} new={new}")
if still < 14 or new < 6:
    problems.append(f"too few tests: still={still} (need 14) new={new} (need 6)")
if problems:
    print("WHY:\n" + "\n".join(problems))
    sys.exit(1)
print("red report ok")
