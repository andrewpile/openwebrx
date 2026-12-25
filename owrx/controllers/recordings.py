from owrx.bands import Bandplan
from owrx.controllers.assets import GzipMixin
from owrx.controllers.template import WebpageController
from owrx.sdr import SdrService
from owrx.voice import Listener, VoiceService
from owrx.voice.library import VoiceLibrary

import json
import os
import re


class RecordingsController(GzipMixin, WebpageController):
    PAGE = 200

    def indexAction(self):
        self.serve_template("recordings.html", **self.template_variables())

    # Newest recordings, or the ones from before the given time
    def listAction(self):
        library = VoiceLibrary.getSharedInstance()
        recordings = library.list()
        total = len(recordings)
        if "before" in self.request.query:
            before = int(self.request.query["before"][0])
            recordings = [r for r in recordings if r["started"] < before]
        content = {
            "active": [self._addBand(r) for r in VoiceService.getActive()],
            "recordings": [self._addBand(r) for r in recordings[:self.PAGE]],
            "more": len(recordings) > self.PAGE,
            "total": total,
            "tunable": self._getTunable(),
        }
        self.send_response(json.dumps(content), content_type="application/json", headers={"Cache-Control": "no-store"})

    def _addBand(self, recording: dict) -> dict:
        band = Bandplan.getSharedInstance().findBand(recording["frequency"])
        return dict(recording, band=band.getName() if band else "")

    # Frequencies that can be listened to without switching the band
    def _getTunable(self) -> list:
        ranges = []
        for _, source in SdrService.getActiveSources().items():
            props = source.getProps()
            if source.isAvailable():
                half = props["samp_rate"] * Listener.USABLE / 2
                ranges.append([props["center_freq"] - half, props["center_freq"] + half])
        return ranges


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
