from unittest import SkipTest, TestCase
from unittest.mock import patch

try:
    from owrx.voice.transcriber import Transcriber
except AttributeError as e:
    raise SkipTest("needs the native libraries") from e


class VoiceTranscriberTest(TestCase):
    def testFailedRecordingWaitsForOthers(self):
        # Newest first
        recordings = [{"name": "c"}, {"name": "b", "transcript": [], "callsigns": []}, {"name": "a"}]
        with patch("owrx.voice.transcriber.VoiceLibrary") as library, patch("owrx.voice.transcriber.licenses"):
            library.getSharedInstance().list.return_value = recordings
            transcriber = Transcriber()
        for failures, expected in [({}, "c"), ({"c": 1}, "a"), ({"c": 1, "a": 1}, "c"), ({"c": 2, "a": 1}, "a")]:
            with self.subTest(failures=failures):
                transcriber.failures = failures
                self.assertEqual(transcriber._findWork()["name"], expected)
        recordings.clear()
        self.assertIsNone(transcriber._findWork())
