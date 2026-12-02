"""Run the deterministic station-4 worker and apply its checked patch."""

from __future__ import annotations

import json
import shlex
import shutil
import subprocess
import sys
from collections.abc import Callable, Sequence
from copy import deepcopy
from datetime import datetime
from pathlib import Path
from typing import Any

from factory.checks.gap_delta import DEFAULT_ROOT
from factory.followups import _safe_id
from factory.line import StationHandler, StationResult
from factory.manifests import TaskSpec, build_manifest, write_manifest
from storygame.story_package.loader import load_story_package

from .fix_plan import lint_plan

MAX_REPLANS = 3
PROBE_CHECK_LABEL = "Check output (this plan was applied and tried in play; the replay verdict follows):"
FUN_CHECK_LABEL = (
    "Fun review feedback (this plan was applied and the story editor blocked it; its failed checks, reasons and "
    "fun_advice follow):"
)
_HAND_EDIT_KEYS = ("file", "record", "refused_command", "error")


def _repository_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _story_root(repository_root: Path) -> Path:
    try:
        relative = DEFAULT_ROOT.resolve().relative_to(_repository_root().resolve())
    except ValueError:
        relative = Path("data") / "stories" / DEFAULT_ROOT.name
    return repository_root / relative


def _inside(path: Path, parent: Path) -> bool:
    try:
        path.resolve().relative_to(parent.resolve())
    except (OSError, RuntimeError, ValueError):
        return False
    return True


def _tail(value: object, limit: int = 4000) -> str:
    if value is None:
        return ""
    if isinstance(value, bytes):
        value = value.decode(errors="replace")
    return str(value)[-limit:].strip()


def _output(completed: object) -> str:
    return "".join(
        str(value) for value in (getattr(completed, "stdout", None), getattr(completed, "stderr", None)) if value
    )


def _read_hand_edits(path: Path) -> list[dict[str, Any]]:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise ValueError("hand_edits.json is missing") from error
    except json.JSONDecodeError as error:
        raise ValueError(f"hand_edits.json is not valid JSON: {error}") from error
    if not isinstance(value, list):
        raise ValueError(f"hand_edits.json must be a list; entries found: {value!r}")
    for index, entry in enumerate(value):
        if not isinstance(entry, dict) or any(key not in entry for key in _HAND_EDIT_KEYS):
            raise ValueError(f"hand_edits.json entry {index} is missing a required key; entries found: {value!r}")
    return value


def _quote(value: str | Path) -> str:
    return shlex.quote(str(value))


def _first_difference(expected: object, actual: object, path: str = "root") -> str | None:
    if type(expected) is not type(actual):
        return f"{path}: expected {expected!r}, got {actual!r}"
    if isinstance(expected, dict):
        keys = sorted(set(expected) | set(actual), key=str)
        for key in keys:
            if key not in expected:
                return f"{path}.{key}: unexpected {actual[key]!r}"
            if key not in actual:
                return f"{path}.{key}: missing (expected {expected[key]!r})"
            if difference := _first_difference(expected[key], actual[key], f"{path}.{key}"):
                return difference
        return None
    if isinstance(expected, list):
        if len(expected) != len(actual):
            return f"{path}: expected list length {len(expected)}, got {len(actual)}"
        for index, (expected_item, actual_item) in enumerate(zip(expected, actual, strict=False)):
            if difference := _first_difference(expected_item, actual_item, f"{path}[{index}]"):
                return difference
        return None
    if expected != actual:
        return f"{path}: expected {expected!r}, got {actual!r}"
    return None


def claim_evidence_change_error(before: object, after: object, claim_id: str, group: int, phrase: str) -> str | None:
    """Return the first mismatch when a match document contains exactly one planned append."""

    if not isinstance(before, dict) or not isinstance(after, dict):
        return "claim evidence documents must be mappings"
    claims = before.get("claims")
    claim = claims.get(claim_id) if isinstance(claims, dict) else None
    action_evidence = claim.get("action_evidence") if isinstance(claim, dict) else None
    if not isinstance(action_evidence, list) or not 0 <= group < len(action_evidence):
        return "planned claim or action_evidence group is missing from HEAD"
    if not isinstance(action_evidence[group], list):
        return "planned action_evidence group is not a list"
    if phrase.casefold() in {item.casefold() for item in action_evidence[group] if isinstance(item, str)}:
        return "planned phrase was already present in the HEAD action_evidence group"
    expected = deepcopy(before)
    expected["claims"][claim_id]["action_evidence"][group].append(phrase)
    return _first_difference(expected, after)


def beat_position_error(events: Sequence[object], beat_id: str, scene_id: str) -> str | None:
    """Return an error when a beat is not placed before the first later-turn event in its scene."""

    scene_events = [event for event in events if getattr(event, "scene_id", None) == scene_id]
    beat_position = next(
        (position for position, event in enumerate(scene_events) if getattr(event, "id", None) == beat_id), None
    )
    if beat_position is None:
        return f"beat {beat_id} is missing from scene {scene_id}"

    beat = scene_events[beat_position]
    beat_turn = getattr(beat, "at_turn", None)
    later_position = next(
        (
            position
            for position, event in enumerate(scene_events)
            if position != beat_position and getattr(event, "at_turn", None) > beat_turn
        ),
        None,
    )
    expected_position = len(scene_events) - 1 if later_position is None else later_position - 1
    if beat_position == expected_position:
        return None
    if later_position is None:
        return (
            f"beat {beat_id} (turn {beat_turn}) must sit at the end of its scene's events; "
            f"it sits at position {beat_position + 1}"
        )
    later_event = scene_events[later_position]
    return (
        f"beat {beat_id} (turn {beat_turn}) must sit directly before event {getattr(later_event, 'id', None)} "
        f"(turn {getattr(later_event, 'at_turn', None)}), the first later-turn event of its scene; "
        f"it sits at position {beat_position + 1}"
    )


def wiring_spec(plan: dict, story_root_relative: str | Path) -> str:
    """Build the self-contained, story-neutral worker brief for one plan."""

    plan_json = json.dumps(plan, ensure_ascii=False, indent=2, sort_keys=True)
    scene = plan.get("scene", "<scene from plan.json>")
    if plan.get("kind") == "add_pacing_beat":
        how = f"""HOW:
Use the story CLI from the repository root and read every value from plan.json. First run
`.venv/bin/python -m storygame.story_cli new beat {scene} <id> --say '<text>' --at-turn <at_turn>`, then use
`.venv/bin/python -m storygame.story_cli set beat:<id>.when '<when mapping>'`,
`.venv/bin/python -m storygame.story_cli set beat:<id>.sets '<sets mapping>'`,
`.venv/bin/python -m storygame.story_cli set beat:<id>.trailing <trailing>`, and
`.venv/bin/python -m storygame.story_cli set beat:<id>.say[0].verbatim <verbatim>`.
The new beat is inserted directly before the first other event in this scene whose at_turn is greater than the new
beat's at_turn, or at the end when there is no such event. Keep the file's formatting and ensure `story_cli fmt --check`
still passes.
The exact address forms come from storygame/story_cmds/cmd_new.py and cmd_set.py. If the
CLI refuses a field, make the smallest hand edit necessary. The authoritative story root is {story_root_relative}."""
    elif plan.get("kind") == "edit_claim_evidence":
        claim_command = ".venv/bin/python -m storygame.story_cli set claim:<id>.action_evidence[<group>] --add "
        claim_command += "'<yaml string of the phrase>'"
        how = f"""HOW:
Use the story CLI from the repository root, reading every value from plan.json: `{claim_command}`.
Use claim_edit.claim_id, claim_edit.group, and claim_edit.phrase exactly as written. If the CLI refuses,
make the smallest hand edit in the owned match file. The authoritative story root is {story_root_relative}."""
    else:
        how = f"""HOW:
Use the story CLI from the repository root, reading the address and replacement text from
plan.json: `.venv/bin/python -m storygame.story_cli set <address> <text>`.
Copy the text character for character; never re-word it. If the CLI refuses, make the
smallest hand edit necessary. The authoritative story root is {story_root_relative}."""
    hand_edit_log = """If any CLI command refuses and you make a hand edit, record it. Before finishing, write
hand_edits.json in the root of your working directory (the worktree) as a JSON list; write [] when there were no
hand edits. Each entry
must be {\"file\": <source-relative path>, \"record\": <address or id>,
\"refused_command\": <the exact CLI command that refused>, \"error\": <its error text>}.
Keep every other record and file unchanged."""
    return f"""ROLE AND BOUNDARY:
You are the wiring worker. Apply exactly one already-approved story fix to the two owned
source files for one scene. Never edit tests, Python code, generated files, another scene,
or any other record. Never commit and never use a model or the network. The handler's
plan.json (one directory above the task workdir) is authoritative; the JSON below is a
readable copy of the same plan. Read the file rather than putting story text into a shell
command.

REASON AND EXACT FIELDS:
```json
{plan_json}
```

{how}

{hand_edit_log}
"""


def _check_extra(plan_path: Path, story_root_relative: str, ownership: list[str]) -> str:
    quoted_ownership = " ".join(_quote(path) for path in ownership)
    return f"""set -e
# Confirm the worker did not change or create an unowned path.
.venv/bin/python - {_quote(plan_path)} {_quote(story_root_relative)} {quoted_ownership} <<'PY'
import json
import shutil
import subprocess
import sys
from pathlib import Path

from storygame.story_package.loader import load_story_package
from storygame.story_source import check_source_tree
from storygame.story_source.lookup import story_text
from storygame.runtime.beat_position import beat_position_error
from factory.stations.wiring import claim_evidence_change_error

plan_path = Path(sys.argv[1])
story_root = Path(sys.argv[2])
owned = set(sys.argv[3:])
status = subprocess.run(
    ["git", "status", "--porcelain", "--untracked-files=all"],
    check=False,
    capture_output=True,
    text=True,
)
if status.returncode:
    raise SystemExit(status.stderr or "git status failed")
changed = set()
for line in status.stdout.splitlines():
    path = line[3:]
    if " -> " in path:
        path = path.split(" -> ", 1)[1]
    changed.add(path)
unexpected = sorted(changed - owned - {{"hand_edits.json"}})
if unexpected:
    raise SystemExit("files outside task ownership: " + ", ".join(unexpected))

plan = json.loads(plan_path.read_text(encoding="utf-8"))
hand_edit_keys = ("file", "record", "refused_command", "error")
hand_edits_path = Path.cwd() / "hand_edits.json"
try:
    hand_edits = json.loads(hand_edits_path.read_text(encoding="utf-8"))
except FileNotFoundError:
    raise SystemExit("hand_edits.json is missing; entries found: []")
except json.JSONDecodeError as error:
    raise SystemExit(f"hand_edits.json is not valid JSON: {{error}}; entries found: []")
if not isinstance(hand_edits, list):
    raise SystemExit(f"hand_edits.json must be a list; entries found: {{hand_edits!r}}")
missing_keys = [
    index
    for index, entry in enumerate(hand_edits)
    if not isinstance(entry, dict) or any(key not in entry for key in hand_edit_keys)
]
if missing_keys:
    raise SystemExit(
        f"hand_edits.json entries missing keys at indexes {{missing_keys}}; entries found: {{hand_edits!r}}"
    )
shutil.copyfile(hand_edits_path, plan_path.parent / "hand_edits.json")
print(f"hand edits: {{len(hand_edits)}}")
for entry in hand_edits:
    print(f"hand edit: {{entry['file']}}, {{entry['record']}}, {{entry['refused_command']}}")
package = load_story_package(story_root)
diagnostics = check_source_tree(story_root / "source")
if diagnostics:
    raise SystemExit("source diagnostics: " + "; ".join(str(item) for item in diagnostics))

if plan["kind"] == "add_pacing_beat":
    expected = plan["beat"]
    event = next((item for item in package.pacing.events if item.id == expected["id"]), None)
    if event is None:
        raise SystemExit("compiled package is missing the planned beat")
    actual_when = {{item.fact_id: item.equals for item in event.when}}
    actual_sets = {{item.fact_id: item.equals for item in event.effects}}
    if event.at_turn != expected["at_turn"] or actual_when != expected["when"] or actual_sets != expected["sets"]:
        raise SystemExit("compiled beat timing or predicates differ from plan.json")
    if event.trailing != expected["trailing"]:
        raise SystemExit("compiled beat trailing flag differs from plan.json")
    realizations = [item for item in event.realizations if not item.when]
    if len(realizations) != 1 or realizations[0].text != expected["text"]:
        raise SystemExit("compiled beat text differs from plan.json")
    if realizations[0].verbatim != expected["verbatim"]:
        raise SystemExit("compiled beat verbatim flag differs from plan.json")
    position_error = beat_position_error(package.pacing.events, expected["id"], plan["scene"])
    if position_error:
        raise SystemExit(position_error)
elif plan["kind"] == "edit_claim_evidence":
    match_paths = [path for path in owned if path.endswith(".match.yaml")]
    if len(match_paths) != 1:
        raise SystemExit("could not identify exactly one owned match file")
    match_path = match_paths[0]
    before = subprocess.run(
        ["git", "show", f"HEAD:{{match_path}}"], check=False, capture_output=True, text=True
    )
    if before.returncode:
        raise SystemExit(before.stderr or "git show failed for the owned match file")
    from storygame import fast_yaml

    before_document = fast_yaml.load(before.stdout)
    after_path = Path(match_path)
    after_document = fast_yaml.load(after_path.read_text(encoding="utf-8"), str(after_path))
    edit = plan["claim_edit"]
    failure = claim_evidence_change_error(
        before_document, after_document, edit["claim_id"], edit["group"], edit["phrase"]
    )
    if failure:
        raise SystemExit("claim evidence content differs: " + failure)
else:
    address = plan["set_text"]["address"]
    if story_text(address, package=package) != plan["set_text"]["text"]:
        raise SystemExit("compiled claim text differs from plan.json")
PY
.venv/bin/python -m storygame.story_cli fmt --check
start=$(date +%s)
set +e
.venv/bin/python -m pytest -q -p no:cacheprovider -n 0 tests/test_game_path_completion.py
test_status=$?
set -e
took=$(( $(date +%s) - start ))
echo "game-path completion tests took $took s (budget 300 s)"
[ "$test_status" -eq 0 ]
[ "$took" -le 300 ]
"""


def _default_run_ringer(manifest_path: Path, ringer_path: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(ringer_path), "run", str(manifest_path), "--identity", "factory", "--no-dashboard"],
        cwd=manifest_path.parent,
        check=False,
        capture_output=True,
        text=True,
        timeout=3600,
    )


def _run_git(
    run: Callable[..., subprocess.CompletedProcess], command: list[str], cwd: Path
) -> subprocess.CompletedProcess | None:
    try:
        return run(command, cwd=cwd, check=False, capture_output=True, text=True)
    except (OSError, subprocess.TimeoutExpired):
        return None


def _clear_previous(
    repository_root: Path, ticket_dir: Path, run: Callable[..., subprocess.CompletedProcess]
) -> str | None:
    tree = ticket_dir / "tree"
    if tree.exists() or tree.is_symlink():
        completed = _run_git(run, ["git", "worktree", "remove", "--force", str(tree)], repository_root)
        if completed is None or completed.returncode != 0:
            return _tail(_output(completed)) or f"could not remove prior tree: {tree}"
    for path in (
        ticket_dir / "manifest.json",
        ticket_dir / "plan.json",
        ticket_dir / "hand_edits.json",
        ticket_dir / "out",
        ticket_dir / "ringer",
    ):
        try:
            if path.is_dir() and not path.is_symlink():
                shutil.rmtree(path)
            elif path.exists() or path.is_symlink():
                path.unlink()
        except OSError as error:
            return str(error)
    completed = _run_git(run, ["git", "worktree", "prune"], repository_root)
    if completed is None or completed.returncode != 0:
        return _tail(_output(completed)) or "could not prune prior worktrees"
    return None


def _write_attempt(
    repository_root: Path,
    ticket_dir: Path,
    safe_id: str,
    plan: dict,
    story_root: Path,
    ownership: list[str],
    max_attempts: int,
) -> tuple[Path, Path]:
    ticket_dir.mkdir(parents=True, exist_ok=True)
    ringer_dir = ticket_dir / "ringer"
    ringer_dir.mkdir()
    plan_path = ticket_dir / "plan.json"
    plan_path.write_text(json.dumps(plan, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    story_root_relative = story_root.relative_to(repository_root).as_posix()
    manifest = build_manifest(
        run_name=f"factory-wiring-{safe_id}",
        repo=str(repository_root),
        workdir=str(ringer_dir),
        tasks=[
            TaskSpec(
                key="wire",
                task_type="code-fix",
                spec_body=wiring_spec(plan, story_root_relative),
                verified=(
                    "The compiled package holds the exact plan text, the story source formats cleanly, "
                    "and the game-path completion tests pass."
                ),
                ownership=ownership,
                tests=["tests/test_game_path_completion.py"],
                check_extra=_check_extra(plan_path, story_root_relative, ownership),
                engine="codex",
                effort="medium",
                max_attempts=max_attempts,
                check_timeout_s=300,
            )
        ],
    )
    manifest_path = ticket_dir / "manifest.json"
    write_manifest(manifest, manifest_path)
    return manifest_path, ringer_dir


def wiring_handler(
    root: Path | None = None,
    run_ringer: Callable[[Path, Path], subprocess.CompletedProcess] | None = None,
    run: Callable[..., subprocess.CompletedProcess] = subprocess.run,
    now_fn: Callable[[], datetime] = datetime.now,
    guard_call: Callable[[Callable[[], object]], object] | None = None,
    planner: Callable[..., Any] | None = None,
) -> StationHandler:
    """Return the station-4 handler that runs and applies one checked worker patch."""

    del now_fn
    repository_root = Path(root) if root is not None else _repository_root()

    def handle(ticket, now: datetime) -> StationResult:
        payload = ticket.payload
        working_payload = dict(payload)
        plan = working_payload.get("plan")
        planner_driven = not isinstance(plan, dict)
        probe_retry = (
            planner_driven
            and isinstance(working_payload.get("feedback_plan"), dict)
            and isinstance(working_payload.get("probe_feedback"), str)
        )
        fun_retry = (
            planner_driven
            and isinstance(working_payload.get("feedback_plan"), dict)
            and isinstance(working_payload.get("fun_feedback"), str)
        )
        workspace_value = working_payload.get("workspace")
        planner_tokens = 0
        if planner_driven and planner is None:
            return StationResult(False, "wiring", "missing payload key: plan")
        if not isinstance(workspace_value, str):
            return StationResult(False, "wiring", "missing payload key: workspace")

        story_root = _story_root(repository_root)
        try:
            package = load_story_package(story_root)
            if planner_driven:
                if probe_retry:
                    planner_kwargs = {
                        "feedback_plan": working_payload["feedback_plan"],
                        "check_output": working_payload["probe_feedback"],
                        "check_label": PROBE_CHECK_LABEL,
                    }
                elif fun_retry:
                    planner_kwargs = {
                        "feedback_plan": working_payload["feedback_plan"],
                        "check_output": working_payload["fun_feedback"],
                        "check_label": FUN_CHECK_LABEL,
                    }
                else:
                    planner_kwargs = {}
                outcome = planner(ticket, package, now, **planner_kwargs)
                planner_tokens = outcome.tokens
                plan = outcome.plan
                if not isinstance(plan, dict):
                    return StationResult(
                        False,
                        "wiring",
                        "\n".join(outcome.problems),
                        tokens=planner_tokens,
                    )
                working_payload["plan"] = plan
            ticket_payload = dict(working_payload)
            ticket_payload.setdefault("scene", ticket.scene)
            problems = lint_plan(plan, ticket_payload, package)
        except (OSError, TypeError, ValueError, KeyError) as error:
            return StationResult(False, "wiring", _tail(str(error) or error.__class__.__name__), tokens=planner_tokens)
        if problems:
            return StationResult(False, "wiring", "\n".join(problems), tokens=planner_tokens)

        workspace = Path(workspace_value).expanduser()
        try:
            workspace = workspace.resolve()
            repository_resolved = repository_root.resolve()
        except (OSError, RuntimeError, ValueError) as error:
            return StationResult(False, "wiring", str(error), tokens=planner_tokens)
        if _inside(workspace, repository_resolved):
            return StationResult(False, "wiring", "workspace must be outside the repository", tokens=planner_tokens)

        safe_id = _safe_id(ticket.id)
        ticket_dir = workspace / safe_id
        cleanup_error = _clear_previous(repository_root, ticket_dir, run)
        if cleanup_error:
            return StationResult(False, "wiring", cleanup_error, tokens=planner_tokens)

        source_dir = story_root / "source" / "scenes"
        ownership = []
        for suffix in (f"{plan['scene']}.yaml", f"{plan['scene']}.match.yaml"):
            candidate = source_dir / suffix
            if candidate.is_file():
                ownership.append(candidate.relative_to(repository_root).as_posix())
        if not ownership:
            return StationResult(
                False, "wiring", "no owned source files exist for the plan scene", tokens=planner_tokens
            )

        ringer = working_payload.get("ringer", "~/dev/ringer/ringer.py")
        if not isinstance(ringer, str):
            return StationResult(False, "wiring", "ringer must be a path string", tokens=planner_tokens)
        ringer_path = Path(ringer).expanduser()
        runner = run_ringer or _default_run_ringer
        max_rounds = MAX_REPLANS if planner_driven else 1
        patch_path: Path
        for round_number in range(max_rounds):
            if round_number:
                cleanup_error = _clear_previous(repository_root, ticket_dir, run)
                if cleanup_error:
                    return StationResult(False, "wiring", cleanup_error, tokens=planner_tokens)
            try:
                manifest_path, ringer_dir = _write_attempt(
                    repository_root,
                    ticket_dir,
                    safe_id,
                    plan,
                    story_root,
                    ownership,
                    max_attempts=1 if planner_driven else 2,
                )
            except (OSError, ValueError, AssertionError, KeyError) as error:
                return StationResult(
                    False,
                    "wiring",
                    _tail(str(error) or error.__class__.__name__),
                    tokens=planner_tokens,
                )
            try:

                def invoke(manifest_path: Path = manifest_path) -> subprocess.CompletedProcess:
                    return runner(manifest_path, ringer_path)

                completed = guard_call(invoke) if guard_call is not None else invoke()
            except (OSError, subprocess.TimeoutExpired, TypeError, ValueError) as error:
                return StationResult(
                    False, "wiring", _tail(str(error) or error.__class__.__name__), tokens=planner_tokens
                )
            output = _output(completed)
            returncode = getattr(completed, "returncode", 1)
            patch_path = ringer_dir / "wire.patch"
            if returncode == 0 and patch_path.is_file() and patch_path.stat().st_size:
                break
            failure_output = _tail(output)
            if not failure_output:
                failure_output = (
                    f"Ringer exited with status {returncode}"
                    if returncode != 0
                    else "Ringer produced a missing or empty patch"
                )
            if not planner_driven or round_number == max_rounds - 1:
                return StationResult(False, "wiring", failure_output, tokens=planner_tokens)
            try:
                outcome = planner(
                    ticket,
                    package,
                    now,
                    feedback_plan=plan,
                    check_output=_tail(output),
                )
                planner_tokens += outcome.tokens
                plan = outcome.plan
                if not isinstance(plan, dict):
                    return StationResult(
                        False,
                        "wiring",
                        "\n".join(outcome.problems),
                        tokens=planner_tokens,
                    )
                working_payload["plan"] = plan
                ticket_payload = dict(working_payload)
                ticket_payload.setdefault("scene", ticket.scene)
                problems = lint_plan(plan, ticket_payload, package)
            except (OSError, TypeError, ValueError, KeyError) as error:
                return StationResult(
                    False, "wiring", _tail(str(error) or error.__class__.__name__), tokens=planner_tokens
                )
            if problems:
                return StationResult(False, "wiring", "\n".join(problems), tokens=planner_tokens)
        else:
            return StationResult(False, "wiring", "Ringer produced a missing or empty patch", tokens=planner_tokens)

        tree = ticket_dir / "tree"
        added = _run_git(run, ["git", "worktree", "add", "--detach", str(tree), "HEAD"], repository_root)
        if added is None or added.returncode != 0:
            return StationResult(
                False,
                "wiring",
                _tail(_output(added)) or "could not create ticket worktree",
                tokens=planner_tokens,
            )
        venv_link = tree / ".venv"
        try:
            if not venv_link.exists() and not venv_link.is_symlink():
                venv_link.symlink_to(repository_root / ".venv")
        except OSError as error:
            return StationResult(False, "wiring", str(error), tokens=planner_tokens)
        applied = _run_git(run, ["git", "apply", "--exclude=hand_edits.json", str(patch_path)], tree)
        if applied is None or applied.returncode != 0:
            return StationResult(
                False,
                "wiring",
                _tail(_output(applied)) or "patch did not apply",
                tokens=planner_tokens,
            )
        try:
            hand_edits = _read_hand_edits(ticket_dir / "hand_edits.json")
        except (OSError, ValueError) as error:
            return StationResult(False, "wiring", str(error), tokens=planner_tokens)
        result_lines = [f"tree={tree} patch={patch_path}", f"hand edits: {len(hand_edits)}"]
        result_lines.extend(
            f"hand edit: {entry['file']}, {entry['record']}, {entry['refused_command']}" for entry in hand_edits
        )
        return StationResult(True, "wiring", "\n".join(result_lines), tokens=planner_tokens)

    return handle
