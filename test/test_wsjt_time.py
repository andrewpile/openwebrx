from datetime import datetime, timezone
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

from owrx.wsjt import WsprDecoder


def utc(*args):
    return datetime(*args, tzinfo=timezone.utc)


def parseAt(now, format, line):
    # The length of the format is that of the time as well
    profile = SimpleNamespace(getTimestampFormat=lambda: format)
    with patch("owrx.wsjt.datetime", wraps=datetime) as clock:
        clock.now.side_effect = lambda tz=None: now.astimezone(tz)
        return WsprDecoder(profile, None).parse_timestamp(line)


class WsjtTimeTest(TestCase):
    def testTimestamp(self):
        cases = [
            ("%H%M", "2358 -24", utc(2026, 6, 1, 0, 0, 5), utc(2026, 5, 31, 23, 58)),
            ("%H%M", "2358 -24", utc(2027, 1, 1, 0, 1), utc(2026, 12, 31, 23, 58)),
            ("%H%M", "0000 -24", utc(2026, 6, 1, 0, 2), utc(2026, 6, 1)),
            ("%H%M", "1200 -24", utc(2026, 6, 1, 12, 2), utc(2026, 6, 1, 12)),
            ("%H%M%S", "235945 -15", utc(2026, 6, 1, 0, 0, 1), utc(2026, 5, 31, 23, 59, 45)),
        ]
        for format, line, now, expected in cases:
            with self.subTest(line=line, now=now):
                remain, timestamp = parseAt(now, format, line)
                self.assertEqual(timestamp, expected.timestamp() * 1000)
                self.assertEqual(remain, line.split(" ", 1)[1])
