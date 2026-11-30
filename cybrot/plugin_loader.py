"""Discover and load versioned add-ons from the app's addons directory."""

from __future__ import annotations

import importlib.util
import json
import sys
import traceback
import uuid
from dataclasses import dataclass
from pathlib import Path
from types import ModuleType

from cybrot.plugin_api import PLUGIN_API_VERSION


@dataclass
class PluginRecord:
    plugin_id: str
    name: str
    version: str
    description: str
    path: Path
    enabled: bool = True
    instance: object | None = None
    error: str = ""
    module: ModuleType | None = None


def discover_plugins(addons_dir: Path, disabled: set[str] | None = None) -> list[PluginRecord]:
    disabled = disabled or set()
    records: list[PluginRecord] = []
    if not addons_dir.is_dir():
        return records
    for folder in sorted(path for path in addons_dir.iterdir() if path.is_dir()):
        manifest_path = folder / "plugin.json"
        entry_path = folder / "plugin.py"
        if not manifest_path.is_file():
            continue
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            plugin_id = manifest["id"]
            record = PluginRecord(
                plugin_id=plugin_id,
                name=manifest["name"],
                version=str(manifest["version"]),
                description=manifest.get("description", ""),
                path=folder,
                enabled=plugin_id not in disabled,
            )
            if manifest.get("api_version") != PLUGIN_API_VERSION:
                record.error = f"Requires plug-in API {manifest.get('api_version')}; this app supports {PLUGIN_API_VERSION}."
            elif not entry_path.is_file():
                record.error = "Missing plugin.py entry file."
            elif record.enabled:
                _load_entry(record, entry_path)
            records.append(record)
        except Exception as exc:
            records.append(PluginRecord(
                plugin_id=folder.name, name=folder.name, version="?", description="",
                path=folder, error=f"Invalid plug-in manifest: {exc}",
            ))
    return records


def _load_entry(record: PluginRecord, entry_path: Path) -> None:
    module_name = f"cybrot_addon_{record.plugin_id}_{uuid.uuid4().hex}"
    spec = importlib.util.spec_from_file_location(module_name, entry_path)
    if spec is None or spec.loader is None:
        record.error = "Could not create a Python module loader."
        return
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    try:
        spec.loader.exec_module(module)
        factory = getattr(module, "create_plugin", None)
        if not callable(factory):
            raise TypeError("plugin.py must define create_plugin().")
        record.instance = factory()
        record.module = module
    except Exception as exc:
        record.error = f"Plug-in failed to load: {exc}\n{traceback.format_exc(limit=4)}"

