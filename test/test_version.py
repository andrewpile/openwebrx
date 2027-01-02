from unittest import TestCase

from owrx.version import openwebrx_version, parseVersion


class VersionTest(TestCase):
    def testReadsNumbers(self):
        self.assertEqual(parseVersion("0.18.2"), (0, 18, 2))
        self.assertEqual(parseVersion("v2.7.0-rc1"), (2, 7, 0))
        self.assertEqual(parseVersion("4"), (4,))
        self.assertEqual(parseVersion("unknown"), ())

    def testCompares(self):
        self.assertGreaterEqual(parseVersion("0.10"), (0, 9))
        self.assertGreaterEqual(parseVersion("2.4.0"), (2, 4))
        self.assertLess(parseVersion("2.3.1"), (2, 4))
        self.assertLess(parseVersion("unknown"), (0, 1))

    def testOwnVersion(self):
        self.assertEqual(len(parseVersion(openwebrx_version)), 3)
