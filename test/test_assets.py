import gzip
import importlib.resources
import os
import re
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from owrx.controllers import assets
from owrx.controllers.assets import CompiledAssetsController, OwrxAssetsController, addVersions
from owrx.controllers.template import TemplateController


class Handler:
    def __init__(self, headers):
        self.headers = headers
        self.sent = {}
        self.body = b""
        self.wfile = self

    def send_response(self, code):
        self.code = code

    def send_header(self, key, value):
        self.sent[key] = str(value)

    def end_headers(self):
        pass

    def write(self, data):
        self.body += data
        return len(data)


class AssetsTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.write("a.js", "first")
        self.write("b.js", "second")
        for p in [
            patch.object(importlib.resources, "files", lambda _: self.root),
            patch.dict(CompiledAssetsController.profiles, {"receiver.js": ["a.js", "b.js"]}),
        ]:
            p.start()
            self.addCleanup(p.stop)

    def write(self, name, text, modified=None):
        path = self.root / name
        path.write_text(text)
        if modified:
            os.utime(path, (modified, modified))

    def get(self, name, controller=CompiledAssetsController, query=None, **headers):
        headers = {k.replace("_", "-"): v for k, v in headers.items()}
        request = SimpleNamespace(headers=headers, query=query or {}, matches=re.match("(.+)", name))
        handler = Handler(headers)
        controller(handler, request, {}).handle_request()
        return handler

    def testBundle(self):
        plain = self.get("receiver.js")
        self.assertEqual(plain.body, b"first\nsecond")
        self.assertNotIn("Content-Encoding", plain.sent)
        self.assertEqual(plain.sent["Vary"], "Accept-Encoding")

        zipped = self.get("receiver.js", **{"accept_encoding": "gzip, br"})
        self.assertEqual(gzip.decompress(zipped.body), plain.body)
        self.assertEqual(zipped.sent["Vary"], "Accept-Encoding")
        self.assertEqual(zipped.sent["Content-Length"], str(len(zipped.body)))

    def testCompressesOnlyOnce(self):
        self.get("receiver.js", accept_encoding="gzip")
        with patch.object(assets.gzip, "compress", side_effect=AssertionError("compressed again")):
            self.assertEqual(self.get("receiver.js", accept_encoding="gzip").code, 200)

    def testChangedFileIsServed(self):
        self.get("a.js", OwrxAssetsController)
        # Older files come with going back to an older version
        self.write("a.js", "third", modified=1e9)
        self.assertEqual(self.get("a.js", OwrxAssetsController).body, b"third")
        self.assertEqual(self.get("receiver.js").body, b"third\nsecond")

    def testKeepsOnlyWhatMatchesItsVersion(self):
        def link():
            return re.search(r"v=(\w+)", addVersions('<script src="compiled/receiver.js"></script>')).group(1)

        version = link()
        self.assertEqual(self.get("receiver.js", query={"v": [version]}).sent["Cache-Control"], "max-age=31536000")
        self.assertEqual(self.get("receiver.js").sent["Cache-Control"], "max-age=0")
        self.write("b.js", "SECOND")
        self.assertNotEqual(link(), version)
        self.assertEqual(self.get("receiver.js", query={"v": [version]}).sent["Cache-Control"], "max-age=0")

    def testLinksWithoutVersion(self):
        for html in [
            '<script src="static/missing.js"></script>',
            '<script src="compiled/missing.js"></script>',
            '<script src="https://example.com/static/a.js"></script>',
            '<img src="static/gfx/openwebrx-avatar.png">',
        ]:
            self.assertEqual(addVersions(html), html)
        self.assertIn('href="../static/a.js?v=', addVersions('<link href="../static/a.js">'))

    def testNotModified(self):
        later = time.strftime("%a, %d %b %Y %H:%M:%S GMT", time.gmtime(time.time() + 60))
        for controller, name in [(CompiledAssetsController, "receiver.js"), (OwrxAssetsController, "a.js")]:
            response = self.get(name, controller, accept_encoding="gzip", **{"If-Modified-Since": later})
            self.assertEqual((response.code, response.body, response.sent), (304, b"", {}))

    def testMissingFile(self):
        self.assertEqual(self.get("missing.js", OwrxAssetsController).code, 404)

    def testFolder(self):
        (self.root / "lib").mkdir()
        self.assertEqual(self.get("lib", OwrxAssetsController).code, 404)

    def testBadDate(self):
        self.assertEqual(self.get("a.js", OwrxAssetsController, **{"If-Modified-Since": "yesterday"}).code, 200)

    def testPagesAreCompressed(self):
        self.write("page.html", '<script src="static/a.js"></script> ${name}')
        handler = Handler({})
        TemplateController(handler, SimpleNamespace(headers={"accept-encoding": "gzip"}), {}).serve_template(
            "page.html", name="Test"
        )
        self.assertEqual(handler.sent["Content-Encoding"], "gzip")
        self.assertRegex(gzip.decompress(handler.body).decode(), r'static/a\.js\?v=\w+"></script> Test')
