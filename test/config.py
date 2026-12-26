from owrx.config import Config
from owrx.config.core import CoreConfig
from pathlib import Path
from unittest import TestCase
import os
import tempfile


class ConfigTestCase(TestCase):
    """Base for tests that need the configuration: gives them the defaults, and a folder of their own."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = folder.name
        file = os.path.join(self.folder, "openwebrx.conf")
        with open(file, "w") as f:
            f.write(f"[core]\ndata_directory = {self.folder}\ntemporary_directory = {self.folder}\n")
        CoreConfig.load(Path(file))
        Config.sharedConfig = None
        self.addCleanup(setattr, Config, "sharedConfig", None)
