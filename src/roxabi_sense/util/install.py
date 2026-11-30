"""Install mode of this package: an editable install dies with its source tree."""

from __future__ import annotations

import json
import os
from importlib.metadata import Distribution, PackageNotFoundError, distribution
from pathlib import Path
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
    if len(origins) != 1 or not isinstance(record[origins[0]], dict):
        return "warn", UNREADABLE
    editable = record.get("dir_info", {}).get("editable", False)
    if not isinstance(editable, bool):
        return "warn", UNREADABLE
    if not editable:
        return "ok", "non-editable"
    return _editable_source(url)


def _editable_source(url: str) -> InstallStatus:
    try:
        source = Path.from_uri(url)
    except ValueError:
        shown_url = url.encode(errors="backslashreplace").decode()
        return "warn", f"editable, non-local source: {shown_url}"
    # Undecodable filename bytes become \xNN so JSON output stays valid UTF-8.
    shown = os.fsencode(source).decode(errors="backslashreplace")
    try:
        source.stat()
    except (FileNotFoundError, NotADirectoryError):
        return "warn", f"editable, source missing: {shown}"
    except OSError:
        return "warn", f"editable, source not inspectable: {shown}"
    return "warn", f"editable → {shown}"
