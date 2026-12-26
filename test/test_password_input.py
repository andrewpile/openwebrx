from unittest import TestCase

from owrx.form.input import PasswordInput
from owrx.form.section import OptionalSection


class PasswordInputTest(TestCase):
    def testNeverRendersTheCurrentPassword(self):
        html = PasswordInput("secret", "Secret").render({"secret": "hunter2"}, {})
        self.assertNotIn("hunter2", html)
        self.assertIn("Leave empty", html)

    def testEmptyKeepsTheCurrentPassword(self):
        self.assertEqual(PasswordInput("secret", "Secret").parse({"secret": [""]}), {})
        self.assertEqual(PasswordInput("secret", "Secret").parse({"secret": [" a "]}), {"secret": " a "})

    def testOptionalPassword(self):
        section = OptionalSection("Section", [PasswordInput("secret", "Secret")], [], ["secret"])
        self.assertEqual(section.parse({"secret": [""]}), ({}, []))
        self.assertEqual(section.parse({}), ({"secret": None}, []))
