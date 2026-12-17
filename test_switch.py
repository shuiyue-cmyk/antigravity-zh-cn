"""Synthetic safety tests plus an optional local full-build round trip."""
import os
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

import antigravity_zh as m


class SafetyTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.app = m.Installation(Path(temp.name))
        self.app.app.parent.mkdir(parents=True)
        self.app.app.write_bytes(b"unknown")
        self.app.backup.parent.mkdir(parents=True)

    def test_unknown_version(self):
        with self.assertRaises(m.Refused):
            self.app.inspect()

    def test_busy(self):
        with patch.dict(os.environ, SystemRoot="Windows"), \
             patch.object(m.subprocess, "check_output", return_value=b"Antigravity.exe 123"):
            with self.assertRaises(m.Refused):
                self.app.switch(True)
        self.assertFalse(self.app.backup.exists())

    def test_bad_backup(self):
        self.app.backup.write_bytes(b"damaged")
        with patch.object(m, "ensure_closed"), patch.object(self.app, "inspect", return_value=m.PATCHED):
            for enable in (False, True):
                with self.assertRaises(m.Refused):
                    self.app.switch(enable)
        self.assertEqual(self.app.app.read_bytes(), b"unknown")
        self.assertEqual(self.app.backup.read_bytes(), b"damaged")

    def test_foreign_bundle(self):
        self.app.ui.write_bytes(b"foreign")
        with patch.object(m, "ensure_closed"), patch.object(self.app, "inspect", return_value=m.ORIGINAL):
            with self.assertRaises(m.Refused):
                self.app.switch(True)
        self.assertEqual(self.app.ui.read_bytes(), b"foreign")
        self.assertFalse(self.app.backup.exists())

    def test_changed_file(self):
        with self.assertRaises(m.Refused):
            m.write_checked(self.app.app, b"new", m.ORIGINAL)
        self.assertEqual(self.app.app.read_bytes(), b"unknown")

    def test_ambiguous_marker(self):
        for data in (b"", b"xx"):
            with self.assertRaises(m.Refused):
                m.once(data, b"x", b"a")


@unittest.skipUnless(os.name == "nt" and os.environ.get("AGY_LOCAL_TEST") == "1",
                     "Opt in with AGY_LOCAL_TEST=1 on a supported Windows installation")
class IntegrationTest(unittest.TestCase):
    def test_round_trip(self):
        source = m.Installation(Path(os.environ["LOCALAPPDATA"]))
        original = source.app if source.inspect() == m.ORIGINAL else source.backup
        with tempfile.TemporaryDirectory() as folder:
            app = m.Installation(Path(folder))
            app.server.parent.mkdir(parents=True)
            shutil.copyfile(source.server, app.server)
            shutil.copyfile(source.root / "Antigravity.exe", app.root / "Antigravity.exe")
            shutil.copyfile(original, app.app)
            self.assertEqual(app.inspect(), m.ORIGINAL)
            app.switch(True)
            self.assertEqual(app.inspect(), m.PATCHED)
            self.assertEqual(m.digest(app.backup), m.ORIGINAL)
            self.assertEqual(m.digest(app.ui), m.BUNDLE)
            with ZipFile(app.ui) as built:
                self.assertIsNone(built.testzip())
                self.assertEqual(len(built.namelist()), 565)
                self.assertIn(built.read("i18n/zh-CN.json"), built.read("main.js"))
                if source.ui.exists() and m.digest(source.ui) == m.LEGACY:
                    with ZipFile(source.ui) as reference:
                        self.assertEqual(reference.namelist(), built.namelist())
                        for name in built.namelist():
                            self.assertEqual(m.sha(built.read(name)), m.sha(reference.read(name)), name)
            app.switch(True)
            app.switch(False)
            self.assertEqual(app.app.read_bytes(), original.read_bytes())
            app.switch(False)
            app.switch(True)
            self.assertEqual(m.digest(app.app), m.PATCHED)
            app.ui.unlink()
            app.switch(True)
            self.assertEqual(m.digest(app.ui), m.BUNDLE)
            app.switch(False)
            self.assertEqual(app.inspect(), m.ORIGINAL)


if __name__ == "__main__":
    unittest.main()
