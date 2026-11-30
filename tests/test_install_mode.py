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
from roxabi_sense.surfaces.cli import main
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


@pytest.mark.parametrize("origin", [
    {"dir_info": {}},
    {"archive_info": {"hashes": {"sha256": "0" * 64}}},
    {"vcs_info": {"vcs": "git", "commit_id": "0" * 40}},
])
def test_non_editable_install_is_ok(tmp_path: Path, origin: dict[str, Any]) -> None:
    dist = _dist(tmp_path, {"url": (tmp_path / "clone").as_uri(), **origin})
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


def test_editable_source_with_non_utf8_name_is_found_and_printable(tmp_path: Path) -> None:
    worktree = tmp_path / os.fsdecode(b"wt-\xff")
    worktree.mkdir()
    dist = _dist(tmp_path, _editable(worktree.as_uri()))
    assert install_status(dist) == ("warn", f"editable → {tmp_path}{os.sep}wt-\\xff")


def test_doctor_json_stays_valid_utf8_with_non_utf8_source(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    worktree = tmp_path / os.fsdecode(b"wt-\xff")
    worktree.mkdir()
    dist = _dist(tmp_path, _editable(worktree.as_uri()))
    monkeypatch.setattr("roxabi_sense.util.install.distribution", lambda _name: dist)
    monkeypatch.setenv("SENSE_DB", str(tmp_path / "missing.db"))
    main(["doctor", "--json"])
    out = capsys.readouterr().out
    out.encode("utf-8")  # strict: a surrogate from the filename would raise here
    checks = {c["name"]: c for c in json.loads(out)["checks"]}
    assert checks["install"]["detail"].endswith("wt-\\xff")


@pytest.mark.skipif(os.geteuid() == 0, reason="root traverses a mode-000 directory")
def test_editable_source_behind_locked_directory_warns_not_inspectable(tmp_path: Path) -> None:
    locked = tmp_path / "locked"
    (locked / "src").mkdir(parents=True)
    dist = _dist(tmp_path, _editable((locked / "src").as_uri()))
    locked.chmod(0)
    try:
        status, detail = install_status(dist)
    finally:
        locked.chmod(0o755)
    assert (status, detail) == ("warn", f"editable, source not inspectable: {locked / 'src'}")


def test_editable_source_replaced_by_a_file_warns(tmp_path: Path) -> None:
    worktree = tmp_path / "worktree"
    worktree.write_text("")
    dist = _dist(tmp_path, _editable(worktree.as_uri()))
    assert install_status(dist) == ("warn", f"editable, source is not a directory: {worktree}")


def test_editable_source_with_embedded_nul_warns_not_inspectable(tmp_path: Path) -> None:
    dist = _dist(tmp_path, _editable(f"{tmp_path.as_uri()}/a%00b"))
    status, detail = install_status(dist)
    assert status == "warn"
    assert detail.startswith("editable, source not inspectable: ")


@pytest.mark.parametrize("raw", [
    "{not json",
    "[]",
    '{"url": null, "dir_info": {}}',
    '{"url": "file:///x", "dir_info": {"editable": "true"}}',
    '{"url": "file:///x", "dir_info": []}',
    '{"url": "file:///x"}',
    '{"url": "", "dir_info": {}}',
    '{"url": "file:///x", "dir_info": {}, "vcs_info": {"vcs": "git"}}',
    '{"url": "not-a-url", "dir_info": {}}',
    '{"url": "https://example.com/roxabi-sense", "dir_info": {"editable": true}}',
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
