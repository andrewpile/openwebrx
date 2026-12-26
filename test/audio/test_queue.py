from owrx.audio.queue import QueueJob
from subprocess import TimeoutExpired
from test.config import ConfigTestCase
from unittest.mock import Mock
import time


class QueueJobTest(ConfigTestCase):
    def run_job(self, command, timeout=10):
        profile = Mock()
        profile.decoder_commandline.return_value = ["sh", "-c", command]
        profile.getInterval.return_value = 15
        self.writer = Mock()
        job = QueueJob(profile, 14074000, self.writer, "test.wav")
        self.assertEqual(job.getTimeout(), 600)
        job.getTimeout = lambda: timeout
        job.run()

    def testLines(self):
        self.run_job(r"printf 'one\ntwo\rthree\n'")
        self.assertEqual(self.writer.sendResult.call_args[0][0].lines, [b"one\n", b"two\rthree\n"])

    def testFailureStillDelivers(self):
        with self.assertRaises(RuntimeError):
            self.run_job("echo one; exit 3")
        self.assertEqual(self.writer.sendResult.call_args[0][0].lines, [b"one\n"])

    def testHangingDecoderIsKilled(self):
        begin = time.time()
        with self.assertRaises(TimeoutExpired):
            self.run_job("exec sleep 20", 0.5)
        self.assertLess(time.time() - begin, 5)
