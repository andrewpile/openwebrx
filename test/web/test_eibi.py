from datetime import datetime, timezone
from unittest import TestCase
from unittest.mock import patch

from owrx.web.eibi import EIBI

DAILY = "1234567"


class EibiTest(TestCase):
    def testMinutesLeft(self):
        # 1 June 2026 is a Monday
        def june(day, hour, minute):
            return datetime(2026, 6, day, hour, minute, tzinfo=timezone.utc)

        cases = [
            # times, days, dates, now, hours, minutes left
            (1000, 1100, DAILY, 0, 0, june(1, 10, 30), 0, 30),
            (1000, 1100, DAILY, 0, 0, june(1, 10, 0), 0, 60),
            (1000, 1100, DAILY, 0, 0, june(1, 11, 0), 0, None),
            (1000, 1100, DAILY, 0, 0, june(1, 9, 30), 0, None),
            (1000, 1100, DAILY, 0, 0, june(1, 9, 30), 1, 90),
            (0, 2400, DAILY, 0, 0, june(1, 23, 30), 0, 30),
            # across midnight
            (2300, 200, DAILY, 0, 0, june(1, 23, 30), 0, 150),
            (2300, 200, DAILY, 0, 0, june(2, 0, 30), 0, 90),
            (2300, 200, DAILY, 0, 0, june(2, 2, 0), 0, None),
            (2300, 200, DAILY, 0, 0, june(2, 12, 0), 0, None),
            # the day is that of the start
            (2300, 200, "1......", 0, 0, june(2, 0, 30), 0, 90),
            (2300, 200, ".2.....", 0, 0, june(2, 0, 30), 0, None),
            (2300, 200, "......7", 0, 0, june(1, 0, 30), 0, 90),
            (2300, 200, DAILY, 0, 20260601, june(2, 0, 30), 0, 90),
            (2300, 200, DAILY, 20260602, 0, june(2, 0, 30), 0, None),
            (1000, 1100, DAILY, 20260601, 20260601, june(1, 10, 30), 0, 30),
            (1000, 1100, DAILY, 20260602, 0, june(1, 10, 30), 0, None),
            # starts soon, tomorrow
            (0, 100, ".2.....", 0, 0, june(1, 23, 30), 1, 90),
            (0, 100, "1......", 0, 0, june(1, 23, 30), 1, None),
        ]
        for time1, time2, days, date1, date2, now, hours, expected in cases:
            with self.subTest(time1=time1, time2=time2, days=days, date1=date1, date2=date2, now=now, hours=hours):
                entry = {"time1": time1, "time2": time2, "days": days, "date1": date1, "date2": date2}
                self.assertEqual(EIBI.minutesLeft(entry, now, hours), expected)

    def testLoad(self):
        lines = "\r\n".join([
            "kHz:75;Time(UTC):93;Days:59;ITU:49;Station:201;Lng:49;Target:62;Remarks:135;P:35;Start:60;Stop:60;",
            "6070;2300-0200;Mo-Fr;D;Radio Süd;D;Eu;;1;;",
            "1.2.3;2300-0200;;D;Broken;D;Eu;;1;;",
        ]).encode("cp1252")
        with patch.object(EIBI, "_getCachedDatabaseFile", return_value=""), patch.object(EIBI, "report"):
            eibi = EIBI("test.json")
            with patch.object(eibi, "_download", return_value=lines):
                entry, = eibi.loadFromWeb("{0}")
            self.assertEqual(entry["name"], "Radio Süd")
            self.assertEqual((entry["freq"], entry["time1"], entry["time2"]), (6070000, 2300, 200))
            self.assertEqual(entry["days"], "12345..")
