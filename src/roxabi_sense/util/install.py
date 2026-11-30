"""Install mode of this package: an editable install dies with its source tree."""

from __future__ import annotations

import json
from importlib.metadata import Distribution, PackageNotFoundError, distribution
from pathlib import Path
from typing import Literal
from urllib.parse import unquote, urlparse

REINSTALL_HINT = "from the durable clone on main: uv tool install --force '.[mcp]'  (no -e)"


def install_status(dist: Distribution | None = None) -> tuple[Literal["ok", "warn"], str]:
    """Classify the installed distribution from its PEP 610 ``direct_url.json``.

    An editable install keeps importing from its source tree: once that tree is
    removed (a merged worktree cleaned up, say), every new ``sense`` process fails.
    """
    try:
        dist = dist or distribution("roxabi-sense")
    except PackageNotFoundError:
        return "warn", "no installed roxabi-sense distribution"
    raw = dist.read_text("direct_url.json")
    if raw is None:
        return "ok", "non-editable (index install)"
    try:
        record = json.loads(raw)
        editable = record.get("dir_info", {}).get("editable", False) is True
        source = Path(unquote(urlparse(record["url"]).path))
    except (ValueError, AttributeError, KeyError, TypeError):
        return "warn", "unreadable direct_url.json"
    if not editable:
        return "ok", "non-editable"
    if not source.is_dir():
        return "warn", f"editable, source missing: {source}"
    return "warn", f"editable → {source}"
