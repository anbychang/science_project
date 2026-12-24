"""Check raw-file manifests: listed order, prefix filter and changed files."""

import json
import tempfile
import unittest
from pathlib import Path

from phases.phase0.code.data.database.source_manifest import manifest_files, write_inventory_manifest


class SourceManifestTest(unittest.TestCase):
    """Input: small raw folders. Output: verified file lists."""

    def test_lists_sorted_files_and_filters_by_prefix(self):
        """Input: two series in one folder. Output: each series in sorted order, other files ignored."""
        with tempfile.TemporaryDirectory() as folder:
            for name in ("sym_h_b.csv", "ae_a.csv", "sym_h_a.csv", "notes.txt"):
                (Path(folder) / name).write_text(name, encoding="utf-8")
            manifest = write_inventory_manifest(folder, ["sym_h_*.csv", "ae_*.csv"], "manifest.json")
            names = [record["name"] for record in json.loads(manifest.read_text("utf-8"))["files"]]
            self.assertEqual(names, ["ae_a.csv", "sym_h_a.csv", "sym_h_b.csv"])
            self.assertEqual([path.name for path in manifest_files(manifest, "sym_h_")],
                             ["sym_h_a.csv", "sym_h_b.csv"])

    def test_changed_file_is_rejected(self):
        """Input: listed file changed after the manifest. Output: ValueError."""
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "A.ZIP"
            path.write_bytes(b"first")
            manifest = write_inventory_manifest(folder, ["*.ZIP"], "manifest.json")
            path.write_bytes(b"second")
            with self.assertRaisesRegex(ValueError, "differs from its manifest"):
                manifest_files(manifest)

    def test_existing_manifest_is_not_replaced(self):
        """Input: manifest name already used. Output: FileExistsError, old manifest kept."""
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "A.ZIP").write_bytes(b"data")
            existing = Path(folder) / "manifest.json"
            existing.write_text("old", encoding="utf-8")
            with self.assertRaises(FileExistsError):
                write_inventory_manifest(folder, ["*.ZIP"], "manifest.json")
            self.assertEqual(existing.read_text(encoding="utf-8"), "old")


if __name__ == "__main__":
    unittest.main()
