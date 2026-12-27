from owrx.bands import Bandplan
from owrx.bookmarks import Bookmarks
from owrx.config import Config
from owrx.controllers.assets import GzipMixin
from owrx.controllers.template import WebpageController
from owrx.pictures import PictureLibrary
from owrx.sdr import SdrService
from owrx.storage import Storage
from owrx.voice import Listener, VoiceService
from owrx.voice.library import VoiceLibrary
from owrx.voice.stations import Stations

import json
import os
import re


# Civil and military air traffic
AIRBAND = ((118000000, 137000000), (225000000, 260000000))


def getBandName(frequency: int) -> str:
    band = Bandplan.getSharedInstance().findBand(frequency)
    return band.getName() if band else ""


def isAir(recording: dict) -> bool:
    return any(low <= recording["frequency"] <= high for low, high in AIRBAND)


class RecordingsController(GzipMixin, WebpageController):
    PAGE = 200
    # Characters of the transcript to show in the list
    SNIPPET = 160

    def indexAction(self):
        self.serve_template("recordings.html", **self.template_variables())

    # Newest recordings, or the ones from before the given time, and only those
    # with the given words or call sign. Air traffic has a list of its own.
    def listAction(self):
        air = self.request.query.get("section") == ["air"]
        library = VoiceLibrary.getSharedInstance()
        recordings = [self._addChannel(r) for r in library.list() if isAir(r) == air]
        if "q" in self.request.query:
            words = self.request.query["q"][0].lower().split()
            recordings = [r for r in recordings if self._contains(r, words)]
        total = len(recordings)
        if "before" in self.request.query:
            before = int(self.request.query["before"][0])
            recordings = [r for r in recordings if r["started"] < before]
        content = {
            "active": [self._addBand(self._addChannel(r)) for r in VoiceService.getActive() if isAir(r) == air],
            "recordings": [self._addBand(self._shorten(r)) for r in recordings[:self.PAGE]],
            "more": len(recordings) > self.PAGE,
            "total": total,
            "tunable": self._getTunable(),
            "transcribing": bool(Config.get()["speech_url"]),
        }
        self.send_response(json.dumps(content), content_type="application/json", headers={"Cache-Control": "no-store"})

    def _contains(self, recording: dict, words: list) -> bool:
        text = " ".join(
            [s["text"] for s in recording.get("transcript", [])]
            + [c["callsign"] for c in recording.get("callsigns", [])]
            + [recording.get("channel", "")]
        ).lower()
        return all(w in text for w in words)

    # The list gets asked for all the time, and transcripts are long
    def _shorten(self, recording: dict) -> dict:
        short = {k: v for k, v in recording.items() if k != "transcript"}
        if "transcript" in recording:
            text = " ".join(s["text"] for s in recording["transcript"])
            short["snippet"] = text[:self.SNIPPET]
        return short

    # Who the frequency belongs to, going by the bookmarks
    def _addChannel(self, recording: dict) -> dict:
        if isAir(recording):
            for b in Bookmarks.getSharedInstance().getBookmarks((recording["frequency"], recording["frequency"])):
                return dict(recording, channel=b.getName(), users=b.getDescription())
        return recording

    def _addBand(self, recording: dict) -> dict:
        return dict(recording, band=getBandName(recording["frequency"]))

    # Frequencies that can be listened to without switching the band
    def _getTunable(self) -> list:
        ranges = []
        for _, source in SdrService.getActiveSources().items():
            props = source.getProps()
            if source.isAvailable():
                half = props["samp_rate"] * Listener.USABLE / 2
                ranges.append([props["center_freq"] - half, props["center_freq"] + half])
        return ranges


# Conversations going on right now, for the scanner
class TalkingController(WebpageController):
    def indexAction(self):
        self.send_response(
            json.dumps(VoiceService.getActive()), content_type="application/json", headers={"Cache-Control": "no-store"}
        )


class PicturesController(GzipMixin, WebpageController):
    def indexAction(self):
        content = {"pictures": PictureLibrary.getSharedInstance().list()}
        self.send_response(json.dumps(content), content_type="application/json", headers={"Cache-Control": "no-store"})


class StationsController(GzipMixin, WebpageController):
    def indexAction(self):
        library = VoiceLibrary.getSharedInstance()
        stations = Stations.getSharedInstance().list()
        for station in stations:
            for h in station["heard"]:
                h["band"] = getBandName(h["frequency"])
                if h["modulation"] == "sstv":
                    h["recorded"] = os.path.exists(Storage.getFilePath(h["name"]))
                else:
                    h["recorded"] = library.get(h["name"]) is not None
        config = Config.get()
        content = {
            "stations": stations,
            "receiver": {k: config["receiver_gps"][k] for k in ("lat", "lon")},
            "lookup": config["callsign_url"],
        }
        self.send_response(json.dumps(content), content_type="application/json", headers={"Cache-Control": "no-store"})


class TranscriptController(WebpageController):
    def indexAction(self):
        recording = VoiceLibrary.getSharedInstance().get(self.request.matches.group(1))
        if recording is None:
            self.send_response("recording not found", code=404)
            return
        content = {
            "transcript": recording.get("transcript"),
            "callsigns": recording.get("callsigns", []),
            "lookup": Config.get()["callsign_url"],
        }
        self.send_response(json.dumps(content), content_type="application/json", headers={"Cache-Control": "no-store"})


class RecordingController(WebpageController):
    # Safari only plays audio from servers that can send parts of it
    def indexAction(self):
        path = VoiceLibrary.getSharedInstance().getPath(self.request.matches.group(1) + ".mp3")
        try:
            with open(path, "rb") as file:
                size = os.fstat(file.fileno()).st_size
                start, end = self._getRange(size)
                file.seek(start)
                data = file.read(end - start + 1)
        except FileNotFoundError:
            self.send_response("recording not found", code=404)
            return
        except ValueError:
            self.send_response("", code=416, headers={"Content-Range": "bytes */{0}".format(size), "Content-Length": 0})
            return

        partial = "Range" in self.request.headers
        headers = {"Accept-Ranges": "bytes", "Content-Length": len(data)}
        if partial:
            headers["Content-Range"] = "bytes {0}-{1}/{2}".format(start, end, size)
        self.send_response(
            data, code=206 if partial else 200, content_type="audio/mpeg", max_age=86400, headers=headers
        )

    # First and last byte to send
    def _getRange(self, size: int) -> tuple:
        if "Range" not in self.request.headers:
            return 0, size - 1
        match = re.fullmatch(r"bytes=(\d*)-(\d*)", self.request.headers["Range"].strip())
        if not match or match.group(0) == "bytes=-":
            raise ValueError("unsupported range")
        first, last = match.groups()
        if first == "":
            return max(0, size - int(last)), size - 1
        start = int(first)
        end = min(int(last), size - 1) if last else size - 1
        if start > end:
            raise ValueError("range is outside of the file")
        return start, end
