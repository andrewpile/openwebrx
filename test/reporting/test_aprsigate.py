import socket
import threading
from unittest import TestCase
from unittest.mock import MagicMock, patch

from owrx.property import PropertyLayer
from owrx.reporting.aprsigate import AprsIgate


def packet(**values):
    return {"source": "N0CALL-9", "destination": "APRS", "path": ["WIDE1-1"], "data": "!hi", **values}


class AprsIgateTest(TestCase):
    def setUp(self):
        self.config = PropertyLayer(
            aprs_igate_enabled=True, aprs_igate_legacy=False, aprs_igate_server="localhost",
            aprs_callsign="K1ABC", aprs_igate_password="1", aprs_igate_beacon=False,
            receiver_gps={"lat": 0, "lon": 0},
        )
        patcher = patch("owrx.reporting.aprsigate.Config")
        patcher.start().get.return_value = self.config
        self.addCleanup(patcher.stop)
        self.igate = AprsIgate()
        self.addCleanup(self.igate.stop)

    def testLine(self):
        cases = [
            ({}, "N0CALL-9>APRS,WIDE1-1,qAO,K1ABC:!hi"),
            ({"path": []}, "N0CALL-9>APRS,qAO,K1ABC:!hi"),
            ({"path": ["W1XYZ-1*", "WIDE2*"]}, "N0CALL-9>APRS,W1XYZ-1*,WIDE2*,qAO,K1ABC:!hi"),
            ({"destination": None}, "N0CALL-9>APRS,WIDE1-1,qAO,K1ABC:!hi"),
            ({"data": ">Grüße"}, "N0CALL-9>APRS,WIDE1-1,qAO,K1ABC:>Grüße"),
            # one packet is one line
            ({"data": "!hi\r"}, "N0CALL-9>APRS,WIDE1-1,qAO,K1ABC:!hi"),
            ({"data": "!hi\r\nsecond"}, "N0CALL-9>APRS,WIDE1-1,qAO,K1ABC:!hi"),
            ({"data": "!hi\nsecond"}, "N0CALL-9>APRS,WIDE1-1,qAO,K1ABC:!hi"),
        ]
        for values, expected in cases:
            with self.subTest(values=values):
                self.assertEqual(self.igate.buildTnc2Line(packet(**values), "K1ABC"), expected)

    def testInvalidPacket(self):
        for values in [
            {"source": "N0CALL\r\nX"}, {"source": "A>B"}, {"source": ""}, {"destination": "AP:RS"},
            {"path": ["WIDE1-1\n"]}, {"path": ["A,B"]}, {"path": ["A**"]}, {"data": "\r\nsecond"}, {"data": ""},
        ]:
            with self.subTest(values=values):
                with self.assertRaises(ValueError):
                    self.igate.buildTnc2Line(packet(**values), "K1ABC")
                with patch.object(self.igate.worker, "put") as put:
                    self.igate.spot(packet(**values))
                    put.assert_not_called()

    def testStoppedReporterStaysOff(self):
        self.igate.stop()
        self.config["aprs_igate_beacon"] = True
        self.assertFalse(self.igate.isEnabled())
        self.assertIsNone(self.igate.beaconThread)

    def testStoppedWhileConnecting(self):
        connection = MagicMock()
        connection.recv.side_effect = lambda _: self.igate.stop() or b"# logresp K1ABC verified, server T2TEST"
        with patch("owrx.reporting.aprsigate.socket.create_connection", return_value=connection):
            self.igate.send("first")
        self.assertIsNone(self.igate.socket)
        connection.close.assert_called()
        connection.sendall.assert_called_once()

    def testReconnectsWhenServerIsGone(self):
        with socket.create_server(("127.0.0.1", 0)) as server:
            self.config["aprs_igate_server"] = "127.0.0.1:%d" % server.getsockname()[1]
            lines = []

            def serve():
                # Closes the first connection after the first line
                for _ in range(2):
                    connection, _ = server.accept()
                    with connection, connection.makefile("rwb") as file:
                        file.readline()
                        file.write(b"# hello\r\n")
                        file.flush()
                        # Comes on its own, as the client expects two answers
                        ready.wait(5)
                        file.write(b"# logresp K1ABC verified, server T2TEST\r\n")
                        file.flush()
                        lines.append(file.readline())

            ready = threading.Event()
            thread = threading.Thread(target=serve, daemon=True)
            thread.start()
            threading.Timer(0.2, ready.set).start()
            self.igate.send("first")
            for _ in range(100):
                if lines:
                    break
                threading.Event().wait(0.02)
            threading.Event().wait(0.1)
            ready.clear()
            threading.Timer(0.2, ready.set).start()
            self.igate.send("second")
            thread.join(5)
        self.assertEqual(lines, [b"first\r\n", b"second\r\n"])
