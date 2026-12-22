"""Run with python3 -m unittest offline.test_progress from the checkout."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from offline import launcher


class ProgressTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "profile" / "progress.json"
        override = patch.object(launcher, "PROGRESS_FILE", self.path)
        override.start()
        self.addCleanup(override.stop)

    def test_partial_updates_and_reset(self):
        self.assertEqual(launcher.read_progress(), {"version": 1, "entries": {}})
        launcher.update_progress({"dpDone:94": True, "dpPy:94": "# 🌳"})
        launcher.update_progress({"dpCustom:94": '["[1,2]",""]', "dpJs:94": "// draft"})
        launcher.update_progress({"dpDone:94": None, "dpJs:94": None})
        self.assertEqual(launcher.read_progress()["entries"],
                         {"dpPy:94": "# 🌳", "dpCustom:94": '["[1,2]",""]'})

    def test_invalid_patch_does_not_partially_apply(self):
        launcher.update_progress({"dpDone:94": True})
        for invalid in ({"dpCustom:94": "[1]"}, {"unrelated": "value"}, {"dpDone:94": 1}):
            with self.assertRaises(ValueError):
                launcher.update_progress({"dpPy:94": "draft", **invalid})
        self.assertEqual(launcher.read_progress()["entries"], {"dpDone:94": True})

    def test_unreadable_or_newer_file_is_preserved(self):
        for content in ("{", '{"version":2,"entries":{}}'):
            self.path.parent.mkdir(exist_ok=True)
            self.path.write_text(content, encoding="utf-8")
            with self.assertRaises(ValueError):
                launcher.update_progress({"dpDone:94": True})
            self.assertEqual(self.path.read_text(encoding="utf-8"), content)

    def test_failed_replace_keeps_original(self):
        launcher.update_progress({"dpDone:94": True})
        with patch.object(launcher.os, "replace", side_effect=OSError):
            with self.assertRaises(OSError):
                launcher.update_progress({"dpDone:94": None})
        self.assertEqual(launcher.read_progress()["entries"], {"dpDone:94": True})
