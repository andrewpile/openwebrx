from abc import ABC, abstractmethod
from queue import Queue, Full, Empty
import threading
import logging

logger = logging.getLogger(__name__)

PoisonPill = object()


class Reporter(ABC):
    @abstractmethod
    def stop(self):
        pass

    @abstractmethod
    def spot(self, spot):
        pass


class FilteredReporter(Reporter):
    @abstractmethod
    def getSupportedModes(self):
        return []


class QueueWorker(threading.Thread):
    """
    Does slow work, such as uploading, one item at a time and without holding up the decoders.

    When an interval is given in seconds, the work is also called with None after nothing came in for that long.
    """

    def __init__(self, name: str, size: int, work, interval: float = None):
        self.queue = Queue(size)
        self.work = work
        self.interval = interval
        super().__init__(name=name, daemon=True)

    def put(self, item) -> bool:
        try:
            self.queue.put(item, block=False)
            return True
        except Full:
            logger.warning("%s: queue overflow, one item lost", self.name)
            return False

    def stop(self):
        # drop whatever is still waiting
        try:
            while True:
                self.queue.get(block=False)
        except Empty:
            pass
        self.queue.put(PoisonPill)

    def run(self):
        while True:
            try:
                item = self.queue.get(timeout=self.interval)
            except Empty:
                item = None
            if item is PoisonPill:
                break
            try:
                self.work(item)
            except Exception:
                logger.exception("%s failed", self.name)
