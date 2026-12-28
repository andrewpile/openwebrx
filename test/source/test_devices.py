from owrx.property import PropertyLayer
from owrx.source import SdrDeviceDescription
from owrx.source.fifi_sdr import FifiSdrSource
from owrx.source.sdrplay_remote import SdrplayRemoteSource
from owrx.source.soapy import SoapyConnectorSource
from owrx.source.soapy_remote import SoapyRemoteSource
from owrx.source.sxceiver import SxceiverSource
from test.config import ConfigTestCase
from unittest.mock import Mock
import owrx.source
import pkgutil

NOT_DEVICES = ["connector", "direct", "resampler", "soapy"]


class DevicesTest(ConfigTestCase):
    def create(self, cls, **device):
        profile = {"name": "A", "center_freq": 7100000, "samp_rate": 48000, **device.pop("profile", {})}
        source = cls("test", PropertyLayer(name="test", profiles=PropertyLayer(a=PropertyLayer(**profile)), **device))
        # looks like it is running
        source.monitor = Mock()
        source.sendControlMessage = Mock()
        return source

    def testClassNamesMatchDeviceTypes(self):
        for _, name, _ in pkgutil.walk_packages(owrx.source.__path__):
            if name in NOT_DEVICES:
                continue
            with self.subTest(type=name):
                SdrDeviceDescription.getByType(name)
                className = "".join(x for x in name.title() if x.isalnum()) + "Source"
                module = __import__("owrx.source." + name, fromlist=[className])
                self.assertTrue(hasattr(module, className))

    def testOptionalKeysHaveInputs(self):
        # the settings UI looks up an input for every one of them
        for name in ["mirics", "sxceiver", "airspyhf"]:
            with self.subTest(type=name):
                description = SdrDeviceDescription.getByType(name)
                ids = [i.id for i in description.getInputs()]
                for key in description.getProfileOptionalKeys():
                    self.assertIn(key, ids)

    def testSxceiverForwardsAllChanges(self):
        source = self.create(SxceiverSource, clk_freq=38400000, profile={"clk_prescaler": 768})
        source.onPropertyChange({"center_freq": 7200000, "clk_prescaler": 1536})
        source.sendControlMessage.assert_called_once_with(
            {"center_freq": 7200000, "clk_prescaler": 1536, "samp_rate": 25000}
        )

    def testSoapySettingsLeaveOutMissingValues(self):
        class Source(SoapyConnectorSource):
            driver = "test"
            soapySettings = {"rf_notch": "rfnotch_ctrl", "dab_notch": "dabnotch_ctrl"}

        source = self.create(Source, rf_notch=True, dab_notch=None)
        source.onPropertyChange({"rf_notch": True})
        source.sendControlMessage.assert_called_once_with({"settings": "rfnotch_ctrl=true"})

    def testRemoteReplacesParametersOfDevice(self):
        source = self.create(SoapyRemoteSource, device="remote=1.1.1.1,serial=5", remote="2.2.2.2:1234")
        self.assertIn("-d serial=5,driver=remote,remote=2.2.2.2:1234", source.getCommand()[0])

    def testSdrplayRemoteDriver(self):
        source = self.create(SdrplayRemoteSource, remote="2.2.2.2:1234", remote_driver="other")
        self.assertIn("remote:driver=sdrplay", source.getCommand()[0])

    def testFifi(self):
        source = self.create(FifiSdrSource, device="hw:1")
        source.stop = Mock()
        source.start = Mock()
        source.sendRockProgFrequency = Mock()
        source.props["lfo_offset"] = 1000
        source.sendRockProgFrequency.assert_called_once_with(7101000)
        source.start.assert_not_called()
        source.props["samp_rate"] = 96000
        source.start.assert_called_once_with()

        source.monitor = None
        source.sendRockProgFrequency.reset_mock()
        source.setCenterFreq(7200000)
        source.sendRockProgFrequency.assert_not_called()
