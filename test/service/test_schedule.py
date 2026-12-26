from datetime import date, datetime, timedelta
from owrx.config import Config
from owrx.property import PropertyLayer
from owrx.service.schedule import DaylightSchedule
from test.config import ConfigTestCase
from unittest.mock import patch


class DaylightScheduleTest(ConfigTestCase):
    def setAt(self, lat):
        Config.get()["receiver_gps"] = PropertyLayer(lat=lat, lon=0.0)

    def getHours(self, lat, day):
        self.setAt(lat)
        sunrise, sunset = DaylightSchedule({}).getSunTimes(day)
        return (sunset - sunrise) / timedelta(hours=1)

    def testDayLength(self):
        self.assertAlmostEqual(self.getHours(47.0, date(2025, 6, 21)), 15.6, delta=0.3)
        self.assertAlmostEqual(self.getHours(47.0, date(2025, 12, 21)), 8.4, delta=0.3)

    def testPolarDayAndNight(self):
        self.assertAlmostEqual(self.getHours(80.0, date(2025, 6, 21)), 24)
        self.assertAlmostEqual(self.getHours(80.0, date(2025, 12, 21)), 0)
        self.assertAlmostEqual(self.getHours(-80.0, date(2025, 12, 21)), 24)

    def testPolarEntries(self):
        self.setAt(80.0)
        for now, profile in [(datetime(2025, 6, 21, 9), "D"), (datetime(2025, 12, 21, 9), "N")]:
            with self.subTest(now=now), patch("owrx.service.schedule.datetime", wraps=datetime) as fake:
                fake.utcnow.return_value = now
                fake.combine = datetime.combine
                fake.min = datetime.min
                schedule = DaylightSchedule({"day": "D", "night": "N"})
                self.assertEqual(schedule.getCurrentEntry().getProfile(), profile)
