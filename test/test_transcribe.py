from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import MagicMock, patch
from urllib.error import HTTPError, URLError

from owrx.speech import postSound
from owrx.transcribe import WhisperTranscriber


class SpeechTest(TestCase):
    def testPostSound(self):
        with patch("urllib.request.urlopen") as urlopen:
            postSound("http://localhost/", "a.mp3", "audio/mpeg", b"\x00\r\nsound", {"temperature": "0"}, 5)
        request = urlopen.call_args[0][0]
        boundary = request.get_header("Content-type").split("boundary=")[1].encode()
        self.assertEqual(urlopen.call_args[1]["timeout"], 5)
        self.assertEqual(request.data.split(b"--" + boundary), [
            b"",
            b'\r\nContent-Disposition: form-data; name="temperature"\r\n\r\n0\r\n',
            b'\r\nContent-Disposition: form-data; name="file"; filename="a.mp3"\r\n'
            b"Content-Type: audio/mpeg\r\n\r\n\x00\r\nsound\r\n",
            b"--\r\n",
        ])


class WhisperTranscriberTest(TestCase):
    def testMessages(self):
        # Two seconds of sound
        sound = bytes(48000)
        failure = HTTPError("http://localhost/", 500, "", {}, MagicMock(read=lambda: b""))
        cases = [
            ("", None, "[no server for 2.00 sec]\n"),
            ("http://localhost/", URLError("gone"), "[no server for 2.00 sec]\n"),
            ("http://localhost/", TimeoutError(), "[failed for 2.00 sec]\n"),
            ("http://localhost/", failure, "[http error 500 for 2.00 sec]\n"),
            ("http://localhost/", [b"{}"], "[failed for 2.00 sec]\n"),
            ("http://localhost/", [b'{"text": "hello"}'], "hello"),
        ]
        for url, result, expected in cases:
            with self.subTest(url=url, result=result):
                with patch("owrx.transcribe.postSound", side_effect=result):
                    transcriber = SimpleNamespace(
                        sampleRate=12000, frequency=0, TIMEOUT=1, getWavHeader=lambda n: b"",
                    )
                    self.assertEqual(WhisperTranscriber.sendToWhisper(transcriber, sound, url), expected)
