from owrx.feature import FeatureCache, FeatureDetector
from test.config import ConfigTestCase
from unittest.mock import patch
import os


class FeatureDetectorTest(ConfigTestCase):
    def setUp(self):
        super().setUp()
        self.detector = FeatureDetector()
        for patcher in [
            patch.dict(os.environ, {"PATH": self.folder}),
            patch.object(FeatureCache, "sharedInstance", None),
        ]:
            patcher.start()
            self.addCleanup(patcher.stop)

    def install(self, name, script):
        path = os.path.join(self.folder, name)
        with open(path, "w") as f:
            f.write("#!/bin/sh\necho x >> {}/{}.runs\n{}\n".format(self.folder, name, script))
        os.chmod(path, 0o755)

    def getRuns(self, name):
        try:
            with open(os.path.join(self.folder, name + ".runs")) as f:
                return len(f.readlines())
        except FileNotFoundError:
            return 0

    def testCommandsAreNotRun(self):
        self.assertFalse(self.detector.has_msk144decoder())
        self.install("msk144decoder", "sleep 5")
        self.assertTrue(self.detector.has_msk144decoder())
        self.assertEqual(self.getRuns("msk144decoder"), 0)

    def testDriversAreListedOnce(self):
        self.install("soapy_connector", "echo airspyhf; echo rtlsdr")
        self.assertTrue(self.detector._has_soapy_driver("airspyhf"))
        self.assertTrue(self.detector._has_soapy_driver("rtlsdr"))
        self.assertFalse(self.detector._has_soapy_driver("lime"))
        self.assertEqual(self.getRuns("soapy_connector"), 1)

    def testVersions(self):
        self.assertFalse(self.detector._has_wsjtx_version((2, 3)))
        self.install("wsjtx_app_version", "echo 'WSJT-X 2.6.1'")
        self.assertTrue(self.detector._has_wsjtx_version((2, 3)))
        self.assertFalse(self.detector._has_wsjtx_version((2, 7)))
        self.install("acarsdec", "echo >&2; echo 'Acarsdec v3.7 Copyright (c) someone' >&2; exit 1")
        self.assertTrue(self.detector._has_acarsdec_version((3, 2)))

    def testDream(self):
        # a long help text used to be cut off once the process had ended
        self.install("dream", "i=0; while [ $i -lt 5000 ]; do echo $i; i=$((i+1)); done >&2; echo '  --status-socket <s>' >&2; exit 0")
        self.assertTrue(self.detector.has_dream_2_2())
        self.install("dream", "echo 'usage' >&2; exit 0")
        self.assertFalse(self.detector.has_dream_2_2())
