"""Judge a junit report: test_still_* must pass; test_new_* must fail on an assertion only."""
import re
import sys
import xml.etree.ElementTree as ET

REQUIRED_STILL = [
    "exact_name_still_binds", "exact_match_wins_over_the_plural_form", "one_word_part_of_a_name_stays_unavailable",
    "unknown_name_stays_unavailable", "matching_ids_is_unchanged", "made_from_plural_name_still_passes",
]
REQUIRED_NEW = [
    "singular_name_binds_to_the_plural_thing", "plural_name_binds_to_the_singular_thing",
    "new_name_available_refuses_the_singular_of_a_listed_thing", "made_from_singular_name_passes",
    "paper_airplane_with_singular_made_from_is_accepted", "loose_matching_ids_world_method",
]
cases = ET.parse(sys.argv[1]).getroot().iter("testcase")
seen, problems = {}, []
for case in cases:
    fail, err, skip = case.find("failure"), case.find("error"), case.find("skipped")
    status = "skip" if skip is not None else "error" if err is not None else "fail" if fail is not None else "pass"
    text = ((fail.text or "") + (fail.get("message") or "")) if fail is not None else ""
    seen[case.get("name")] = (status, text)
for name, (status, text) in sorted(seen.items()):
    if name.startswith("test_still_"):
        if status != "pass":
            problems.append(f"{name}: expected pass today, got {status}\n{text[:600]}")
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
        problems.append(f"{name}: names must start with test_still_ or test_new_")
for part in REQUIRED_STILL + REQUIRED_NEW:
    if not any(part in n for n in seen):
        problems.append(f"missing a test whose name contains: {part}")
print(f"still={sum(n.startswith('test_still_') for n in seen)} new={sum(n.startswith('test_new_') for n in seen)}")
if problems:
    print("WHY:\n" + "\n".join(problems))
    sys.exit(1)
print("red report ok")
