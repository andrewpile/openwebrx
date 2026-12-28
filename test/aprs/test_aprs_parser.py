from datetime import datetime, timezone
from unittest import TestCase
from unittest.mock import patch

from owrx.aprs import AprsParser, WeatherParser


def frame(data, destination="APRS"):
    return {"source": "N0CALL", "destination": destination, "path": [], "data": data.encode("utf-8")}


class AprsPositionTest(TestCase):
    def testValidPositions(self):
        cases = [
            ("!4903.50N/07201.75W-hi", 49.0583, -72.0292),
            ("!4903.50S/07201.75E-hi", -49.0583, 72.0292),
            ("!9000.00N/18000.00W-hi", 90, -180),
            # compressed, example of the specification
            ("!/5L!!<*e7>7P[", 49.5, -72.75),
            (")AID #2!4903.50N/07201.75WA", 49.0583, -72.0292),
            (";LEADER   *092345z4903.50N/07201.75W>", 49.0583, -72.0292),
        ]
        for data, lat, lon in cases:
            with self.subTest(data=data):
                parsed = AprsParser().parseAprsData(frame(data))
                self.assertAlmostEqual(parsed["lat"], lat, 3)
                self.assertAlmostEqual(parsed["lon"], lon, 3)

    def testImpossiblePositions(self):
        cases = [
            "!49  nanN/07201.75W-hi",
            "!491e999N/07201.75W-hi",
            "!4903.50N/072  infW-hi",
            "!9100.00N/07201.75W-hi",
            "!4903.50N/18100.00W-hi",
            "!/~~~~<*e7>7P[",
            ")AID #2!9903.50N/07201.75WA",
        ]
        for data in cases:
            with self.subTest(data=data):
                with self.assertRaises(ValueError):
                    AprsParser().parseAprsData(frame(data))

    def testMicE(self):
        parsed = AprsParser().parseAprsData(frame("`(_fn\"Oj/", "S32U6T"))
        self.assertAlmostEqual(parsed["lat"], 33.4273, 3)
        self.assertAlmostEqual(parsed["lon"], -12.1290, 3)
        with self.assertRaises(ValueError):
            AprsParser().parseAprsData(frame("`(_fn\"Oj/", "ZZ2U6T"))

    def testThirdParty(self):
        data = "}n1abc>APU25N,TCPIP*,N0GATE*:!4903.50N/07201.75W-hi"
        forwarded = AprsParser().parseAprsData(frame(data))["forwarded"]
        self.assertEqual(forwarded["source"], "N1ABC")
        self.assertEqual(forwarded["destination"], "APU25N")
        self.assertEqual(forwarded["path"], ["TCPIP*", "N0GATE*"])
        self.assertAlmostEqual(forwarded["lat"], 49.0583, 3)


class AprsTimeTest(TestCase):
    def parseAt(self, data, now):
        with patch("owrx.aprs.datetime", wraps=datetime) as clock:
            clock.now.side_effect = lambda tz=None: now.astimezone(tz)
            return AprsParser().parseAprsData(frame(data))

    def testClosestTime(self):
        def utc(*args):
            return datetime(*args, tzinfo=timezone.utc)

        cases = [
            ("092345z", utc(2026, 5, 10), utc(2026, 5, 9, 23, 45)),
            ("312358z", utc(2026, 6, 1, 0, 1), utc(2026, 5, 31, 23, 58)),
            ("312358z", utc(2027, 1, 1, 0, 1), utc(2026, 12, 31, 23, 58)),
            ("010001z", utc(2026, 12, 31, 23, 59), utc(2027, 1, 1, 0, 1)),
            ("290100z", utc(2028, 3, 1), utc(2028, 2, 29, 1)),
            ("092345/", datetime(2026, 5, 10).astimezone(), datetime(2026, 5, 9, 23, 45).astimezone()),
            ("235958h", utc(2026, 6, 1, 0, 0, 2), utc(2026, 5, 31, 23, 59, 58)),
            ("000001h", utc(2026, 5, 31, 23, 59, 59), utc(2026, 6, 1, 0, 0, 1)),
        ]
        for raw, now, expected in cases:
            with self.subTest(raw=raw, now=now):
                parsed = self.parseAt("@" + raw + "4903.50N/07201.75W>", now)
                self.assertEqual(parsed["timestamp"], expected.timestamp() * 1000)

    def testInvalidTimeKeepsPosition(self):
        for raw in ["000000z", "320000z", "012560z", "250000h", "......z", "092345x"]:
            for data in ["@" + raw, ";LEADER   *" + raw]:
                with self.subTest(data=data):
                    parsed = self.parseAt(data + "4903.50N/07201.75W>", datetime(2026, 5, 10, tzinfo=timezone.utc))
                    self.assertNotIn("timestamp", parsed)
                    self.assertAlmostEqual(parsed["lat"], 49.0583, 3)

    def testStatus(self):
        now = datetime(2026, 5, 10, tzinfo=timezone.utc)
        for raw, comment, hasTime in [
            (">092345zNet Control", "Net Control", True),
            (">Hi", "Hi", False),
            (">On the zoo", "On the zoo", False),
            (">Pizza zone", "Pizza zone", False),
        ]:
            with self.subTest(raw=raw):
                parsed = self.parseAt(raw, now)
                self.assertEqual(parsed["comment"], comment)
                self.assertEqual("timestamp" in parsed, hasTime)


class AprsWeatherTest(TestCase):
    def testWeather(self):
        mph = 1.609344
        cases = [
            # without position, wind comes first
            ("c220s004g005t077r000p000P000h50b09900", {
                "wind": {"direction": 220, "speed": 4 * mph, "gust": 5 * mph}, "temperature": 25,
                "rain": {"hour": 0, "day": 0, "sincemidnight": 0}, "humidity": 50, "barometricpressure": 990,
            }),
            ("c220s004g005t077s003", {
                "wind": {"direction": 220, "speed": 4 * mph, "gust": 5 * mph}, "temperature": 25, "snowfall": 7.62,
            }),
            ("c...s...g...t077", {"temperature": 25}),
            ("g005t032s010", {"wind": {"gust": 5 * mph}, "temperature": 0, "snowfall": 25.4}),
        ]
        for data, expected in cases:
            with self.subTest(data=data):
                self.assertEqual(WeatherParser(data + "#").getWeather(), expected)

    def testSnowDoesNotReplaceWind(self):
        weather = AprsParser().parseAprsData(frame("!4903.50N/07201.75W_220/004g005t032s002#"))["weather"]
        self.assertAlmostEqual(weather["wind"]["speed"], 4 * 1.609344)
        self.assertAlmostEqual(weather["snowfall"], 5.08)
