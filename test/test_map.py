from unittest import TestCase
from unittest.mock import patch

from owrx.map import LatLngLocation, LocatorLocation, Map, isValidPosition

CONFIG = {
    "map_position_retention_time": 3600, "map_ignore_indirect_reports": False, "map_prefer_recent_reports": True
}


class MapTest(TestCase):
    def testIsValidPosition(self):
        cases = [
            (0, 0, True), (90, 180, True), (-90, -180, True), ("51.5", "0.1", True),
            (90.1, 0, False), (0, -180.1, False), (float("nan"), 0, False), (0, float("nan"), False),
            (float("inf"), 0, False), (0, float("-inf"), False), (None, 0, False), ("north", 0, False),
        ]
        for lat, lon, valid in cases:
            with self.subTest(lat=lat, lon=lon):
                self.assertEqual(isValidPosition(lat, lon), valid)

    def testImpossiblePositionIsIgnored(self):
        with patch("threading.Thread"), patch("owrx.map.Config") as config:
            config.get.return_value = CONFIG
            map = Map()
            map.updateLocation("GOOD", LatLngLocation(1, 2), "APRS")
            map.updateLocation("GOOD", LatLngLocation(float("nan"), 2), "APRS")
            map.updateLocation("BAD", LatLngLocation(float("inf"), 2), "APRS")
            map.updateLocation("GRID", LocatorLocation("JO31"), "FT8")
        self.assertEqual(set(map.positions), {"GOOD", "GRID"})
        self.assertEqual(map.positions["GOOD"]["location"].lat, 1)
