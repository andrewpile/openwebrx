from owrx.bands import Band
from owrx.modes import Modes
from test.config import ConfigTestCase
from unittest.mock import patch


class BandTest(ConfigTestCase):
    def testInvalidUnderlyingModeIsSkipped(self):
        with patch.object(Modes, "getAvailableModes", return_value=Modes.getModes()), \
                patch("owrx.modes.Mode.is_available", return_value=True):
            band = Band({
                "name": "20m", "lower_bound": 14000000, "upper_bound": 14350000,
                "frequencies": {"ft8": [
                    {"frequency": 14074000, "underlying": "usb"},
                    {"frequency": 14090000, "underlying": "nonsense"},
                ]},
            })
        self.assertEqual([f["frequency"] for f in band.getDialFrequencies((0, 30000000))], [14074000])


class ModesTest(ConfigTestCase):
    def testFindChecksOnlyTheModeInQuestion(self):
        checked = []
        with patch("owrx.modes.Mode.is_available", autospec=True, side_effect=lambda m: checked.append(m) or True):
            self.assertEqual(Modes.findByModulation("ft8").modulation, "ft8")
        self.assertEqual([m.modulation for m in checked], ["ft8"])
        self.assertIsNone(Modes.findByModulation("nonsense"))
