import json
from io import BytesIO
from unittest import TestCase
from unittest.mock import MagicMock, patch
from urllib.error import HTTPError, URLError

from owrx.meta import DStarEnricher, RadioIDCache, RadioIDEnricher

USER = {"radio_id": 1, "callsign": "K1ABC"}


def answer(content):
    return lambda *args, **kwargs: BytesIO(content)


def httpError(code):
    return HTTPError("https://example.com", code, "", {}, None)


class RadioIdTest(TestCase):
    def setUp(self):
        self.cache = RadioIDCache()
        self.threads = []
        for patcher in [
            patch.object(RadioIDCache, "getSharedInstance", return_value=self.cache),
            patch("owrx.meta.Config"),
            patch("owrx.meta.threading.Thread", side_effect=self.makeThread),
            patch("owrx.meta.time.monotonic", side_effect=lambda: self.now),
        ]:
            patcher.start()
            self.addCleanup(patcher.stop)
        self.now = 1000
        self.enricher = RadioIDEnricher("dmr", None)

    def makeThread(self, target, args, daemon):
        self.threads.append(lambda: target(*args))
        return MagicMock()

    def testLookup(self):
        cases = [
            (answer(json.dumps({"count": 1, "results": [USER]}).encode()), USER, 86400),
            (answer(b'{"count": 0, "results": []}'), None, 86400),
            (httpError(404), None, 86400),
            # tries again soon
            (httpError(503), None, 300),
            (URLError("offline"), None, 300),
            (TimeoutError(), None, 300),
            (answer(b"<html>"), None, 300),
        ]
        for result, expected, seconds in cases:
            with self.subTest(result=result):
                self.threads.clear()
                self.now += 100000
                callback = MagicMock()
                with patch("owrx.meta.request.urlopen", side_effect=result):
                    self.enricher.enrich({"source": "1"}, callback)
                    self.threads.pop()()
                callback.assert_called_once()
                self.assertEqual(callback.call_args[0][0].get("additional"), expected)
                self.assertEqual(self.enricher.callbacks, {})
                # No other lookup until it is time
                self.now += seconds - 1
                meta = self.enricher.enrich({"source": "1"}, callback)
                self.assertEqual(meta.get("additional"), expected)
                self.assertEqual(self.threads, [])
                self.now += 2
                self.enricher.enrich({"source": "1"}, callback)
                self.assertEqual(len(self.threads), 1)
                with patch("owrx.meta.request.urlopen", side_effect=URLError("offline")):
                    self.threads.pop()()

    def testOneLookupForMany(self):
        callbacks = [MagicMock() for _ in range(3)]
        for callback in callbacks:
            self.enricher.enrich({"source": "1"}, callback)
        self.assertEqual(len(self.threads), 1)
        with patch("owrx.meta.request.urlopen", side_effect=URLError("offline")):
            self.threads.pop()()
        self.assertEqual([c.call_count for c in callbacks], [0, 0, 1])

    def testLimits(self):
        for id in range(20):
            self.enricher.enrich({"source": id}, MagicMock())
        self.assertEqual(len(self.threads), RadioIDEnricher.MAX_LOOKUPS)
        with patch.object(RadioIDCache, "MAX_ENTRIES", 3):
            for id in [1, 2, 3, 1, 4]:
                self.cache.put("dmr", id, id)
        self.assertEqual([self.cache.get("dmr", id) for id in range(1, 5)], [1, None, 3, 4])


class DprsTest(TestCase):
    def testPositionReachesMap(self):
        parser = MagicMock()
        with patch("owrx.meta.Map") as map:
            meta = {"ourcall": "K1ABC", "dprs": "K1ABC>API51,DSTAR*:!4903.50N/07201.75W>hi"}
            meta = DStarEnricher(parser).enrich(meta, None)
        self.assertAlmostEqual(meta["lat"], 49.0583, 3)
        self.assertAlmostEqual(meta["lon"], -72.0292, 3)
        key, location, mode, _ = map.getSharedInstance().updateLocation.call_args[0]
        self.assertEqual((key, mode), ("K1ABC", "DPRS"))
        self.assertAlmostEqual(location.lat, 49.0583, 3)

    def testBadPosition(self):
        with patch("owrx.meta.Map") as map:
            meta = {"ourcall": "K1ABC", "dprs": "K1ABC>API51,DSTAR*:!49  nanN/07201.75W>hi"}
            self.assertNotIn("lat", DStarEnricher(MagicMock()).enrich(meta, None))
            map.getSharedInstance().updateLocation.assert_not_called()
