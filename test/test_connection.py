import threading
from unittest import TestCase
from unittest.mock import MagicMock, patch

from owrx.connection import OpenWebRxReceiverClient
from owrx.property import PropertyLayer


class GetDspTest(TestCase):
    def setUp(self):
        self.client = object.__new__(OpenWebRxReceiverClient)
        self.client.dsp = None
        self.client.dspLock = threading.RLock()
        self.client.creatingDsp = False
        self.client.connectionProperties = {}
        self.client.stack = MagicMock()
        self.client.sdr = self.first = MagicMock(name="first")
        self.created = []

    def getDsp(self, whileCreating):
        def create(client, sdr):
            dsp = MagicMock(sdr=sdr)
            self.created.append(dsp)
            whileCreating(sdr)
            return dsp

        with patch("owrx.connection.DspManager", side_effect=create):
            return self.client.getDsp()

    def testDeviceStartsWhileCreating(self):
        dsp = self.getDsp(lambda sdr: self.client.handleSdrAvailable())
        self.assertEqual(self.created, [dsp])
        self.first.addSpectrumClient.assert_called_once_with(self.client)
        dsp.setProperties.assert_called_once_with({})

    def testDeviceFailsWhileCreating(self):
        second = MagicMock(name="second")

        def fail(sdr):
            self.client.sdr = second

        dsp = self.getDsp(fail)
        self.assertIs(dsp.sdr, second)
        self.created[0].stop.assert_called_once_with()

    def testLastDeviceFailsWhileCreating(self):
        def fail(sdr):
            self.client.sdr = None

        self.assertIsNone(self.getDsp(fail))
        self.created[0].stop.assert_called_once_with()

    def testTriesAgainAfterAnError(self):
        def fail(sdr):
            raise ValueError()

        with self.assertRaises(ValueError):
            self.getDsp(fail)
        self.assertIsNotNone(self.getDsp(lambda sdr: None))


class SetupTest(TestCase):
    def testFailureLeavesNoClientBehind(self):
        with (
            patch("owrx.connection.ClientRegistry") as registry,
            patch("owrx.connection.CpuUsageThread"),
            patch("owrx.connection.ReceiverDetails", return_value=PropertyLayer()),
            patch.object(OpenWebRxReceiverClient, "_setup", side_effect=ConnectionError()),
        ):
            clients = registry.getSharedInstance.return_value
            clients.robotScore.return_value = 0
            with self.assertRaises(ConnectionError):
                OpenWebRxReceiverClient(MagicMock())
            clients.removeClient.assert_called_once()
