"""
Finds voice signals in a band, given its spectrum.

Knows nothing about the radio or the recordings, it only sees rows of signal
levels, ROWS_PER_SEC of them per second, and reports the signals it is sure of.
"""

from abc import ABCMeta, abstractmethod
from array import array

ROWS_PER_SEC = 10


class Segment(object):
    """Part of a band where people talk, all of them using the same modulation."""

    def __init__(self, low: int, high: int, modulation: str, step: int = 500):
        self.low = low
        self.high = high
        self.modulation = modulation
        # Frequencies in use are multiples of this
        self.step = step

    def isSsb(self) -> bool:
        return self.modulation in ("usb", "lsb")


# Amateur segments follow the US rules
SEGMENTS = [
    Segment(1843000, 2000000, "lsb"),
    Segment(3600000, 4000000, "lsb"),
    Segment(5330000, 5407000, "usb"),
    Segment(5450000, 5730000, "usb", 1000),
    Segment(6525000, 6765000, "usb", 1000),
    Segment(7125000, 7300000, "lsb"),
    Segment(8815000, 9040000, "usb", 1000),
    Segment(10005000, 10100000, "usb", 1000),
    Segment(11175000, 11400000, "usb", 1000),
    Segment(13200000, 13360000, "usb", 1000),
    Segment(14150000, 14350000, "usb"),
    Segment(18110000, 18168000, "usb"),
    Segment(21200000, 21450000, "usb"),
    Segment(24930000, 24990000, "usb"),
    Segment(26965000, 27405000, "am", 5000),
    Segment(28300000, 29000000, "usb"),
    Segment(29500000, 29700000, "nfm", 10000),
    Segment(118000000, 137000000, "am", 25000),
    Segment(144500000, 148000000, "nfm", 5000),
    Segment(151000000, 156000000, "nfm", 2500),
    Segment(156000000, 157500000, "nfm", 25000),
    Segment(159810000, 161565000, "nfm", 5000),
    Segment(222000000, 225000000, "nfm", 5000),
    Segment(225000000, 260000000, "am", 25000),
]


def segmentsWithin(low: int, high: int) -> list:
    """Parts of the segments that fit between given frequencies."""
    found = []
    for s in SEGMENTS:
        l, h = max(low, s.low), min(high, s.high)
        if h - l >= 10000:
            found.append(Segment(l, h, s.modulation, s.step))
    return found


class Signal(object):
    """Voice signal on a frequency. Times are in seconds, as given to update()."""

    def __init__(self, frequency: int, modulation: str, since: float):
        self.frequency = frequency
        self.modulation = modulation
        self.since = since
        self.lastActive = since
        self.active = False
        # Strength right now
        self.level = 0.0
        # Strength over the last seconds, and the times it was active in them
        self.history = []
        self.past = []


class Detector(metaclass=ABCMeta):
    # How far a level has to rise above the noise floor to count
    MARGIN = 4.0
    CEILING = 25.0

    def __init__(self, segment: Segment, firstCell: float, cellWidth: float, cells: int):
        self.segment = segment
        self.cells = cells
        self.width = cellWidth
        # Upper sideband voice starts at its frequency and goes up. Flip the
        # spectrum for the lower sideband, to have only one case to deal with.
        self.flipped = segment.modulation == "lsb"
        self.origin = -(firstCell + (cells - 1) * cellWidth) if self.flipped else firstCell
        self.floor = None
        self.average = array("d", bytes(8 * cells))
        self.rows = 0
        self.warmup = []
        self.signals = []
        self.candidates = {}

    # Cell of a frequency, on the flipped scale if there is one
    def _cell(self, frequency: float) -> int:
        return min(self.cells, max(0, round((frequency - self.origin) / self.width)))

    def _scaled(self, frequency: float) -> float:
        return -frequency if self.flipped else frequency

    def update(self, row, now: float) -> None:
        if self.flipped:
            row = row[::-1]

        # Start with a floor that is close to the real one
        if self.floor is None:
            self.warmup.append(row)
            if len(self.warmup) >= 2 * ROWS_PER_SEC:
                n = len(self.warmup) // 4
                self.floor = array("d", (sorted(levels)[n] for levels in zip(*self.warmup)))
                self.warmup = None
            return

        self.rows += 1
        up, down = self._floorSpeed()
        smooth = 1.0 / (self.AVERAGING * ROWS_PER_SEC)
        floor, average, margin, ceiling = self.floor, self.average, self.MARGIN, self.CEILING
        excess = [0.0] * self.cells
        for i, level in enumerate(row):
            f = floor[i]
            floor[i] = f + up if level > f else f - down
            e = level - f - margin
            if e > 0:
                excess[i] = e = e if e < ceiling else ceiling
                average[i] += (e - average[i]) * smooth
            else:
                average[i] -= average[i] * smooth

        for s in self.signals + list(self.candidates.values()):
            self._track(s, excess, now)
        if self.rows % ROWS_PER_SEC == 0 and self.rows >= 5 * ROWS_PER_SEC:
            self._search(now)

    # How much the floor goes up or down with each row, in dB
    @abstractmethod
    def _floorSpeed(self) -> tuple:
        pass

    # Strength of a signal on given frequency
    @abstractmethod
    def _level(self, values, f: float) -> float:
        pass

    # Frequencies with something on them, strongest first
    @abstractmethod
    def _peaks(self) -> list:
        pass

    @abstractmethod
    def _isVoice(self, s: Signal) -> bool:
        pass

    def _mean(self, values, low: float, high: float) -> float:
        a, b = self._cell(low), self._cell(high)
        return sum(values[a:b]) / (b - a) if b > a else 0.0

    # Follow the strength of a signal that is already known
    def _track(self, s: Signal, excess, now: float) -> None:
        level = self._level(excess, self._scaled(s.frequency))
        s.level = level
        s.active = level >= self.ACTIVE
        if s.active:
            s.lastActive = now
            s.past.append((now, level))
        while s.past and s.past[0][0] < now - 12:
            s.past.pop(0)
        # Coming on is not a syllable yet, so start from there
        if s.active or s.history:
            s.history.append(level)
        if len(s.history) > 8 * ROWS_PER_SEC:
            s.history.pop(0)

    def _search(self, now: float) -> None:
        found = self._peaks()
        known = [s.frequency for s in self.signals]
        candidates = {}
        for frequency in found:
            if any(abs(frequency - k) < self.SPACING for k in known):
                continue
            # Keep the history when the estimate moves a little
            old = next((c for f, c in self.candidates.items() if abs(f - frequency) < self.SPACING), None)
            if old is None:
                old = Signal(frequency, self.segment.modulation, now)
            old.frequency = frequency
            candidates[frequency] = old
            if len(old.history) >= self.PROOF * ROWS_PER_SEC and self._isVoice(old):
                del candidates[frequency]
                self.signals.append(old)
        self.candidates = candidates

    # Forget a signal, for example because it went silent
    def drop(self, s: Signal) -> None:
        self.signals.remove(s)


class SsbDetector(Detector):
    # Averaging time, in seconds
    AVERAGING = 5
    # Strength while someone talks
    ACTIVE = 1.8
    # Strength over time to look closer
    WORTHY = 0.45
    # Two voices can not be closer than this
    SPACING = 1800
    # Seconds of a signal to look at before deciding
    PROOF = 3

    # Follow the 25th percentile of the levels. Speech leaves gaps, so only
    # noise and steady signals can raise it. In a hurry at first.
    def _floorSpeed(self) -> tuple:
        speed = 1.0 if self.rows < 10 * ROWS_PER_SEC else 0.3 if self.rows < 60 * ROWS_PER_SEC else 0.12
        return 0.25 * speed, 0.75 * speed

    # Most of the energy of a voice is in its lowest kilohertz
    def _level(self, values, f: float) -> float:
        return (self._mean(values, f + 100, f + 1000) + self._mean(values, f + 100, f + 2600)) / 2

    def _peaks(self) -> list:
        sums = [0.0]
        for a in self.average:
            sums.append(sums[-1] + a)

        def mean(low, high):
            a, b = self._cell(low), self._cell(high)
            return (sums[b] - sums[a]) / (b - a) if b > a else 0.0

        # How much stronger it is above a frequency than right below it
        edges = []
        first = self.origin
        for i in range(self.cells):
            f = first + i * self.width
            above = mean(f, f + 2500)
            if above >= self.WORTHY:
                below = mean(f - 800, f)
                edges.append((above + mean(f, f + 600) - 3 * below, f))
        edges.sort(reverse=True)

        found, taken = [], []
        for score, f in edges:
            if score < self.WORTHY:
                break
            if any(abs(f - t) < 2400 for t in taken):
                continue
            taken.append(f)
            # Transmitters cut the audio below some 100-300 Hz
            carrier = round((f - 100) / self.segment.step) * self.segment.step
            frequency = -carrier if self.flipped else carrier
            if self.segment.low <= frequency <= self.segment.high:
                found.append(frequency)
        return found

    def _isVoice(self, s: Signal) -> bool:
        # Speech is wide and comes in syllables. Carriers and Morse code are
        # narrow, pictures and data are steady.
        f = self._scaled(s.frequency)
        parts = [self._mean(self.average, f + i * 250, f + i * 250 + 250) for i in range(11)]
        top = max(parts)
        wide = sum(1 for p in parts if p > 0.06 * top)
        mean = sum(s.history) / len(s.history)
        change = sum(abs(a - b) for a, b in zip(s.history, s.history[2:])) / (len(s.history) - 2)
        return wide >= 4 and mean >= 0.85 and change / mean >= 0.3


class ChannelDetector(Detector):
    """AM and FM signals, which have their energy around their frequency."""

    AVERAGING = 1
    ACTIVE = 5.0
    WORTHY = 5.0
    SPACING = 7000
    PROOF = 1

    # A transmission is steady, and may take minutes. Only what never goes off
    # is a part of the background.
    def _floorSpeed(self) -> tuple:
        return 0.004, 0.1

    def _level(self, values, f: float) -> float:
        half = 2000 if self.segment.modulation == "am" else 4000
        return self._mean(values, f - half, f + half)

    def _peaks(self) -> list:
        levels = []
        step = self.segment.step
        f = int(-(-self.segment.low // step) * step)
        while f <= self.segment.high:
            level = self._level(self.average, f)
            if level >= self.WORTHY:
                levels.append((level, f))
            f += step
        levels.sort(reverse=True)
        found = []
        for level, f in levels:
            if all(abs(f - other) >= self.SPACING for other in found):
                found.append(f)
        return found

    # A transmitter is on. If it carries a voice shows in the recording.
    def _isVoice(self, s: Signal) -> bool:
        return True


def createDetector(segment: Segment, firstCell: float, cellWidth: float, cells: int) -> Detector:
    cls = SsbDetector if segment.isSsb() else ChannelDetector
    return cls(segment, firstCell, cellWidth, cells)
