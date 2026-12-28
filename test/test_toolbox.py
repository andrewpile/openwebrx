from unittest import TestCase
from unittest.mock import patch

from owrx.toolbox import IsmParser, PageParser


class ToolboxTest(TestCase):
    def setUp(self):
        for name in ["ReportingEngine", "Config"]:
            patcher = patch("owrx.toolbox." + name)
            patcher.start()
            self.addCleanup(patcher.stop)

    def testIsmWithoutId(self):
        parser = IsmParser()
        for message in [b'{"model": "X", "id": 5}', b'{"model": "X"}', b'{}']:
            with self.subTest(message=message):
                self.assertTrue(parser.parse(message)["color"].startswith("#"))

    def testFlexFragments(self):
        def send(fragment, message):
            return parser.parseFlex("FLEX|2026-01-01 12:00:00|1600/2/%s/A|01.001|0001234567|ALN|%s" % (fragment, message))

        parser = PageParser()
        parser.filtering = False
        self.assertIsNone(send("F", "one "))
        self.assertEqual(send("C", "two")["message"], "one two")
        for _ in range(100):
            send("F", "x" * 100)
        self.assertEqual(len(parser.flexBuf["0001234567"]), PageParser.MAX_FLEX_LENGTH)
