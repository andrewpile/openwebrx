import subprocess
from unittest import TestCase
from unittest.mock import patch

from owrx.wifi import WiFi


class WiFiTest(TestCase):
    def testPasswordIsNotLogged(self):
        def fail(command, **kwargs):
            raise subprocess.CalledProcessError(4, command)

        wifi = WiFi()
        with patch("owrx.wifi.subprocess.run", side_effect=fail), self.assertLogs("owrx.wifi") as logs:
            self.assertFalse(wifi.add("network", "secret123"))
            self.assertFalse(wifi.startHotspot("network", "secret123"))
        text = "\n".join(logs.output)
        self.assertIn("nmcli returned 4", text)
        self.assertNotIn("secret123", text)

    def testChecksAgainAfterCancellation(self):
        wifi = WiFi()
        with patch("owrx.wifi.time.sleep"), patch.object(wifi, "getCurrentSSID", return_value="x") as check:
            wifi.startConnectionCheck(60)
            wifi.startConnectionCheck(0)
            thread = wifi.thread
            if thread:
                thread.join(5)
            check.assert_called_once()
