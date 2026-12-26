import json
import socket
import threading
from unittest import TestCase
from unittest.mock import patch

from owrx.gps import GpsdClient, GpsUpdater

POLL = {"class": "POLL", "active": 1, "tpv": [{"mode": 2, "lat": 1.5, "lon": 2.5}], "sky": [{}]}


class GpsTest(TestCase):
    def testReconnects(self):
        with socket.create_server(("127.0.0.1", 0)) as server:
            client = GpsdClient(*server.getsockname())

            def serve():
                # Each connection answers once, and is gone then
                for _ in range(2):
                    connection, _ = server.accept()
                    with connection, connection.makefile("rw") as file:
                        for lines in [
                            [{"class": "VERSION"}], [{"class": "DEVICES", "devices": [1]}, {"class": "WATCH"}], [POLL]
                        ]:
                            if lines[0]["class"] != "VERSION":
                                file.readline()
                            for line in lines:
                                file.write(json.dumps(line) + "\n")
                            file.flush()

            thread = threading.Thread(target=serve, daemon=True)
            thread.start()
            self.assertEqual(client.getPosition().position(), (1.5, 2.5))
            # Notices the lost connection, and comes back
            self.assertIsNone(client.getPosition())
            self.assertEqual(client.getPosition().position(), (1.5, 2.5))
            client.disconnect()
            thread.join(5)

    def testSilentServer(self):
        with socket.create_server(("127.0.0.1", 0)) as server, patch.object(GpsdClient, "TIMEOUT", 0.05):
            self.assertIsNone(GpsdClient(*server.getsockname()).getPosition())

    def testRestart(self):
        with patch("owrx.gps.Config"), patch("owrx.gps.GpsdClient"):
            updater = GpsUpdater()
            for _ in range(2):
                updater._toggleUpdates(True)
                self.assertTrue(updater.thread.is_alive())
                updater._toggleUpdates(False)
                self.assertIsNone(updater.thread)
