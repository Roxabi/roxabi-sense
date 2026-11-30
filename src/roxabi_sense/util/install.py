"""Install mode of this package: an editable install dies with its source tree."""

from __future__ import annotations

import json
import os
from importlib.metadata import Distribution, PackageNotFoundError, distribution
from pathlib import Path
from stat import S_ISDIR
from typing import Literal

REINSTALL_HINT = "from the durable clone on main: uv tool install --force '.[mcp]'  (no -e)"
UNREADABLE = "unreadable direct_url.json"
_ORIGINS = ("dir_info", "vcs_info", "archive_info")  # PEP 610: exactly one

InstallStatus = tuple[Literal["ok", "warn"], str]


def install_status(dist: Distribution | None = None) -> InstallStatus:
    """Classify the installed distribution from its PEP 610 ``direct_url.json``.

    An editable install keeps importing from its source tree: once that tree is
    removed (a merged worktree cleaned up, say), every new ``sense`` process fails.
    """
    try:
        dist = dist or distribution("roxabi-sense")
    except PackageNotFoundError:
        return "warn", "no installed roxabi-sense distribution"
    try:
        raw = dist.read_text("direct_url.json")
        # read_text() reports an unreadable file as None; RECORD tells it from a missing one.
        declared = raw is None and any(
            f.name == "direct_url.json" and f.parent.name.endswith(".dist-info")
            for f in dist.files or ()
        )
    except (OSError, ValueError):  # UnicodeDecodeError is a ValueError
        return "warn", UNREADABLE
    if raw is None:
        return ("warn", UNREADABLE) if declared else ("ok", "non-editable (index install)")
    return _classify(raw)


def _classify(raw: str) -> InstallStatus:
    try:
        record = json.loads(raw)
    except ValueError:
        return "warn", UNREADABLE
    if not isinstance(record, dict) or not isinstance(url := record.get("url"), str) or not url:
        return "warn", UNREADABLE
    origins = [key for key in _ORIGINS if key in record]
    if len(origins) != 1 or not isinstance(info := record[origins[0]], dict):
        return "warn", UNREADABLE
    if origins[0] != "dir_info":
        return "ok", "non-editable"
    editable = info.get("editable", False)
    try:
        source = Path.from_uri(url)  # PEP 610: dir_info carries an absolute file:// URL
    except ValueError:
        return "warn", UNREADABLE
    if not isinstance(editable, bool):
        return "warn", UNREADABLE
    if not editable:
        return "ok", "non-editable"
    return _probe(source)


def _probe(source: Path) -> InstallStatus:
    # Undecodable filename bytes become \xNN so JSON output stays valid UTF-8.
    shown = os.fsencode(source).decode(errors="backslashreplace")
    try:
        mode = source.stat().st_mode
    except (FileNotFoundError, NotADirectoryError):
        return "warn", f"editable, source missing: {shown}"
    except (OSError, ValueError):  # permission denied, embedded NUL…
        return "warn", f"editable, source not inspectable: {shown}"
    if not S_ISDIR(mode):
        return "warn", f"editable, source is not a directory: {shown}"
    return "warn", f"editable → {shown}"
