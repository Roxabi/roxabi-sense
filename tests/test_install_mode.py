"""sense doctor flags editable installs: their source tree can vanish under the tool env."""

from __future__ import annotations

import json
from importlib.metadata import PathDistribution
from pathlib import Path
from typing import Any

import pytest

from roxabi_sense.config import SenseConfig
from roxabi_sense.doctor import run_doctor
from roxabi_sense.util.install import install_status


def _dist(tmp_path: Path, record: dict[str, Any] | None) -> PathDistribution:
    info = tmp_path / "roxabi_sense-0.0.1.dist-info"
    info.mkdir()
    (info / "METADATA").write_text("Metadata-Version: 2.1\nName: roxabi-sense\nVersion: 0.0.1\n")
    if record is not None:
        (info / "direct_url.json").write_text(json.dumps(record))
    return PathDistribution(info)


def test_non_editable_install_is_ok(tmp_path: Path) -> None:
    clone = tmp_path / "clone"
    clone.mkdir()
    dist = _dist(tmp_path, {"url": clone.as_uri(), "dir_info": {}})
    assert install_status(dist) == ("ok", "non-editable")


def test_index_install_without_direct_url_is_ok(tmp_path: Path) -> None:
    status, _ = install_status(_dist(tmp_path, None))
    assert status == "ok"


def test_editable_install_warns_and_names_its_source(tmp_path: Path) -> None:
    worktree = tmp_path / "worktree"
    worktree.mkdir()
    dist = _dist(tmp_path, {"url": worktree.as_uri(), "dir_info": {"editable": True}})
    status, detail = install_status(dist)
    assert status == "warn"
    assert str(worktree) in detail
    assert "missing" not in detail


def test_editable_install_with_removed_source_warns_missing(tmp_path: Path) -> None:
    gone = tmp_path / "removed worktree"  # never created; the space is URL-encoded
    dist = _dist(tmp_path, {"url": gone.as_uri(), "dir_info": {"editable": True}})
    status, detail = install_status(dist)
    assert status == "warn"
    assert detail == f"editable, source missing: {gone}"


def test_unreadable_record_warns(tmp_path: Path) -> None:
    info = _dist(tmp_path, None)
    (tmp_path / "roxabi_sense-0.0.1.dist-info" / "direct_url.json").write_text("{not json")
    assert install_status(info) == ("warn", "unreadable direct_url.json")


def test_doctor_warns_on_editable_install_with_reinstall_hint(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    dist = _dist(tmp_path, {"url": (tmp_path / "gone").as_uri(), "dir_info": {"editable": True}})
    monkeypatch.setattr("roxabi_sense.util.install.distribution", lambda _name: dist)
    monkeypatch.setenv("SENSE_DB", str(tmp_path / "missing.db"))
    report = run_doctor(SenseConfig(db_path=tmp_path / "missing.db"))
    check = {c.name: c for c in report.checks}["install"]
    assert check.status == "warn"
    assert check.hint is not None
    assert "--force" in check.hint and " -e " not in check.hint
