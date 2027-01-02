import importlib.resources
import re
from pathlib import Path
from unittest import TestCase

from owrx.controllers.assets import CompiledAssetsController

HTDOCS = Path(str(importlib.resources.files("htdocs").joinpath("index.html"))).parent


class PagesTest(TestCase):
    def testProfilesNameExistingFiles(self):
        for name, files in CompiledAssetsController.profiles.items():
            for file in files:
                with self.subTest(profile=name, file=file):
                    self.assertTrue((HTDOCS / file).is_file())

    def testPagesRunNoCodeFromOtherSites(self):
        # Google Maps can only be had from Google
        allowed = {"https://maps.googleapis.com/maps/api/js?key="}
        code = re.compile(r"""(?:<script[^>]*\ssrc=|getScript\()["'](https?:[^"']*)""")
        for file in [*HTDOCS.rglob("*.html"), *HTDOCS.rglob("*.js")]:
            with self.subTest(file=file.name):
                self.assertEqual(set(code.findall(file.read_text(encoding="utf-8"))) - allowed, set())
