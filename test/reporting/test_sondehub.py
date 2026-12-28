from unittest import TestCase
from unittest.mock import MagicMock, patch

from owrx.property import PropertyLayer
from owrx.reporting.sondehub import SELF_SPOT_SECONDS, SondehubReporter, Worker

SPOT = {"mode": "SONDE", "data": {"type": "RS41", "id": "S123", "frame": 1}}


class SondehubReporterTest(TestCase):
    def setUp(self):
        self.config = PropertyLayer(
            sondehub_enabled=True, sondehub_callsign="K1ABC", receiver_gps={"lat": 1, "lon": 2}, receiver_asl=3
        )
        for target in ["Config", "Metrics", "Worker"]:
            patcher = patch("owrx.reporting.sondehub." + target)
            setattr(self, target, patcher.start())
            self.addCleanup(patcher.stop)
        self.Config.get.return_value = self.config
        self.reporter = SondehubReporter()

    def testCallsignChange(self):
        worker = self.reporter.worker
        self.config["sondehub_callsign"] = "K1XYZ"
        self.assertIs(self.reporter.worker, worker)
        worker.stop.assert_not_called()
        self.config["sondehub_callsign"] = "N0CALL"
        worker.stop.assert_called_once()
        self.assertIsNone(self.reporter.worker)
        self.config["sondehub_callsign"] = "K1ABC"
        self.assertIsNotNone(self.reporter.worker)

    def testReportsItselfOnceInAWhile(self):
        put = self.reporter.worker.put
        with patch("owrx.reporting.sondehub.time") as time:
            for now, expected in [(10, 1), (20, 1), (9 + SELF_SPOT_SECONDS, 1), (11 + SELF_SPOT_SECONDS, 2)]:
                with self.subTest(now=now):
                    time.monotonic.return_value = now
                    self.reporter.spot(SPOT)
                    self.assertEqual(sum("mobile" in c.args[0] for c in put.call_args_list), expected)
            self.config["sondehub_callsign"] = "K1XYZ"
            self.reporter.spot(SPOT)
            self.assertEqual(put.call_args.args[0]["uploader_callsign"], "K1XYZ")
            self.assertIn("mobile", put.call_args.args[0])


class SondehubWorkerTest(TestCase):
    def testLastSpotsAreSent(self):
        with patch("owrx.reporting.sondehub.time") as time:
            time.monotonic.return_value = 0
            worker = Worker(MagicMock(), MagicMock(), MagicMock(), MagicMock())
            with patch.object(worker, "uploadBatch") as upload:
                worker.process({"type": "RS41", "serial": "S123", "frame": 1})
                worker.process({"type": "RS41", "serial": "S123", "frame": 1})
                worker.process(None)
                upload.assert_not_called()
                time.monotonic.return_value = 16
                upload.side_effect = lambda batch, _: self.assertEqual(len(batch), 1)
                worker.process(None)
                worker.process(None)
                upload.assert_called_once()
