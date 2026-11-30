"""Install mode of this package: an editable install dies with its source tree."""

from __future__ import annotations

import json
from importlib.metadata import Distribution, PackageNotFoundError, distribution
from pathlib import Path
from typing import Literal

REINSTALL_HINT = "from the durable clone on main: uv tool install --force '.[mcp]'  (no -e)"
UNREADABLE = "unreadable direct_url.json"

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
    url = record.get("url") if isinstance(record, dict) else None
    dir_info = record.get("dir_info", {}) if isinstance(record, dict) else None
    editable = dir_info.get("editable", False) if isinstance(dir_info, dict) else None
    if not isinstance(url, str) or not isinstance(editable, bool):
        return "warn", UNREADABLE
    if not editable:
        return "ok", "non-editable"
    try:
        source = Path.from_uri(url)
    except ValueError:
        return "warn", f"editable, non-local source: {url}"
    if not source.is_dir():
        return "warn", f"editable, source missing: {source}"
    return "warn", f"editable → {source}"
