"""Add-on discovery and compatibility checks."""

import json
import tempfile
import unittest
from pathlib import Path

from cybrot.plugin_api import PLUGIN_API_VERSION
from cybrot.plugin_loader import discover_plugins


PROJECT_ROOT = Path(__file__).resolve().parents[1]


class PluginLoaderTests(unittest.TestCase):
    def test_bundled_addons_have_current_api_and_load(self):
        records = discover_plugins(PROJECT_ROOT / "addons")
        self.assertGreaterEqual(len(records), 7)
        self.assertTrue(all(record.instance is not None and not record.error for record in records))
        self.assertTrue(all(record.version for record in records))

    def test_disabled_addon_is_discovered_but_not_imported(self):
        records = discover_plugins(PROJECT_ROOT / "addons", {"timeline"})
        timeline = next(record for record in records if record.plugin_id == "timeline")
        self.assertFalse(timeline.enabled)
        self.assertIsNone(timeline.instance)

    def test_incompatible_api_is_reported_without_loading(self):
        with tempfile.TemporaryDirectory(dir=PROJECT_ROOT) as temp:
            folder = Path(temp) / "future_addon"
            folder.mkdir()
            (folder / "plugin.json").write_text(json.dumps({
                "id": "future_addon", "name": "Future", "version": "1.0", 
                "api_version": PLUGIN_API_VERSION + 1,
            }), encoding="utf-8")
            (folder / "plugin.py").write_text("raise RuntimeError('must not load')", encoding="utf-8")

            records = discover_plugins(Path(temp))

        self.assertEqual(len(records), 1)
        self.assertIn("supports", records[0].error)
        self.assertIsNone(records[0].instance)


if __name__ == "__main__":
    unittest.main()

