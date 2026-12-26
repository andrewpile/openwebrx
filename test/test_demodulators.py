from owrx import demodulators
from owrx.demodulators import (
    createDemodulator, createSecondaryDemodulator, createSecondaryServiceDemodulator, createServiceDemodulator
)
from owrx.modes import DigitalMode, Modes, ServiceOnlyMode
from test.config import ConfigTestCase
from unittest.mock import MagicMock, Mock, patch


class DemodulatorsTest(ConfigTestCase):
    def setUp(self):
        super().setUp()
        self.find = Mock()
        for name, value in {"_find": self.find, "AgcProfile": Mock()}.items():
            patcher = patch.object(demodulators, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        # these start queues and threads
        patcher = patch.dict("sys.modules", {"owrx.wsjt": Mock(), "owrx.js8": Mock()})
        patcher.start()
        self.addCleanup(patcher.stop)

    def testEveryModeHasItsDemodulators(self):
        for mode in Modes.getModes():
            with self.subTest(mode=mode.modulation):
                if not isinstance(mode, DigitalMode):
                    createDemodulator(mode.modulation, MagicMock())
                    continue
                if isinstance(mode, ServiceOnlyMode):
                    with self.assertRaises(ValueError):
                        createSecondaryDemodulator(mode.modulation)
                else:
                    createSecondaryDemodulator(mode.modulation)
                for underlying in mode.underlying:
                    createDemodulator(underlying, MagicMock())
                if mode.is_service():
                    createSecondaryServiceDemodulator(mode.modulation)
                    createServiceDemodulator(mode.get_modulation())

    def testListenersCannotUseServiceDecoders(self):
        for mod in ["audio", "meteor-lrpt", "elektro-lrit", "noaa-apt-15", "noaa-apt-19"]:
            with self.subTest(mod=mod), self.assertRaises(ValueError):
                createSecondaryDemodulator(mod)
        self.find.assert_not_called()

    def testServicesCannotUseListenerDecoders(self):
        with self.assertRaises(ValueError):
            createSecondaryServiceDemodulator("bpsk31")
        with self.assertRaises(ValueError):
            createServiceDemodulator("wfm")

    def testServicesAreToldSo(self):
        createSecondaryServiceDemodulator("ais")
        self.find.return_value.assert_called_once_with(ais=True, service=True)

    def testSampleRateOfService(self):
        createServiceDemodulator("sam", 24000)
        self.find.return_value.assert_called_once_with(24000)
