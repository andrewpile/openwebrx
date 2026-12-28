"""
Records the voice conversations on whatever band the radio is on.

There is no list of frequencies to record, as people talk wherever there is
room. The monitor watches the spectrum instead, and starts a recorder for each
voice signal that comes up.
"""

from csdr.chain.fft import FftChain
from pycsdr.modules import Buffer
from pycsdr.types import Format
from owrx.bookmarks import Bookmarks
from owrx.config import Config
from owrx.feature import FeatureDetector
from owrx.property import PropertyDeleted
from owrx.sdr import SdrService
from owrx.source import SdrSourceEventClient, SdrSourceState, SdrClientClass
from owrx.voice.detector import ROWS_PER_SEC, createDetector, segmentsWithin
from owrx.voice.recorder import VoiceRecorder
from owrx.voice.transcriber import Transcriber
from array import array
from collections import deque

import threading
import time

import logging

logger = logging.getLogger(__name__)


class Listener(object):
    """Listens to one band until stopped."""

    # Conversations to record at the same time
    MAX_RECORDERS = 12
    # Seconds without anyone talking that end a conversation
    QUIET = 90
    # Pilots are brief, and the next one has something else to say
    QUIET_AM = 30
    # Seconds of received data to keep, as it takes a while to notice a signal
    HISTORY = 10
    # Edges of the received band are not usable
    USABLE = 0.96

    def __init__(self, source, centerFreq: int, bandwidth: int, segments: list):
        self.centerFreq = centerFreq
        self.bandwidth = bandwidth
        self.segments = segments
        self.running = True
        self.lock = threading.Lock()
        self.history = deque()
        self.historyBytes = 0
        self.recorders = {}
        # Broadcasts that never stop, like the weather at airports
        half = bandwidth / 2
        self.skipped = {
            b.getFrequency() for b in Bookmarks.getSharedInstance().getBookmarks((centerFreq - half, centerFreq + half))
            if not b.isScannable()
        }

        # Voices on shortwave need a closer look than whole channels do
        width = 125 if any(s.isSsb() for s in segments) else 1000
        self.size = 1024
        while bandwidth / self.size > width:
            self.size *= 2
        cell = bandwidth / self.size
        first = centerFreq - bandwidth / 2
        self.detectors = []
        for s in segments:
            # Look at a bit more than the segment itself
            a = max(0, int((s.low - 4000 - first) / cell))
            b = min(self.size, int((s.high + 4000 - first) / cell))
            self.detectors.append((a, b, createDetector(s, first + a * cell, cell, b - a)))

        self.fft = FftChain(bandwidth, self.size, 0.01, ROWS_PER_SEC, "none")
        self.rowBuffer = Buffer(Format.FLOAT)
        self.rowReader = self.rowBuffer.getReader()
        self.fft.setWriter(self.rowBuffer)
        self.dataReader = source.getBuffer().getReader()
        self.fft.setReader(source.getBuffer().getReader())
        for target in (self._readData, self._readRows):
            threading.Thread(target=target, name="voice-" + target.__name__, daemon=True).start()

    def stop(self) -> None:
        self.running = False
        self.dataReader.stop()
        self.rowReader.stop()
        self.fft.stop()
        with self.lock:
            for recorder in self.recorders.values():
                recorder.stop()
            self.recorders.clear()

    def _readData(self) -> None:
        keep = self.HISTORY * self.bandwidth * 8
        while self.running:
            data = self.dataReader.read()
            if data is None:
                break
            data = bytes(data)
            with self.lock:
                self.history.append((time.monotonic(), data))
                self.historyBytes += len(data)
                while self.historyBytes > keep:
                    self.historyBytes -= len(self.history.popleft()[1])
                for recorder in self.recorders.values():
                    recorder.feed(data)

    def _readRows(self) -> None:
        pending = bytearray()
        rowBytes = self.size * 4
        while self.running:
            data = self.rowReader.read()
            if data is None:
                break
            pending += bytes(data)
            while len(pending) >= rowBytes:
                row = array("f", bytes(pending[:rowBytes]))
                del pending[:rowBytes]
                try:
                    self._processRow(row, time.monotonic())
                except Exception:
                    logger.exception("Error looking for voices")

    def _processRow(self, row, now: float) -> None:
        for a, b, detector in self.detectors:
            detector.update(row[a:b], now)
            for signal in list(detector.signals):
                recorder = self.recorders.get(signal)
                if recorder is None:
                    if signal.frequency in self.skipped or len(self.recorders) >= self.MAX_RECORDERS:
                        detector.drop(signal)
                        continue
                    recorder = self._startRecorder(signal, now)
                recorder.mark(signal.active, signal.level, now)
                quiet = self.QUIET_AM if signal.modulation == "am" else self.QUIET
                if now - signal.lastActive > quiet or recorder.isFull():
                    with self.lock:
                        del self.recorders[signal]
                    recorder.stop()
                    detector.drop(signal)

    def _startRecorder(self, signal, now: float) -> VoiceRecorder:
        with self.lock:
            history = [data for _, data in self.history]
            # Data is stamped when it is complete
            since = self.history[0][0] if self.history else now
            recorder = VoiceRecorder(signal, self.bandwidth, self.centerFreq, history, since)
            # What was said before it was sure to be a voice
            for t, level in signal.past:
                if t >= since:
                    recorder.mark(True, level, t)
            self.recorders[signal] = recorder
        logger.debug("Recording %s on %d", signal.modulation, signal.frequency)
        return recorder

    def getActive(self) -> list:
        with self.lock:
            return [
                dict(recorder.getDetails(), talking=signal.active)
                for signal, recorder in self.recorders.items()
            ]


class VoiceMonitor(SdrSourceEventClient):
    """Keeps a listener on the band that a radio is on."""

    def __init__(self, source):
        self.source = source
        self.lock = threading.RLock()
        self.listener = None
        self.timer = None
        source.addClient(self)
        self.subscription = source.getProps().filter("center_freq", "samp_rate").wire(self._restart)
        if source.isAvailable():
            self._restart()

    # Bands get switched in quick succession when someone looks around
    def _restart(self, *args) -> None:
        with self.lock:
            self._stopListener()
            self.timer = threading.Timer(5, self._startListener)
            self.timer.daemon = True
            self.timer.start()

    def _stopListener(self) -> None:
        with self.lock:
            if self.timer is not None:
                self.timer.cancel()
                self.timer = None
            if self.listener is not None:
                self.listener.stop()
                self.listener = None

    def _startListener(self) -> None:
        with self.lock:
            if self.listener is not None or not self.source.isAvailable():
                return
            props = self.source.getProps()
            centerFreq, bandwidth = props["center_freq"], props["samp_rate"]
            half = bandwidth * Listener.USABLE / 2
            segments = segmentsWithin(centerFreq - half, centerFreq + half)
            if segments:
                self.listener = Listener(self.source, centerFreq, bandwidth, segments)

    def getClientClass(self) -> SdrClientClass:
        return SdrClientClass.INACTIVE

    def onStateChange(self, state: SdrSourceState):
        if state is SdrSourceState.RUNNING:
            self._restart()
        elif state is SdrSourceState.STOPPING:
            self._stopListener()

    def onFail(self):
        self._stopListener()

    def onShutdown(self):
        self.shutdown()

    def shutdown(self) -> None:
        self.subscription.cancel()
        self.source.removeClient(self)
        self._stopListener()

    def getActive(self) -> list:
        listener = self.listener
        return listener.getActive() if listener else []


class VoiceService(object):
    monitors = {}
    transcriber = None

    @staticmethod
    def start() -> None:
        Config.get().wireProperty("voice_enabled", VoiceService._setEnabled)
        SdrService.getActiveSources().wire(VoiceService._sourcesChanged)
        VoiceService.transcriber = Transcriber()
        VoiceService.transcriber.start()

    @staticmethod
    def stop() -> None:
        VoiceService._setEnabled(False)
        if VoiceService.transcriber is not None:
            VoiceService.transcriber.stop()

    @staticmethod
    def _setEnabled(enabled: bool) -> None:
        for monitor in list(VoiceService.monitors.values()):
            monitor.shutdown()
        VoiceService.monitors = {}
        if enabled and FeatureDetector().is_available("mp3"):
            for key, source in SdrService.getActiveSources().items():
                VoiceService.monitors[key] = VoiceMonitor(source)

    @staticmethod
    def _sourcesChanged(changes) -> None:
        for key, source in changes.items():
            monitor = VoiceService.monitors.pop(key, None)
            if monitor is not None:
                monitor.shutdown()
            if source is not PropertyDeleted and Config.get()["voice_enabled"]:
                VoiceService.monitors[key] = VoiceMonitor(source)

    # Conversations that are being recorded right now
    @staticmethod
    def getActive() -> list:
        return [r for m in list(VoiceService.monitors.values()) for r in m.getActive()]
