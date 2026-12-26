from threading import Event
from unittest import TestCase

from owrx.reporting.reporter import QueueWorker


class QueueWorkerTest(TestCase):
    def testFullQueueDoesNotBlock(self):
        worker = QueueWorker("test", 2, lambda item: None)
        with self.assertLogs("owrx.reporting.reporter", "WARNING"):
            self.assertEqual([worker.put(i) for i in range(4)], [True, True, False, False])

    def testGoesOnAfterFailure(self):
        done = []
        finished = Event()

        def work(item):
            if item == "bad":
                raise ValueError("bad item")
            done.append(item)
            if item == "last":
                finished.set()

        worker = QueueWorker("test", 10, work)
        with self.assertLogs("owrx.reporting.reporter", "ERROR"):
            worker.start()
            for item in ["first", "bad", "last"]:
                worker.put(item)
            self.assertTrue(finished.wait(5))
        worker.stop()
        worker.join(5)
        self.assertFalse(worker.is_alive())
        self.assertEqual(done, ["first", "last"])

    def testInterval(self):
        idle = Event()
        worker = QueueWorker("test", 10, lambda item: item is None and idle.set(), interval=0.01)
        worker.start()
        self.assertTrue(idle.wait(5))
        worker.stop()
