from owrx.property import PropertyLayer
from owrx.source import SdrClientClass, SdrSourceEventClient, SdrSourceState
from owrx.source.connector import ConnectorSource
from owrx.source.direct import DirectSource
from pathlib import Path
from test.config import ConfigTestCase
from unittest.mock import Mock, patch
import os
import sys
import threading
import time

FAKE_CONNECTOR = str(Path(__file__).resolve().parents[1] / "fake_connector.py")


def waitFor(condition, timeout=10):
    end = time.time() + timeout
    while time.time() < end:
        if condition():
            return True
        time.sleep(0.02)
    return False


def isRunning(pid):
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False


class FakeProcess:
    """Runs the fake connector in place of the actual command."""

    def __init__(self, props, log):
        self.log = log
        self.deaf = False
        super().__init__("test", props)
        self.retryDelay = 0.1

    def getCommand(self):
        # one string, since a list of them would be a shell pipeline
        control = getattr(self, "controlPort", 0) or self.port + 1
        return ["{} {} {} {} {} {}".format(
            sys.executable, FAKE_CONNECTOR, self.port, control, self.log, "deaf" if self.deaf else ""
        )]

    def getLog(self, prefix):
        if not os.path.exists(self.log):
            return []
        with open(self.log) as f:
            return [line[len(prefix) + 1:].strip() for line in f if line.startswith(prefix)]


class FakeConnectorSource(FakeProcess, ConnectorSource):
    pass


class FakeDirectSource(FakeProcess, DirectSource):
    pass


class Client(SdrSourceEventClient):
    def __init__(self):
        self.states = []
        self.failures = 0

    def onStateChange(self, state):
        self.states.append(state)

    def onFail(self):
        self.failures += 1


class LifecycleTestCase(ConfigTestCase):
    def create(self, cls=FakeConnectorSource, **device):
        profiles = PropertyLayer(a=PropertyLayer(name="A", center_freq=7100000, samp_rate=48000))
        self.device = PropertyLayer(name="test", profiles=profiles, **device)
        source = cls(self.device, os.path.join(self.folder, "log"))
        self.addCleanup(source.stop)
        self.client = Client()
        source.addClient(self.client)
        self.client.states.clear()
        return source


class LifecycleTest(LifecycleTestCase):
    def testStartRetuneStop(self):
        source = self.create()
        source.start()
        self.assertIs(source.getState(), SdrSourceState.RUNNING)
        source.setCenterFreq(7200000)
        self.assertTrue(waitFor(lambda: "center_freq:7200000" in source.getLog("control")))
        source.stop()
        self.assertFalse(isRunning(int(source.getLog("started")[0])))
        states = [SdrSourceState.RUNNING, SdrSourceState.STOPPING, SdrSourceState.STOPPED]
        self.assertEqual(self.client.states, states)
        self.assertEqual(self.client.failures, 0)

        source.start()
        self.assertIs(source.getState(), SdrSourceState.RUNNING)

    def testFailedStartIsRetried(self):
        source = self.create()
        with patch.object(source, "postStart", side_effect=ConnectionRefusedError()):
            source.start()
        self.assertTrue(waitFor(lambda: source.getState() is SdrSourceState.RUNNING))
        first, second = source.getLog("started")
        self.assertFalse(isRunning(int(first)))
        self.assertTrue(isRunning(int(second)))

    def testFailedStreamIsOpenedAgain(self):
        source = self.create()
        opened = Mock()
        with patch("owrx.source.Buffer"), patch("owrx.source.Format"), \
                patch.object(source, "_getTcpSource", side_effect=[ConnectionRefusedError(), opened]):
            with self.assertRaises(ConnectionRefusedError):
                source.getBuffer()
            opened.setWriter.assert_not_called()
            self.assertIs(source.getBuffer(), source.getBuffer())
            opened.setWriter.assert_called_once()

    def testRepeatedFailure(self):
        source = self.create()
        source.maxRetries = 3
        with patch.object(source, "postStart", side_effect=ConnectionRefusedError()):
            source.start()
            self.assertTrue(waitFor(source.isFailed))
        self.assertEqual(self.client.failures, 1)
        pids = source.getLog("started")
        self.assertEqual(len(pids), 3)
        self.assertFalse(any(isRunning(int(pid)) for pid in pids))

    def testStopWhileStarting(self):
        source = self.create()
        source.deaf = True
        starter = threading.Thread(target=source.start)
        starter.start()
        self.assertTrue(waitFor(lambda: source.getLog("started")))
        begin = time.time()
        source.stop()
        self.assertLess(time.time() - begin, 5)
        starter.join(5)
        self.assertFalse(starter.is_alive())
        self.assertFalse(isRunning(int(source.getLog("started")[0])))
        self.assertIsNone(source.restartTimer)
        self.assertEqual(source.retryCount, 0)
        self.assertFalse(source.isFailed())

    def testCrashIsAFailure(self):
        source = self.create()
        source.start()
        os.kill(int(source.getLog("started")[0]), 9)
        self.assertTrue(waitFor(lambda: self.client.failures == 1))

    def testStopDoesNotWaitForClientsThatWaitForTheSource(self):
        # clients hold their own lock when they ask for the buffer, and need it when the source stops
        source = self.create()
        source.start()
        lock = threading.RLock()
        locked = threading.Event()
        stopping = threading.Event()

        class LockingClient(Client):
            def onStateChange(self, state):
                if state is SdrSourceState.STOPPING:
                    stopping.set()
                    with lock:
                        pass

        source.addClient(LockingClient())

        def useSource():
            with lock:
                locked.set()
                stopping.wait(5)
                with source.modificationLock:
                    pass

        threads = [threading.Thread(target=useSource, daemon=True), threading.Thread(target=source.stop, daemon=True)]
        threads[0].start()
        locked.wait(5)
        threads[1].start()
        for t in threads:
            t.join(5)
        self.assertFalse(any(t.is_alive() for t in threads))

    def testShutdownIsFinal(self):
        source = self.create()
        source.start()
        source.shutdown()
        self.device["always-on"] = True
        self.device["enabled"] = True
        self.assertIsNone(source.monitor)
        self.assertEqual(len(source.getLog("started")), 1)

    def testDirectSourceOnlyRestartsWhenRunning(self):
        source = self.create(FakeDirectSource)
        source.setCenterFreq(7200000)
        self.assertEqual(source.getLog("started"), [])
        source.start()
        source.setCenterFreq(7300000)
        self.assertEqual(len(source.getLog("started")), 2)
        self.assertIs(source.getState(), SdrSourceState.RUNNING)

    def testUserKeepsSourceRunning(self):
        source = self.create()
        self.client.getClientClass = lambda: SdrClientClass.USER
        source.removeClient(self.client)
        source.addClient(self.client)
        self.assertIs(source.getState(), SdrSourceState.RUNNING)
        source.removeClient(self.client)
        self.assertIs(source.getState(), SdrSourceState.STOPPED)
