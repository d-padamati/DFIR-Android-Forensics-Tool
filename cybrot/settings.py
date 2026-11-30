"""User-level app preferences, separate from forensic case data."""

from __future__ import annotations

import json
import os
from pathlib import Path


def settings_path() -> Path:
    base = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
    return Path(base) / "Cybrot" / "settings.json"


def load_settings() -> dict:
    path = settings_path()
    if not path.is_file():
        return {"disabled_addons": []}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            return {"disabled_addons": []}
        return data
    except (OSError, json.JSONDecodeError):
        return {"disabled_addons": []}


def save_settings(settings: dict) -> None:
    path = settings_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = path.with_suffix(".tmp")
    temp_path.write_text(json.dumps(settings, indent=2), encoding="utf-8")
    temp_path.replace(path)
