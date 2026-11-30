"""Keep the user-visible and package version declarations in sync."""

import tomllib
import unittest
from pathlib import Path

from cybrot import __version__


ROOT = Path(__file__).resolve().parents[1]


class ReleaseMetadataTests(unittest.TestCase):
    def test_version_file_package_and_project_metadata_match(self):
        project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
        version_file = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
        self.assertEqual(version_file, __version__)
        self.assertEqual(project["project"]["version"], __version__)


if __name__ == "__main__":
    unittest.main()

