import json
from io import BytesIO
from unittest import TestCase
from unittest.mock import patch

from owrx.web import WebAgent
from owrx.web.receivers import Receivers
from owrx.web.repeaters import Repeaters

WEBSDR = {
    "url": "http://a.example:8901/", "lat": 1, "lon": 2, "desc": "A", "logourl": "", "qth": "JJ00", "users": "3",
    "bands": [{"c": "m40", "l": 7, "h": 7.2, "a": "Dipole"}],
}
KIWI = """
<!-- name=%s --><!-- x -->
<!-- name=%s -->
<!-- gps=(1.000000, 2.000000) -->
<!-- users=1 -->
<!-- users_max=4 -->
<!-- loc=Here -->
%s
<!-- antenna=Loop -->
<!-- sw_version=KiwiSDR_v1.7 -->
<!-- bands=0-30000000 -->
<a href='http://%s.example:8073' target='_blank'>x</a>
"""
REPEATER = {
    "Callsign": "W1ABC", "Lat": "1.5", "Long": "2.5", "Frequency": "146.94", "Operational Status": "On-air",
    "Last Update": "2026-01-01", "Notes": "",
}


def without(entry, key):
    return {k: v for k, v in entry.items() if k != key}


class DirectoriesTest(TestCase):
    def setUp(self):
        for patcher in [patch.object(WebAgent, "report"), patch.object(WebAgent, "_getCachedDatabaseFile", return_value="")]:
            patcher.start()
            self.addCleanup(patcher.stop)

    def testWebSdrEntries(self):
        good = dict(WEBSDR, url="http://b.example/")
        for bad in [without(WEBSDR, "users"), without(WEBSDR, "bands"), dict(WEBSDR, users="many"), None]:
            with self.subTest(bad=bad):
                receivers = Receivers("test.json")
                data = "// comment\n" + json.dumps([bad, good])
                with patch.object(receivers, "_download", return_value=data.encode()):
                    self.assertEqual(list(receivers.scrapeWebSDR()), ["b.example"])

    def testOpenWebRxEntries(self):
        def site(host, **values):
            receiver = {"url": "https://" + host, "type": "OpenWebRX", "version": "1.2", "label": "X", **values}
            return {"location": {"coordinates": [2, 1]}, "receivers": [receiver]}

        bad = site("a.example")
        del bad["receivers"][0]["label"]
        for entry in [bad, {"receivers": []}]:
            with self.subTest(entry=entry):
                receivers = Receivers("test.json")
                data = "  var receivers = %s;\n" % json.dumps([entry, site("b.example")])
                with patch.object(receivers, "_download", return_value=data.encode()):
                    self.assertEqual(list(receivers.scrapeOWRX()), ["b.example"])

    def testKiwiSdrEntries(self):
        data = KIWI % ("a", "a", "", "a") + KIWI % ("b", "b\xfc", "<!-- asl=100 -->", "b")
        receivers = Receivers("test.json")
        # Not valid UTF-8 either
        with patch.object(receivers, "_download", return_value=data.encode("latin-1")):
            self.assertEqual(list(receivers.scrapeKiwiSDR()), ["b.example:8073"])

    def testFailedSiteKeepsItsReceivers(self):
        receivers = Receivers("test.json")
        receivers.data = [
            {"id": "a", "source": "WebSDR"}, {"id": "b", "source": "KiwiSDR"},
            # From before the source was kept
            {"id": "c", "mode": "KiwiSDR"}, {"id": "f", "mode": "WebSDR"},
            {"id": "d", "comment": "old"},
        ]
        with patch.object(receivers, "scrapeOWRX", return_value={"d": {"id": "d", "comment": "new"}}), \
                patch.object(receivers, "scrapeKiwiSDR", return_value={}), \
                patch.object(receivers, "scrapeWebSDR", return_value={"e": {"id": "e"}}):
            result = {r["id"]: r for r in receivers._loadFromWeb()}
        self.assertEqual(set(result), {"b", "c", "d", "e"})
        self.assertEqual(result["d"]["comment"], "new")
        self.assertEqual(result["e"]["source"], "WebSDR")

    def testNoRepeatersNearby(self):
        with patch("owrx.web.repeaters.Config"), patch("owrx.web.CoreConfig"):
            repeaters = Repeaters("test.json")
        for data, expected in [(None, False), ([], True)]:
            with self.subTest(data=data), patch.object(repeaters, "_loadFromWeb", return_value=data), \
                    patch.object(repeaters, "saveData"), patch.object(repeaters, "lastDownloaded", return_value=0):
                self.assertEqual(repeaters.refresh(), expected)

    def testAllSitesFailed(self):
        receivers = Receivers("test.json")
        receivers.data = [{"id": "a"}]
        with patch.object(receivers, "_download", side_effect=OSError("offline")):
            self.assertIsNone(receivers._loadFromWeb())

    def testRepeaterBookEntries(self):
        with patch("owrx.web.repeaters.Config") as config:
            config.get.return_value.__getitem__.side_effect = {
                "bandplan_region": 2, "receiver_country": "US", "receiver_gps": {"lat": 1, "lon": 2},
                "repeaterbook_api_key": "", "receiver_admin": "",
            }.get
            repeaters = Repeaters("test.json")
            for bad in [without(REPEATER, "Notes"), dict(REPEATER, Lat="")]:
                with self.subTest(bad=bad):
                    data = json.dumps({"results": [bad, dict(REPEATER, Callsign="W1XYZ")]})
                    with patch.object(repeaters, "_download", return_value=data.encode()):
                        result = repeaters.loadFromRepeaterBook("{script}", 200)
                    self.assertEqual([r["name"] for r in result], ["W1XYZ"])


class WebAgentTest(TestCase):
    def setUp(self):
        patcher = patch.object(WebAgent, "_getCachedDatabaseFile", return_value="")
        patcher.start()
        self.addCleanup(patcher.stop)
        self.agent = WebAgent("test.json")
        self.agent.data = ["old"]

    def testDownload(self):
        with patch("urllib.request.urlopen", side_effect=lambda *a, **k: BytesIO(b"12345")) as urlopen:
            self.assertEqual(self.agent._download("http://x.example/"), b"12345")
            self.assertIsNotNone(urlopen.call_args[1]["timeout"])
            self.agent.MAX_BYTES = 4
            with self.assertRaises(ValueError):
                self.agent._download("http://x.example/")

    def testErrors(self):
        agent = self.agent
        with patch.object(agent, "lastDownloaded", return_value=0), patch("owrx.web.time") as time, \
                patch.object(agent, "saveData") as save, patch.object(agent, "_loadFromWeb") as load:
            time.time.return_value = 1e9
            for result in [None, []]:
                load.return_value = result
                self.assertFalse(agent.refresh())
            self.assertEqual(agent.getAll(), ["old"])
            save.assert_not_called()
            # Hourly at first, then once a day
            load.reset_mock()
            agent.errorCount = 0
            for hour in range(100, 153):
                time.monotonic.return_value = hour * 3600
                agent.refresh()
            self.assertEqual(load.call_count, 5 + 2)
            load.return_value = ["new"]
            time.monotonic.return_value = 200 * 3600
            self.assertTrue(agent.refresh())
            self.assertEqual(agent.getAll(), ["new"])
            self.assertEqual(agent.errorCount, 0)
