from pathlib import Path

import pytest

from storygame.story_package import loader
from storygame.story_package.loader import StoryPackageError, load_legacy_story_package


def test_load_legacy_story_package_missing_folder_raises_story_package_error(tmp_path: Path) -> None:
    with pytest.raises(StoryPackageError):
        load_legacy_story_package(tmp_path / "missing")


@pytest.mark.parametrize("force_oserror", [False, True])
def test_cached_loader_fallback_passes_cast(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, force_oserror: bool
) -> None:
    root = tmp_path / "missing"
    if force_oserror:
        root.mkdir()
        monkeypatch.setattr(loader, "_story_package_fingerprint", lambda _root: (_ for _ in ()).throw(OSError))

    cast = {"hero": {"name": "Ada"}}
    received: list[tuple[Path, object]] = []

    def uncached(path: Path, received_cast: object) -> object:
        received.append((path, received_cast))
        return object()

    loader._load_cached_story_package(root, uncached, namespace="test", cast=cast)  # type: ignore[arg-type]

    assert received == [(root, cast)]
