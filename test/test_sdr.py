from owrx.property import PropertyLayer
from owrx.sdr import MappedSdrSources
from test.config import ConfigTestCase
from unittest.mock import Mock, patch


class MappedSdrSourcesTest(ConfigTestCase):
    def setUp(self):
        super().setUp()
        for name, value in {"_sdrTypeAvailable": lambda s, d: True, "buildNewSource": lambda s, i, p: Mock()}.items():
            patcher = patch.object(MappedSdrSources, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def testDeviceComesBackWithItsProfiles(self):
        device = PropertyLayer(type="test", profiles=PropertyLayer(a=PropertyLayer(name="A")))
        sources = MappedSdrSources(PropertyLayer(device=device))
        source = sources["device"]
        del device["profiles"]["a"]
        source.shutdown.assert_called_once_with()
        self.assertNotIn("device", sources)
        device["profiles"]["b"] = PropertyLayer(name="B")
        self.assertIn("device", sources)

    def testDeletedDeviceStaysAway(self):
        device = PropertyLayer(type="test", profiles=PropertyLayer(a=PropertyLayer(name="A")))
        config = PropertyLayer(device=device)
        sources = MappedSdrSources(config)
        del config["device"]
        device["profiles"]["b"] = PropertyLayer(name="B")
        self.assertNotIn("device", sources)
