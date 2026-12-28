import errno
import os
import stat
import tempfile
from unittest import TestCase
from unittest.mock import patch

from owrx.files import writeSafely


class WriteSafelyTest(TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = folder.name
        self.path = os.path.join(self.folder, "settings.json")

    def read(self):
        with open(self.path, encoding="utf-8") as file:
            return file.read()

    def mode(self):
        return stat.S_IMODE(os.stat(self.path).st_mode)

    def testWrites(self):
        writeSafely(self.path, "one")
        writeSafely(self.path, "zw\u00f6lf")
        self.assertEqual(self.read(), "zw\u00f6lf")
        self.assertEqual(os.listdir(self.folder), ["settings.json"])

    def testMode(self):
        writeSafely(self.path, "one")
        self.assertEqual(self.mode(), 0o644)
        os.chmod(self.path, 0o640)
        writeSafely(self.path, "two")
        self.assertEqual(self.mode(), 0o640)
        writeSafely(self.path, "three", private=True)
        self.assertEqual(self.mode(), 0o600)

    def testFailureKeepsOldContent(self):
        writeSafely(self.path, "one")
        with patch("owrx.files.os.fsync", side_effect=OSError(errno.ENOSPC, "disk is full")):
            with self.assertRaises(OSError):
                writeSafely(self.path, "two")
        self.assertEqual(self.read(), "one")
        self.assertEqual(os.listdir(self.folder), ["settings.json"])

    def testKeepsLinks(self):
        target = os.path.join(self.folder, "target")
        writeSafely(target, "one")
        os.symlink(target, self.path)
        writeSafely(self.path, "two")
        self.assertTrue(os.path.islink(self.path))
        self.assertEqual(self.read(), "two")

    def testSingleMountedFile(self):
        writeSafely(self.path, "one")
        with patch("owrx.files.os.replace", side_effect=OSError(errno.EBUSY, "device is busy")):
            writeSafely(self.path, "two", private=True)
        self.assertEqual(self.read(), "two")
        self.assertEqual(self.mode(), 0o600)
        self.assertEqual(os.listdir(self.folder), ["settings.json"])
