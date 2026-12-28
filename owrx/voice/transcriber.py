"""
Writes down what was said in the recorded conversations, and who said it.

The work is done by a speech to text server, see docker/speech. It takes any
server that answers like the ones of OpenAI and whisper.cpp do.
"""

from owrx.bands import Bandplan
from owrx.config import Config
from owrx.speech import postSound
from owrx.voice import licenses
from owrx.voice.callsigns import findCallsigns
from owrx.voice.library import VoiceLibrary
from owrx.voice.stations import Stations

import json
import subprocess
import sys
import threading
import time
import urllib.error

import logging

logger = logging.getLogger(__name__)


class Transcriber(threading.Thread):
    # Seconds until looking for new recordings, or trying again
    INTERVAL = 5
    RETRY = 60
    # Long recordings take minutes
    TIMEOUT = 1800
    # Days until downloading the licenses again
    LICENSE_AGE = 30
    # Words per second. With less than that, it is not English or too faint,
    # and the few words are wrong.
    WORTHY = 0.35

    def __init__(self):
        self.library = VoiceLibrary.getSharedInstance()
        self.licenses = licenses.Licenses(self.library.getPath("licenses.db"))
        self.nextDownload = 0
        self.failures = {}
        self.stopped = threading.Event()
        super().__init__(name="voice-transcriber", daemon=True)

    def stop(self) -> None:
        self.stopped.set()

    def run(self) -> None:
        try:
            for r in self.library.list():
                if "callsigns" in r:
                    Stations.getSharedInstance().add(r)
        except Exception:
            logger.exception("Error noting down stations")
        wait = 0
        while not self.stopped.wait(wait):
            wait = self.INTERVAL
            try:
                url = Config.get()["speech_url"]
                if not url:
                    continue
                self._updateLicenses()
                recording = self._findWork()
                if recording is not None:
                    name = recording["name"]
                    self.failures[name] = self.failures.get(name, 0) + 1
                    self._work(recording, url)
                    del self.failures[name]
                    wait = 0
            except (OSError, ValueError) as e:
                logger.warning("Can not transcribe, trying again later: %s", e)
                wait = self.RETRY
            except Exception:
                logger.exception("Error transcribing")
                wait = self.RETRY

    # Newest first, as that is what people look at. One that fails has to
    # wait for all others, as it may well fail again.
    def _findWork(self):
        licensed = self.licenses.getAge() is not None
        work = [r for r in self.library.list() if "transcript" not in r or (licensed and "callsigns" not in r)]
        return min(work, key=lambda r: self.failures.get(r["name"], 0), default=None)

    def _work(self, recording: dict, url: str) -> None:
        name = recording["name"]
        transcript = recording.get("transcript")
        if transcript is None:
            transcript = self._transcribe(name, url)
            words = sum(len(s["text"].split()) for s in transcript)
            if words < self.WORTHY * recording["duration"]:
                transcript = []
            self.library.update(name, {"transcript": transcript})
        if self.licenses.getAge() is not None:
            # Call signs may go on after a pause
            text = " ".join(s["text"] for s in transcript)
            callsigns = findCallsigns(text, self.licenses) if self._isAmateur(recording["frequency"]) else []
            Stations.getSharedInstance().add(dict(recording, callsigns=callsigns))
            self.library.update(name, {"callsigns": callsigns})

    # Elsewhere, what sounds like a call sign is a flight or a police car
    def _isAmateur(self, frequency: int) -> bool:
        return any("hamradio" in b.getTags() for b in Bandplan.getSharedInstance().findBands(frequency))

    def _transcribe(self, name: str, url: str) -> list:
        try:
            with open(self.library.getPath(name + ".mp3"), "rb") as file:
                sound = file.read()
        except FileNotFoundError:
            # Deleted to make room
            return []
        fields = {"response_format": "verbose_json", "temperature": "0"}
        try:
            result = json.loads(postSound(url, name + ".mp3", "audio/mpeg", sound, fields, self.TIMEOUT))
        except urllib.error.HTTPError as e:
            if e.code != 400:
                raise
            logger.warning("Can not transcribe recording '%s': %s", name, e.read(200))
            return []
        segments = result.get("segments") or [{"start": 0, "text": result.get("text", "")}]
        return [
            {"start": round(s["start"], 1), "text": s["text"].strip()} for s in segments if s["text"].strip()
        ]

    # In a process of its own, as reading the list takes a while and would
    # hold up the radio
    def _updateLicenses(self) -> None:
        age = self.licenses.getAge()
        if (age is not None and age < self.LICENSE_AGE * 86400) or time.monotonic() < self.nextDownload:
            return
        self.nextDownload = time.monotonic() + 6 * 3600
        logger.info("Downloading the list of amateur radio licenses")
        result = subprocess.run(
            ["nice", "-n", "19", sys.executable, licenses.__file__, self.licenses.path],
            capture_output=True, text=True, timeout=1800
        )
        if result.returncode:
            logger.warning("Can not get the licenses: %s", result.stderr.strip().split("\n")[-1])
        else:
            logger.info("Got %s", result.stdout.strip())
