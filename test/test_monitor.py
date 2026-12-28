from owrx.monitor import FileMonitor
from unittest import TestCase
import os
import tempfile
import time


class FileMonitorTest(TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = os.path.join(folder.name, "fifo")
        os.mkfifo(self.path)
        self.received = []
        self.monitor = FileMonitor(self.path)
        self.monitor.add_callback(self.received.append)

    def testStopsWithoutWriter(self):
        self.monitor.start()
        time.sleep(0.2)
        self.monitor.stop()
        self.assertFalse(self.monitor.is_alive())

    def testReadsFromSuccessiveWriters(self):
        self.monitor.start()
        for i in range(2):
            with open(self.path, "w") as f:
                f.write('{"n": %d}\n' % i)
            end = time.time() + 5
            while len(self.received) <= i and time.time() < end:
                time.sleep(0.05)
        self.monitor.stop()
        self.assertEqual(self.received, [{"n": 0}, {"n": 1}])
