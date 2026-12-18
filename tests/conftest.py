from __future__ import annotations

import ast
import asyncio
import inspect
import json
import os
import textwrap
import time
import urllib.request
from collections import Counter
from collections.abc import Mapping, Sequence
from pathlib import Path
from statistics import median
from typing import Any

import pytest


class _CaseInsensitiveHeaders(dict[str, str]):
    def __getitem__(self, key: str) -> str:
        wanted = key.casefold()
        for actual, value in self.items():
            if actual.casefold() == wanted:
                return value
        raise KeyError(key)

    def get(self, key: str, default: str | None = None) -> str | None:
        try:
            return self[key]
        except KeyError:
            return default


class _SyncASGIResponse:
    def __init__(self, status_code: int, headers: list[tuple[bytes, bytes]], body: bytes) -> None:
        self.status_code = status_code
        self.headers = _CaseInsensitiveHeaders(
            {key.decode("latin-1"): value.decode("latin-1") for key, value in headers}
        )
        self.content = body

    @property
    def text(self) -> str:
        return self.content.decode("utf-8")

    def json(self) -> Any:
        return json.loads(self.text)


class _SyncASGITestClient:
    """Small TestClient-compatible adapter for the installed httpx2/AnyIO stack.

    The pinned test dependency's blocking portal deadlocks in this execution
    environment after FastAPI completes a handler. Running the ASGI call on a
    fresh asyncio loop retains the real FastAPI routing/middleware path while
    keeping the compatibility surface used by the tests.
    """

    __test__ = False

    def __init__(self, app: Any, base_url: str = "http://testserver", **_: Any) -> None:
        self.app = app
        self.base_url = base_url.rstrip("/")

    def __enter__(self) -> _SyncASGITestClient:
        return self

    def __exit__(self, *_args: Any) -> None:
        return None

    def request(
        self,
        method: str,
        url: str,
        *,
        json: Any = None,
        content: bytes | str | None = None,
        headers: dict[str, str] | None = None,
        **_: Any,
    ) -> _SyncASGIResponse:
        from urllib.parse import urlsplit

        target = urlsplit(url if url.startswith("http") else f"{self.base_url}{url}")
        body = json_module.dumps(json).encode("utf-8") if json is not None else content
        if isinstance(body, str):
            body = body.encode("utf-8")
        body = body or b""
        request_headers = [(b"user-agent", b"testclient")]
        supplied_headers = {key.casefold(): value for key, value in (headers or {}).items()}
        if json is not None:
            supplied_headers.setdefault("content-type", "application/json")
        supplied_headers.setdefault("content-length", str(len(body)))
        request_headers.extend(
            (key.encode("latin-1"), value.encode("latin-1")) for key, value in supplied_headers.items()
        )
        result: dict[str, Any] = {"status": None, "headers": [], "body": bytearray()}
        received = False

        async def receive() -> dict[str, Any]:
            nonlocal received
            if received:
                return {"type": "http.disconnect"}
            received = True
            return {"type": "http.request", "body": body, "more_body": False}

        async def send(message: dict[str, Any]) -> None:
            if message["type"] == "http.response.start":
                result["status"] = message["status"]
                result["headers"] = message.get("headers", [])
            elif message["type"] == "http.response.body":
                result["body"].extend(message.get("body", b""))

        scope = {
            "type": "http",
            "asgi": {"version": "3.0"},
            "http_version": "1.1",
            "method": method.upper(),
            "path": target.path or "/",
            "raw_path": (target.path or "/").encode("utf-8"),
            "root_path": "",
            "scheme": target.scheme or "http",
            "query_string": target.query.encode("ascii"),
            "headers": request_headers,
            "client": ("testclient", 50000),
            "server": (target.hostname or "testserver", target.port or 80),
            "extensions": {"http.response.debug": {}},
            "state": {},
        }
        asyncio.run(self.app(scope, receive, send))
        return _SyncASGIResponse(result["status"], result["headers"], bytes(result["body"]))

    def get(self, url: str, **kwargs: Any) -> _SyncASGIResponse:
        return self.request("GET", url, **kwargs)

    def options(self, url: str, **kwargs: Any) -> _SyncASGIResponse:
        return self.request("OPTIONS", url, **kwargs)

    def post(self, url: str, **kwargs: Any) -> _SyncASGIResponse:
        return self.request("POST", url, **kwargs)


json_module = json


def _install_test_client_compatibility() -> None:
    import fastapi.routing
    import fastapi.testclient as fastapi_testclient
    import starlette.concurrency
    import starlette.routing
    import starlette.testclient as starlette_testclient

    async def run_in_threadpool_compat(func: Any, *args: Any, **kwargs: Any) -> Any:
        return func(*args, **kwargs)

    fastapi.routing.run_in_threadpool = run_in_threadpool_compat
    starlette.routing.run_in_threadpool = run_in_threadpool_compat
    starlette.concurrency.run_in_threadpool = run_in_threadpool_compat
    fastapi_testclient.TestClient = _SyncASGITestClient
    starlette_testclient.TestClient = _SyncASGITestClient


_install_test_client_compatibility()

TIERS = ("unit", "component", "integration", "evaluation")
QUALITY_TIERS = ("runtime_safety", "authoring_quality")
_AUTHORING_QUALITY_FILES = {"test_markdown_story_package.py"}
_HEALTH: dict[str, dict[str, Any]] = {}
_XDIST_REPORTS: dict[str, dict[str, float]] = {}
_COLLECTED_ITEMS: tuple[pytest.Item, ...] = ()
_SESSION_WALL = 0.0
_SESSION_CPU = 0.0


_INTEGRATION_FILES = {
    "test_game_path_journeys.py",
    "test_knowledge_leakage_matrix.py",
    "test_phase3_evidence.py",
    "test_phase4_evidence.py",
    "test_scene_progression_phase4.py",
    "test_scene_runtime_phase2.py",
    "test_web_demo.py",
}
_COMPONENT_FILES = {
    "test_cloudflare_transport.py",
    "test_scene_context.py",
}


def _tier_for_path(path: Path) -> str:
    if path.name in _INTEGRATION_FILES:
        return "integration"
    if path.name in _COMPONENT_FILES:
        return "component"
    return "unit"


def _quality_tier_for_path(path: Path) -> str:
    if path.name in _AUTHORING_QUALITY_FILES:
        return "authoring_quality"
    return "runtime_safety"


def _test_file_key(path: str | Path) -> str:
    """Return the repository-relative key used by the duration report."""
    path = Path(path)
    parts = path.parts
    if "tests" in parts:
        return Path(*parts[parts.index("tests") :]).as_posix()
    return path.as_posix()


def assign_test_nodes_to_shards(
    file_nodes: Mapping[str, Sequence[str]], shard_count: int, durations: Mapping[str, float]
) -> dict[str, int]:
    """Assign collected node IDs to deterministic, duration-balanced shards."""
    if shard_count < 1:
        raise ValueError("shard_count must be at least 1")
    if not file_nodes:
        return {}

    normalized_nodes = {_test_file_key(path): tuple(sorted(nodeids)) for path, nodeids in file_nodes.items()}
    normalized_durations = {_test_file_key(path): float(weight) for path, weight in durations.items()}
    listed_weights = tuple(normalized_durations.values())
    default_weight = float(median(listed_weights)) if listed_weights else 1.0
    weights = {path: normalized_durations.get(path, default_weight) for path in normalized_nodes}
    total_weight = sum(weights.values())
    heavy_path = max(normalized_nodes, key=lambda path: (weights[path], path))
    split_path = heavy_path if total_weight and weights[heavy_path] > total_weight * 0.4 else None

    if split_path is None:
        whole_file_loads = [0.0] * shard_count
        for path in sorted(normalized_nodes, key=lambda path: (-weights[path], path)):
            shard = min(range(shard_count), key=lambda index: (whole_file_loads[index], index))
            whole_file_loads[shard] += weights[path]
        if min(whole_file_loads) and (max(whole_file_loads) - min(whole_file_loads)) / min(whole_file_loads) >= 0.15:
            # A dominant file can be below 40% yet still make the requested balance impossible.
            split_path = heavy_path

    split_paths: set[str] = set()
    if split_path is not None:
        split_paths.add(split_path)

    while True:
        assignments: dict[str, int] = {}
        loads = [0.0] * shard_count
        for path in sorted(split_paths):
            # A very large file would dominate one shard, so spread its node IDs across the least-loaded shards.
            split_nodes = normalized_nodes[path]
            node_weight = weights[path] / len(split_nodes)
            for nodeid in split_nodes:
                shard = min(range(shard_count), key=lambda index: (loads[index], index))
                assignments[nodeid] = shard
                loads[shard] += node_weight

        files = sorted(
            (path for path in normalized_nodes if path not in split_paths), key=lambda path: (-weights[path], path)
        )
        for path in files:
            shard = min(range(shard_count), key=lambda index: (loads[index], index))
            for nodeid in normalized_nodes[path]:
                assignments[nodeid] = shard
            loads[shard] += weights[path]

        if not files or not min(loads) or (max(loads) - min(loads)) / min(loads) < 0.15:
            return assignments
        split_paths.add(files[0])


def _load_shard_durations() -> dict[str, float]:
    report = json.loads(Path(__file__).with_name("shard_durations.json").read_text(encoding="utf-8"))
    return {str(path): float(weight) for path, weight in report["files"].items()}


def pytest_addoption(parser: pytest.Parser) -> None:
    group = parser.getgroup("test-suite-health")
    group.addoption("--tier-report", default="", help="Write tier, timing, and construction counts as JSON.")
    group.addoption("--shard-index", type=int, default=0, help="Index of the test shard to run.")
    group.addoption("--shard-count", type=int, default=1, help="Number of test shards.")
    group.addoption("--run-nightly", action="store_true", help="Include tests marked nightly.")
    group.addoption("--run-in-flux", action="store_true", help="Include tests marked story_in_flux.")
    group.addoption(
        "--strict-test-budgets", action="store_true", help="Fail when unit/component test budgets are exceeded."
    )


def _duplicate_definitions(path: Path) -> list[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    names = [node.name for node in ast.walk(tree) if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))]
    return sorted(name for name, count in Counter(names).items() if count > 1 and name.startswith("test_"))


def pytest_configure(config: pytest.Config) -> None:
    for tier in TIERS:
        config.addinivalue_line("markers", f"{tier}: test-suite performance tier")
    config.addinivalue_line("markers", "runtime_safety: runtime safety and behavior contract")
    config.addinivalue_line("markers", "authoring_quality: offline authoring completeness and causal-quality contract")


def pytest_sessionstart(session: pytest.Session) -> None:
    global _SESSION_WALL, _SESSION_CPU
    _SESSION_WALL = time.perf_counter()
    _SESSION_CPU = time.process_time()


def pytest_runtest_setup(item: pytest.Item) -> None:
    _HEALTH[item.nodeid] = {"setup_seconds": time.perf_counter()}


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_call(item: pytest.Item) -> Any:
    record = _HEALTH[item.nodeid]
    setup_started = float(record["setup_seconds"])
    record["setup_seconds"] = time.perf_counter() - setup_started
    call_started = time.perf_counter()
    yield
    record["call_seconds"] = time.perf_counter() - call_started


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_teardown(item: pytest.Item, nextitem: pytest.Item | None) -> Any:
    if item.nodeid not in _HEALTH:
        yield
        return
    record = _HEALTH[item.nodeid]
    record["teardown_started"] = time.perf_counter()
    outcome = yield
    teardown_started = record.pop("teardown_started", None)
    if teardown_started is not None:
        record["teardown_seconds"] = time.perf_counter() - float(teardown_started)
    record["runtime"] = {}
    outcome.get_result()


def pytest_runtest_logreport(report: pytest.TestReport) -> None:
    if not hasattr(report, "node"):
        return
    timings = _XDIST_REPORTS.setdefault(report.nodeid, {})
    timings[report.when] = report.duration


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    global _COLLECTED_ITEMS
    if not config.getoption("--run-nightly"):
        nightly = [item for item in items if item.get_closest_marker("nightly") is not None]
        if nightly:
            config.hook.pytest_deselected(items=nightly)
            items[:] = [item for item in items if item.get_closest_marker("nightly") is None]
    if not config.getoption("--run-in-flux"):
        story_in_flux = [item for item in items if item.get_closest_marker("story_in_flux") is not None]
        if story_in_flux:
            config.hook.pytest_deselected(items=story_in_flux)
            items[:] = [item for item in items if item.get_closest_marker("story_in_flux") is None]
    if not hasattr(config, "workerinput"):
        _COLLECTED_ITEMS = tuple(items)
    duplicate_errors: list[str] = []
    seen_paths: set[Path] = set()
    for item in items:
        path = Path(str(item.fspath))
        if path not in seen_paths:
            seen_paths.add(path)
            duplicates = _duplicate_definitions(path)
            if duplicates:
                duplicate_errors.append(f"{path}: {', '.join(duplicates)}")
        markers = [tier for tier in TIERS if item.get_closest_marker(tier) is not None]
        if not markers:
            item.add_marker(getattr(pytest.mark, _tier_for_path(path)))
        elif len(markers) != 1:
            duplicate_errors.append(f"{item.nodeid}: expected exactly one test tier, got {markers}")
        quality_markers = [tier for tier in QUALITY_TIERS if item.get_closest_marker(tier) is not None]
        if not quality_markers:
            item.add_marker(getattr(pytest.mark, _quality_tier_for_path(path)))
        elif len(quality_markers) != 1:
            duplicate_errors.append(f"{item.nodeid}: expected exactly one quality tier, got {quality_markers}")
    if duplicate_errors:
        raise pytest.UsageError("Test-suite collection guard failed:\n" + "\n".join(duplicate_errors))
    shard_index = config.getoption("--shard-index")
    shard_count = config.getoption("--shard-count")
    if shard_count < 1:
        raise pytest.UsageError("--shard-count must be at least 1")
    if shard_index not in range(shard_count):
        raise pytest.UsageError("--shard-index must be in range(--shard-count)")
    if shard_count > 1:
        file_nodes: dict[str, list[str]] = {}
        for item in items:
            file_nodes.setdefault(_test_file_key(item.fspath), []).append(item.nodeid)
        assignments = assign_test_nodes_to_shards(file_nodes, shard_count, _load_shard_durations())
        kept_nodeids = {nodeid for nodeid, assigned_shard in assignments.items() if assigned_shard == shard_index}
        deselected = [item for item in items if item.nodeid not in kept_nodeids]
        if deselected:
            config.hook.pytest_deselected(items=deselected)
        items[:] = [item for item in items if item.nodeid in kept_nodeids]


def pytest_collection_finish(session: pytest.Session) -> None:
    global _COLLECTED_ITEMS
    if not hasattr(session.config, "workerinput") and bool(session.config.getoption("numprocesses", 0)):
        _COLLECTED_ITEMS = tuple(session.items)
    counts = Counter(
        next((tier for tier in QUALITY_TIERS if item.get_closest_marker(tier)), "unknown") for item in session.items
    )
    terminal_reporter = session.config.pluginmanager.get_plugin("terminalreporter")
    if terminal_reporter is not None:
        terminal_reporter.write_line(
            "Quality-suite collection (informational): " + ", ".join(f"{tier}={counts[tier]}" for tier in QUALITY_TIERS)
        )


def _source_construction_counts(item: pytest.Item) -> Counter[str]:
    """Count direct construction/orchestration calls without profiling every Python call."""

    try:
        source = inspect.getsource(item.obj)
    except (OSError, TypeError):
        return Counter()
    tree = ast.parse(textwrap.dedent(source))
    counts: Counter[str] = Counter()
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        if isinstance(node.func, ast.Name):
            name = node.func.id
        elif isinstance(node.func, ast.Attribute):
            name = node.func.attr
        else:
            name = ""
        if name in {"build_default_state", "run_turn", "TestClient", "SqliteSaveStore"}:
            counts[name] += 1
    return counts


@pytest.fixture(autouse=True)
def _record_test_health(request: pytest.FixtureRequest) -> Any:
    started = time.perf_counter()
    yield
    elapsed = time.perf_counter() - started
    counts = _source_construction_counts(request.node)
    request.node._test_health = {"seconds": elapsed, "constructions": dict(counts)}  # type: ignore[attr-defined]
    tier = next((name for name in TIERS if request.node.get_closest_marker(name)), "unknown")
    budgets = {"unit": (5, 1.0), "component": (30, 2.0)}
    if request.config.getoption("--strict-test-budgets") and tier in budgets:
        build_limit, seconds_limit = budgets[tier]
        builds = counts["build_default_state"]
        assert builds <= build_limit, f"{tier} test built {builds} full worlds (budget {build_limit})"
        assert elapsed <= seconds_limit, f"{tier} test took {elapsed:.2f}s (budget {seconds_limit:.2f}s)"


def pytest_sessionfinish(session: pytest.Session, exitstatus: int) -> None:
    report_path = str(session.config.getoption("--tier-report"))
    if not report_path:
        return
    records = getattr(session, "items", [])
    is_xdist_controller = not hasattr(session.config, "workerinput") and bool(
        session.config.getoption("numprocesses", 0)
    )
    if is_xdist_controller and not records:
        records = _COLLECTED_ITEMS or tuple(_XDIST_REPORTS)
    summary: dict[str, Any] = {
        "exit_status": exitstatus,
        "tests": len(records),
        "tiers": Counter(),
        "quality_tiers": Counter(),
        "construction_counts": Counter(),
        "runtime_counts": Counter(),
        "runtime_counts_by_tier": {},
        "timing": {
            "wall_seconds": time.perf_counter() - _SESSION_WALL,
            "cpu_seconds": time.process_time() - _SESSION_CPU,
        },
        "slowest": [],
        "top20_by_call_time": [],
        "top20_by_setup_time": [],
    }
    use_controller_timings = is_xdist_controller and not _HEALTH
    measured_timings = _XDIST_REPORTS if use_controller_timings else _HEALTH
    timings: list[dict[str, Any]] = []
    file_seconds: dict[str, float] = {}
    for item in records:
        nodeid = item if isinstance(item, str) else item.nodeid
        path = Path(nodeid.split("::", 1)[0])
        tier = (
            next((name for name in TIERS if item.get_closest_marker(name)), "unknown")
            if not isinstance(item, str)
            else _tier_for_path(path)
        )
        quality_tier = (
            next((name for name in QUALITY_TIERS if item.get_closest_marker(name)), "unknown")
            if not isinstance(item, str)
            else _quality_tier_for_path(path)
        )
        summary["tiers"][tier] += 1
        summary["quality_tiers"][quality_tier] += 1
        health = getattr(item, "_test_health", {}) if not isinstance(item, str) else {}
        for name, count in health.get("constructions", {}).items():
            summary["construction_counts"][name] += count
        measured = measured_timings.get(nodeid, {})
        runtime = measured.get("runtime", {})
        tier_runtime = summary["runtime_counts_by_tier"].setdefault(tier, Counter())
        for name, count in runtime.items():
            if "." not in name:
                summary["runtime_counts"][name] += count
                tier_runtime[name] += count
        setup_seconds = float(measured.get("setup_seconds", 0.0))
        call_seconds = float(measured.get("call_seconds", 0.0))
        teardown_seconds = float(measured.get("teardown_seconds", 0.0))
        if use_controller_timings:
            setup_seconds = float(measured.get("setup", 0.0))
            call_seconds = float(measured.get("call", 0.0))
            teardown_seconds = float(measured.get("teardown", 0.0))
        file_key = _test_file_key(item.fspath if not isinstance(item, str) else path)
        file_seconds[file_key] = file_seconds.get(file_key, 0.0) + setup_seconds + call_seconds + teardown_seconds
        timings.append(
            {
                "nodeid": nodeid,
                "tier": tier,
                "setup_seconds": setup_seconds,
                "call_seconds": call_seconds,
                "teardown_seconds": teardown_seconds,
                "seconds": health.get("seconds", 0.0)
                if not use_controller_timings
                else setup_seconds + call_seconds + teardown_seconds,
                "constructions": health.get("constructions", {}),
                "runtime": {name: count for name, count in runtime.items() if "." not in name},
                "commands": [
                    name.removeprefix("complete_turn.command.")
                    for name in runtime
                    if name.startswith("complete_turn.command.")
                ],
            }
        )
    summary["tiers"] = dict(summary["tiers"])
    summary["quality_tiers"] = dict(summary["quality_tiers"])
    summary["construction_counts"] = dict(summary["construction_counts"])
    summary["runtime_counts"] = dict(summary["runtime_counts"])
    summary["runtime_counts_by_tier"] = {
        tier: dict(counts) for tier, counts in summary["runtime_counts_by_tier"].items()
    }
    summary["file_seconds"] = {path: round(file_seconds[path], 2) for path in sorted(file_seconds)}
    summary["slowest"] = sorted(timings, key=lambda row: row["seconds"], reverse=True)[:50]
    summary["top20_by_call_time"] = sorted(timings, key=lambda row: row["call_seconds"], reverse=True)[:20]
    summary["top20_by_setup_time"] = sorted(timings, key=lambda row: row["setup_seconds"], reverse=True)[:20]
    target = Path(report_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")


@pytest.fixture(autouse=True)
def _block_outbound_network(request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch) -> None:
    if request.node.get_closest_marker("live_e2e"):
        return

    def _blocked_urlopen(*args, **kwargs):  # noqa: ANN002, ANN003
        raise RuntimeError("Outbound network is disabled in tests. Mock urllib.request.urlopen in this test.")

    monkeypatch.setattr(urllib.request, "urlopen", _blocked_urlopen)
    # The transport imports urlopen by name, so patching urllib.request alone leaves it reachable.
    monkeypatch.setattr("storygame.runtime.cloudflare.urlopen", _blocked_urlopen)


@pytest.fixture(autouse=True)
def _restore_environment() -> Any:
    """Prevent a test or script that writes os.environ directly from leaking into later tests."""
    snapshot = dict(os.environ)
    yield
    for name in list(os.environ):
        if name not in snapshot:
            del os.environ[name]
    os.environ.update(snapshot)


@pytest.fixture
def provider_opening_story(tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Load continuity-initiative with scene 1A's scripted-opening flag removed.

    Scene 1A opens on its scripted text alone. Tests that exercise the provider's
    opening continuation still need a story whose first scene asks the provider,
    so this serves a copy without the flag wherever the real story would load.
    """

    import sys

    from storygame.story_package import loader
    from tests.story_source.helpers import compiled_story_copy, patch_source

    source = Path("data/stories/continuity-initiative").resolve()
    root = compiled_story_copy(tmp_path_factory.mktemp("provider-opening"))
    patch_source(root / "source", "scenes/1A.yaml", "scripted_opening", False)
    real_load = loader.load_story_package

    def load(path: Path | str, *args: Any, **kwargs: Any) -> Any:
        return real_load(root if Path(path).resolve() == source else path, *args, **kwargs)

    for module in list(sys.modules.values()):
        if getattr(module, "load_story_package", None) is real_load:
            monkeypatch.setattr(module, "load_story_package", load)
    return root


@pytest.fixture
def provider_opening_package(provider_opening_story: Path) -> Any:
    """The provider-opening copy of continuity-initiative, loaded."""

    from storygame.story_package.loader import load_story_package

    return load_story_package(provider_opening_story)
