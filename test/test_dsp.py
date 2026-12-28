import time
from csdr.chain.demodulator import DemodulatorError
from owrx import demodulators
from owrx.source import SdrSourceState
from test.source.test_lifecycle import FakeDirectSource, LifecycleTestCase, waitFor
from pycsdr.modules import Buffer
from unittest import skipUnless
from unittest.mock import Mock, patch


@skipUnless(hasattr(Buffer, "getReader"), "needs the signal processing library")
class DspManagerTest(LifecycleTestCase):
    def setUp(self):
        super().setUp()
        from owrx.dsp import DspManager

        self.source = self.create(FakeDirectSource, start_mod="usb")
        self.handler = Mock()
        self.dsp = DspManager(self.handler, self.source)
        self.addCleanup(self.dsp.stop)

    def change(self, prop, value):
        self.dsp.setProperty(prop, value)
        # pycsdr can hang when a module is stopped in the same instant as it was started
        time.sleep(0.01)

    def testDeviceFailsWhileCreating(self):
        from owrx.dsp import DspManager

        handler = Mock()
        # The connection stops everything when it hears of the failure, and once more later
        with patch.object(self.source, "addClient", side_effect=lambda dsp: dsp.stop()):
            DspManager(handler, self.source).stop()

    def testUnknownDemodulatorKeepsCurrentOnes(self):
        self.change("secondary_mod", "bpsk31")
        current, secondary = self.dsp.chain.demodulator, self.dsp.chain.secondaryDemodulator
        self.assertIsNotNone(secondary)
        for prop, value in [("mod", "nonsense"), ("mod", "bpsk31"), ("secondary_mod", "nonsense"), ("secondary_mod", "audio")]:
            with self.subTest(prop=prop, value=value):
                self.handler.reset_mock()
                self.change(prop, value)
                self.handler.write_demodulator_error.assert_called_once()
                self.assertIs(self.dsp.chain.demodulator, current)
                self.assertIs(self.dsp.chain.secondaryDemodulator, secondary)

    def testFailingDemodulatorKeepsCurrentOne(self):
        current = self.dsp.chain.demodulator
        with patch.object(demodulators, "_find", side_effect=DemodulatorError("no codec")):
            self.change("mod", "dmr")
        self.handler.write_demodulator_error.assert_called_once_with("no codec")
        self.assertIs(self.dsp.chain.demodulator, current)
        self.change("mod", "am")
        self.assertIsNot(self.dsp.chain.demodulator, current)

    def testOnlyCodecIsHandedOver(self):
        from csdr.chain.demodulator import CodecChain

        find = demodulators._find
        channels = []

        class OnlyChannel(find("analog.Am"), CodecChain):
            def __init__(self, server):
                if channels:
                    raise DemodulatorError("no free channel")
                channels.append(self)
                super().__init__()

            def stop(self):
                # the chain does this more than once
                if self in channels:
                    channels.remove(self)
                super().stop()

        with patch.object(demodulators, "_find", side_effect=lambda p: OnlyChannel if "digiham" in p else find(p)):
            self.change("mod", "dmr")
            first = self.dsp.chain.demodulator
            self.assertIsInstance(first, OnlyChannel)
            self.change("mod", "ysf")
            self.assertIsInstance(self.dsp.chain.demodulator, OnlyChannel)
            self.assertIsNot(self.dsp.chain.demodulator, first)
            self.change("mod", "am")
        self.handler.write_demodulator_error.assert_not_called()
        self.assertEqual(channels, [])

    def testSecondaryCanBeTurnedOff(self):
        self.change("secondary_mod", "bpsk31")
        self.change("secondary_mod", False)
        self.assertIsNone(self.dsp.chain.secondaryDemodulator)
        self.change("secondary_mod", "bpsk31")
        self.change("secondary_mod", None)
        self.assertIsNone(self.dsp.chain.secondaryDemodulator)
        self.handler.write_demodulator_error.assert_not_called()

    def testListenerSurvivesRestartOfSource(self):
        self.dsp.start()
        self.assertTrue(waitFor(lambda: self.handler.write_s_meter_level.called))
        self.source.setCenterFreq(7300000)
        self.assertEqual(len(self.source.getLog("started")), 2)
        self.assertIs(self.source.getState(), SdrSourceState.RUNNING)
        self.handler.reset_mock()
        self.assertTrue(waitFor(lambda: self.handler.write_s_meter_level.call_count > 5))
        self.assertTrue(waitFor(lambda: self.handler.write_dsp_data.called))

    def testSpectrumSurvivesRestartOfSource(self):
        from owrx.fft import SpectrumThread

        lines = []
        self.source.writeSpectrumData = lines.append
        spectrum = SpectrumThread(self.source)
        spectrum.start()
        self.addCleanup(spectrum.stop)
        self.assertTrue(waitFor(lambda: lines))
        count = len(spectrum.subscriptions)
        self.source.setCenterFreq(7300000)
        self.assertEqual(len(spectrum.subscriptions), count)
        lines.clear()
        self.assertTrue(waitFor(lambda: lines))
