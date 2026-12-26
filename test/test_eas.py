from datetime import datetime, timezone
from unittest import TestCase
from unittest.mock import patch

from owrx.dsame3.dsame import same_decode_string


def utc(*args):
    return datetime(*args, tzinfo=timezone.utc)


def decode(message, now=utc(2026, 3, 18, 18)):
    with patch("owrx.dsame3.dsame.datetime", wraps=datetime) as clock:
        clock.now.side_effect = lambda tz=None: now.astimezone(tz)
        return same_decode_string(message)


class EasTest(TestCase):
    def testAlert(self):
        alerts = decode("EAS: ZCZC-WXR-TOR-029095-029037+0045-0771800-KEAX/NWS-")
        self.assertEqual(len(alerts), 1)
        message = alerts[0].pop("msg")
        self.assertEqual(alerts[0], {
            "originator": "WXR", "event": "TOR", "country": "US", "areas": ["029037", "029095"],
            "start_time": utc(2026, 3, 18, 18), "duration": 2700, "end_time": utc(2026, 3, 18, 18, 45),
            "station": "KEAX/NWS",
        })
        self.assertIn("The National Weather Service in", message)
        self.assertIn("issued a Tornado Warning valid until", message)
        self.assertIn("counties in Missouri: Cass, Jackson.", message)

    def testCountry(self):
        cases = [
            # known to both the US and Canada
            ("075131", "KCHS/NWS", "US", "Alligator River"),
            ("058510", "PAFC/NWS", "US", "Eastern US Arctic Offshore"),
            ("074100", "KXYZ/NWS", "US", "Howland Island"),
            ("075131", "EC/GC/CA", "CA", "County of St. Paul near Ashmont"),
            # known to one of them
            ("029095", "KEAX/NWS", "US", "Jackson"),
            ("029095", "EC/GC/CA", "US", "Jackson"),
            ("043110", "EC/GC/CA", "CA", "Ontario"),
            ("000000", "KEAX/NWS", "US", "ALL"),
        ]
        for code, station, country, text in cases:
            with self.subTest(code=code, station=station):
                alert, = decode("ZCZC-WXR-SVR-%s+0030-0771800-%s-" % (code, station))
                self.assertEqual(alert["country"], country)
                self.assertIn(text, alert["msg"])

    def testUnknownCodes(self):
        cases = [
            ("XXX", "TOR", "029095", "Unknown originator XXX in"),
            ("WXR", "XYW", "029095", "issued a Unknown Warning"),
            ("WXR", "XYZ", "029095", "issued a Unknown XYZ"),
            ("WXR", "TOR", "099999", "099999"),
        ]
        for originator, event, area, text in cases:
            with self.subTest(originator=originator, event=event, area=area):
                alert, = decode("ZCZC-%s-%s-%s+0030-0771800-KEAX/NWS-" % (originator, event, area))
                self.assertEqual(alert["areas"], [area])
                self.assertIn(text, alert["msg"])

    def testStart(self):
        cases = [
            ("0651200", utc(2028, 3, 5, 13), utc(2028, 3, 5, 12)),
            ("3661200", utc(2028, 12, 31, 13), utc(2028, 12, 31, 12)),
            ("3652350", utc(2027, 1, 1, 0, 5), utc(2026, 12, 31, 23, 50)),
            ("0010005", utc(2026, 12, 31, 23, 58), utc(2027, 1, 1, 0, 5)),
        ]
        for time, now, expected in cases:
            with self.subTest(time=time, now=now):
                alert, = decode("ZCZC-WXR-TOR-029095+0030-%s-KEAX/NWS-" % time, now)
                self.assertEqual(alert["start_time"], expected)

    def testDuration(self):
        for time, seconds in [("0015", 900), ("0130", 5400), ("2400", 86400), ("4800", 172800), ("9930", 358200)]:
            with self.subTest(time=time):
                alert, = decode("ZCZC-WXR-TOR-029095+%s-0771800-KEAX/NWS-" % time)
                self.assertEqual(alert["duration"], seconds)
                self.assertEqual((alert["end_time"] - alert["start_time"]).total_seconds(), seconds)

    def testMalformed(self):
        for message in ["", "EAS: NNNN", "ZCZC-WXR", "ZCZC-WXR-TOR-029095+0030-ABC1800-KEAX/NWS-", "ZCZC-WXR-TOR+0030-"]:
            with self.subTest(message=message):
                self.assertEqual(decode(message), [])
