from owrx.property import PropertyLayer
from owrx.rigcontrol import RigControl
from test.config import ConfigTestCase
from unittest.mock import patch


class RigControlTest(ConfigTestCase):
    def testProfileDecides(self):
        props = PropertyLayer(rig_enabled=True, rig_tx_enabled=True)
        with patch.object(RigControl, "rigStart", return_value=True) as start, \
                patch.object(RigControl, "rigCommand", return_value=True) as command:
            rig = RigControl(props)
            self.assertTrue(rig.enabled)
            start.assert_called()
            command.reset_mock()
            rig.setTransmit(True)
            command.assert_called_once_with("T 1")
            props["rig_tx_enabled"] = False
            command.assert_called_with("T 0")
            command.reset_mock()
            rig.setTransmit(True)
            command.assert_not_called()
