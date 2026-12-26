from unittest import TestCase

from owrx.reporting.pskreporter import Uploader


class PskReporterEncodingTest(TestCase):
    def testEncodeString(self):
        uploader = Uploader()
        self.addCleanup(uploader.socket.close)
        cases = [
            ("", b""),
            ("K1ABC", b"K1ABC"),
            ("Überhorizont", "Überhorizont".encode("utf-8")),
            ("x" * 254, b"x" * 254),
            # 255 would tell that a longer length follows
            ("x" * 300, b"x" * 254),
            # characters stay whole
            ("x" * 253 + "Ü", b"x" * 253),
            ("€" * 100, "€".encode("utf-8") * 84),
        ]
        for text, expected in cases:
            with self.subTest(text=text):
                self.assertEqual(bytes(uploader.encodeString(text)), bytes([len(expected)]) + expected)
