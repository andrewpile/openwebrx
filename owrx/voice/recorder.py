"""
Records one conversation: demodulates its frequency, leaves out the pauses,
and hands the result over to the library.
"""

from csdr.chain import Chain
from csdr.chain.analog import Am, NFm, Ssb
from csdr.chain.selector import Selector
from pycsdr.modules import Buffer, Convert
from pycsdr.types import AgcProfile, Format
from owrx.voice.library import VoiceLibrary
from array import array
from datetime import datetime, timezone
from queue import Queue
from subprocess import run

import os
import threading
import time

import logging

logger = logging.getLogger(__name__)

AUDIO_RATE = 16000
BYTES_PER_SEC = AUDIO_RATE * 2


def isSpeech(samples: array) -> bool:
    """Whether the loudness goes up and down the way it does in speech."""
    size = AUDIO_RATE // 25
    frames = []
    for i in range(0, len(samples) - size, size):
        # Every 4th sample is enough to tell how loud it is
        part = samples[i:i + size:4]
        frames.append((sum(s * s for s in part) / len(part)) ** 0.5)
    # Look at each second by itself, as reception fades
    spreads = []
    for i in range(0, len(frames) - 24, 25):
        second = frames[i:i + 25]
        mean = sum(second) / 25
        if mean > 0:
            spreads.append((sum((f - mean) ** 2 for f in second) / 25) ** 0.5 / mean)
    return len(spreads) > 0 and sum(spreads) / len(spreads) >= VoiceRecorder.UNEVEN


def outline(samples: array, points: int = 96) -> list:
    """Loudness over time, for the picture of a recording. 0 to 100."""
    size = max(1, len(samples) // points)
    levels = []
    for i in range(points):
        part = samples[i * size:(i + 1) * size:16]
        levels.append((sum(s * s for s in part) / len(part)) ** 0.5 if len(part) else 0)
    top = max(levels) or 1
    return [round(100 * v / top) for v in levels]


class VoiceRecorder(object):
    # Seconds of audio to keep before and after someone talks
    BEFORE = 0.6
    AFTER = 1.0
    # Seconds of someone talking that make a recording worth keeping
    WORTHY = 5
    # Same for aircraft, an answer often takes no longer
    WORTHY_AM = 1
    # Seconds of audio in a recording, longer conversations get several
    LONGEST = 20 * 60
    # How much the loudness has to vary, compared to its average
    UNEVEN = 0.15

    # Data starts with what was received before, at the given time
    def __init__(self, signal, bandwidth: int, centerFreq: int, history: list, historyTime: float):
        self.signal = signal
        self.startTime = historyTime
        self.wallOffset = time.time() - time.monotonic()
        self.name = None
        self.first = None
        self.last = None
        self.talk = []
        self.levels = [0.0, 0]
        self.pending = bytearray()
        self.position = 0
        self.kept = 0
        self.stopping = False

        self.path = VoiceLibrary.getSharedInstance().getPath("{0}-{1}.part".format(signal.frequency, time.time_ns()))
        self.file = open(self.path, "wb")

        self.chain = self._createChain(bandwidth, signal.frequency - centerFreq)
        self.input = Buffer(Format.COMPLEX_FLOAT)
        self.chain.setReader(self.input.getReader())
        self.output = Buffer(Format.SHORT)
        self.reader = self.output.getReader()
        self.chain.setWriter(self.output)

        self.queue = Queue()
        for data in history:
            self.queue.put(data)
        self.feeder = threading.Thread(target=self._feed, args=(bandwidth * 8,), name="voice-feed", daemon=True)
        self.writer = threading.Thread(target=self._write, name="voice-write", daemon=True)
        self.feeder.start()
        self.writer.start()

    def _createChain(self, bandwidth: int, offset: int) -> Chain:
        modulation = self.signal.modulation
        low, high = {
            "usb": (100, 2800),
            "lsb": (-2800, -100),
            "am": (-4000, 4000),
            "nfm": (-6250, 6250),
        }[modulation]
        selector = Selector(bandwidth, AUDIO_RATE, withSquelch=False)
        selector.setFrequencyOffset(offset)
        selector.setBandpass(low, high)
        demodulator = Am() if modulation == "am" else NFm(AUDIO_RATE) if modulation == "nfm" else Ssb(AgcProfile.SLOW)
        return Chain([selector, demodulator, Convert(Format.FLOAT, Format.SHORT)])

    # Received data, as it comes
    def feed(self, data: bytes) -> None:
        self.queue.put(data)

    def _feed(self, bytesPerSec: int) -> None:
        while True:
            data = self.queue.get()
            if data is None:
                break
            self.input.write(data)
            # Catch up with the history without flooding the demodulator
            if self.queue.qsize() > 2:
                time.sleep(len(data) / bytesPerSec / 5)

    # Tell if someone is talking at the given time
    def mark(self, active: bool, level: float, now: float) -> None:
        if not active:
            return
        self.levels[0] += level
        self.levels[1] += 1
        if self.first is None:
            self.first = now
        self.last = now
        start, end = now - self.BEFORE, now + self.AFTER
        talk = self.talk
        if talk and start <= talk[-1][1]:
            talk[-1][1] = end
        else:
            talk.append([start, end])

    def isFull(self) -> bool:
        return self.kept >= self.LONGEST * BYTES_PER_SEC

    def _write(self) -> None:
        while True:
            data = self.reader.read()
            if data is None:
                break
            self.pending += bytes(data)
            # It takes a moment until it is known if someone is talking
            self._keep(len(self.pending) - 3 * BYTES_PER_SEC)

    # Write out the parts of the pending audio in which someone is talking
    def _keep(self, length: int) -> None:
        length -= length % 2
        block = BYTES_PER_SEC // 10
        while length >= block:
            t = self.startTime + self.position / BYTES_PER_SEC
            while len(self.talk) > 1 and self.talk[0][1] < t:
                self.talk.pop(0)
            if self.talk and self.talk[0][0] <= t <= self.talk[0][1]:
                self.file.write(self.pending[:block])
                self.kept += block
            del self.pending[:block]
            self.position += block
            length -= block

    def getDetails(self) -> dict:
        started = self.wallOffset + (self.first or self.signal.since)
        return {
            "started": round(started),
            "frequency": self.signal.frequency,
            "modulation": self.signal.modulation,
        }

    # Ends the recording, and saves it if it is worth keeping
    def stop(self) -> None:
        if self.stopping:
            return
        self.stopping = True
        threading.Thread(target=self._finish, name="voice-finish").start()

    def _finish(self) -> None:
        try:
            self.queue.put(None)
            self.feeder.join()
            # Let the last data get through
            time.sleep(0.5)
            self.chain.stop()
            self.reader.stop()
            self.writer.join()
            self._keep(len(self.pending))
            self.file.close()
            self._save()
        except Exception:
            logger.exception("Error finishing recording on %d", self.signal.frequency)
        finally:
            if os.path.exists(self.path):
                os.unlink(self.path)

    def _save(self) -> None:
        seconds = self.kept / BYTES_PER_SEC
        # Strength is measured ten times per second
        worthy = self.WORTHY_AM if self.signal.modulation == "am" else self.WORTHY
        if self.levels[1] < worthy * 10:
            logger.debug("Dropping recording on %d, too short", self.signal.frequency)
            return
        samples = array("h")
        with open(self.path, "rb") as file:
            samples.frombytes(file.read())
        if not isSpeech(samples):
            logger.debug("Dropping recording on %d, not speech", self.signal.frequency)
            return

        details = self.getDetails()
        details.update({
            "ended": round(self.wallOffset + self.last),
            "duration": round(seconds, 1),
            "level": round(self.levels[0] / self.levels[1], 1),
            "outline": outline(samples),
        })
        library = VoiceLibrary.getSharedInstance()
        name = "{0}-{1}".format(
            datetime.fromtimestamp(details["started"], timezone.utc).strftime("%Y%m%d-%H%M%S"),
            details["frequency"] // 1000
        )
        run(
            ["lame", "--quiet", "-r", "-m", "m", "--signed", "--bitwidth", "16", "-s", str(AUDIO_RATE / 1000),
             "-b", "32", "-", library.getPath(name + ".mp3")],
            check=True, input=samples.tobytes()
        )
        library.add(name, details)
        logger.info("Saved recording '%s', %d seconds", name, seconds)
