"""sense doctor flags editable installs: their source tree can vanish under the tool env."""

from __future__ import annotations

import json
import os
from importlib.metadata import PathDistribution
from pathlib import Path
from typing import Any

import pytest

from roxabi_sense.config import SenseConfig
from roxabi_sense.doctor import run_doctor
from roxabi_sense.util.install import UNREADABLE, install_status

INFO = "roxabi_sense-0.0.1.dist-info"


def _dist(tmp_path: Path, record: dict[str, Any] | None) -> PathDistribution:
    info = tmp_path / INFO
    info.mkdir()
    (info / "METADATA").write_text("Metadata-Version: 2.1\nName: roxabi-sense\nVersion: 0.0.1\n")
    if record is not None:
        (info / "direct_url.json").write_text(json.dumps(record))
    return PathDistribution(info)


def _editable(url: str) -> dict[str, Any]:
    return {"url": url, "dir_info": {"editable": True}}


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
    dist = _dist(tmp_path, _editable(worktree.as_uri()))
    assert install_status(dist) == ("warn", f"editable → {worktree}")


def test_editable_install_with_removed_source_warns_missing(tmp_path: Path) -> None:
    gone = tmp_path / "removed worktree"  # never created; the space is URL-encoded
    dist = _dist(tmp_path, _editable(gone.as_uri()))
    assert install_status(dist) == ("warn", f"editable, source missing: {gone}")


def test_editable_source_with_non_utf8_name_is_found(tmp_path: Path) -> None:
    worktree = tmp_path / os.fsdecode(b"wt-\xff")
    worktree.mkdir()
    dist = _dist(tmp_path, _editable(worktree.as_uri()))
    assert install_status(dist) == ("warn", f"editable → {worktree}")


def test_editable_remote_source_is_not_read_as_a_path(tmp_path: Path) -> None:
    dist = _dist(tmp_path, _editable("https://example.com/roxabi-sense"))
    status, detail = install_status(dist)
    assert status == "warn"
    assert detail.startswith("editable, non-local source")


@pytest.mark.parametrize("raw", [
    "{not json",
    "[]",
    '{"url": null, "dir_info": {}}',
    '{"url": "file:///x", "dir_info": {"editable": "true"}}',
    '{"url": "file:///x", "dir_info": []}',
])
def test_malformed_record_warns(tmp_path: Path, raw: str) -> None:
    dist = _dist(tmp_path, None)
    (tmp_path / INFO / "direct_url.json").write_text(raw)
    assert install_status(dist) == ("warn", UNREADABLE)


def test_undecodable_record_warns(tmp_path: Path) -> None:
    dist = _dist(tmp_path, None)
    (tmp_path / INFO / "direct_url.json").write_bytes(b'\xff{"url": "file:///x"}')
    assert install_status(dist) == ("warn", UNREADABLE)


@pytest.mark.skipif(os.geteuid() == 0, reason="root reads a mode-000 file")
def test_record_declared_but_unreadable_warns(tmp_path: Path) -> None:
    dist = _dist(tmp_path, _editable((tmp_path / "gone").as_uri()))
    (tmp_path / INFO / "RECORD").write_text(f"{INFO}/METADATA,,\n{INFO}/direct_url.json,,\n")
    record = tmp_path / INFO / "direct_url.json"
    record.chmod(0)
    try:
        assert install_status(dist) == ("warn", UNREADABLE)
    finally:
        record.chmod(0o644)


def test_doctor_warns_on_editable_install_with_reinstall_hint(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    dist = _dist(tmp_path, _editable((tmp_path / "gone").as_uri()))
    monkeypatch.setattr("roxabi_sense.util.install.distribution", lambda _name: dist)
    monkeypatch.setenv("SENSE_DB", str(tmp_path / "missing.db"))
    report = run_doctor(SenseConfig(db_path=tmp_path / "missing.db"))
    check = {c.name: c for c in report.checks}["install"]
    assert check.status == "warn"
    assert check.hint is not None
    assert "--force" in check.hint and " -e " not in check.hint
