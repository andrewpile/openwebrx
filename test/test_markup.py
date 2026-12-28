import gzip
from types import SimpleNamespace
from unittest import TestCase

from owrx.controllers.assets import GzipMixin
from owrx.form.input import CheckboxInput, DropdownInput, Option, TextAreaInput, TextInput
from owrx.form.section import Section
from owrx.markup import Markup, escape, join, render

NAME = """<b>"R&D"</b> 'x'"""
ESCAPED = "&lt;b&gt;&quot;R&amp;D&quot;&lt;/b&gt; &#x27;x&#x27;"


class MarkupTest(TestCase):
    def testEscapesOnce(self):
        self.assertEqual(escape(NAME), ESCAPED)
        self.assertEqual(escape(escape(NAME)), ESCAPED)
        self.assertEqual(escape(5), "5")

    def testRender(self):
        self.assertEqual(render("<i>{0} {x}</i>", NAME, x=Markup("<hr>")), "<i>" + ESCAPED + " <hr></i>")
        self.assertIsInstance(render("{}", 1), Markup)

    def testJoinAndAdd(self):
        self.assertEqual(join(["<", Markup("<hr>")], Markup("<br>")), "&lt;<br><hr>")
        for combined in [Markup("<hr>") + "<", render("<hr>") + "<"]:
            self.assertEqual(combined, "<hr>&lt;")
            self.assertIsInstance(combined, Markup)
        self.assertEqual("<" + Markup("<hr>"), "&lt;<hr>")


class Response:
    def send_response(self, content, code=200, **kwargs):
        self.content = content


class CompressedPageTest(TestCase):
    def testMarkup(self):
        page = type("Page", (GzipMixin, Response), {})()
        page.request = SimpleNamespace(headers={"accept-encoding": "gzip"})
        page.send_response(Markup("<hr>"))
        self.assertEqual(gzip.decompress(page.content), b"<hr>")


class FormTest(TestCase):
    def testEverythingIsEscaped(self):
        inputs = [
            TextInput("a", NAME),
            TextAreaInput("b", "b"),
            CheckboxInput("c", NAME),
            DropdownInput("d", "d", [Option(NAME, NAME)]),
        ]
        page = Section(NAME, *inputs).render({"a": NAME, "b": NAME, "c": True, "d": NAME}, {"a": [NAME]})
        self.assertNotIn("<b>", page)
        self.assertNotIn("&amp;lt;", page)
        self.assertEqual(page.count(ESCAPED), 9)

    def testHintsMayHaveLinks(self):
        self.assertIn('<a href="x">', TextInput("a", "a", infotext='See <a href="x">this</a>').render({}, {}))
