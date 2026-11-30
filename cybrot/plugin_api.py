"""Stable, intentionally small API exposed to Cybrot add-ons.

Add-ons should implement a class with name, version, description and
create_page(parent, context). Keep optional features out of the core package.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Callable


PLUGIN_API_VERSION = 1


@dataclass
class PluginContext:
    """Services an add-on may use without owning the main application."""

    get_case: Callable[[], dict | None]
    notify: Callable[[str, str], None]
    refresh_case: Callable[[], None]
    choose_files: Callable[[], tuple[str, ...]]

    def case_directory(self) -> Path | None:
        case = self.get_case()
        return Path(case["directory"]) if case else None
