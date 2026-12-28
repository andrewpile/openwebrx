"""
Finds the received pictures that show something.

The SSTV decoder mistakes noise for the start of a picture all the time, and
then saves a picture of the noise.

The call signs written in the others are read by a server, see docker/reader.
"""

from owrx.config import Config
from owrx.config.core import CoreConfig
from owrx.storage import Storage
from owrx.voice.callsigns import readCallsigns
from owrx.voice.stations import Stations
from datetime import datetime, timezone

import json
import os
import re
import subprocess
import threading
import time
import urllib.error
import urllib.request

import logging

logger = logging.getLogger(__name__)


# How alike the points of a small gray picture are to their neighbors, from
# about 0 to 1. Making a picture small averages the noise out, but it still has
# nothing in common from one point to the next.
def getClarity(pixels: bytes, width: int) -> float:
    def correlation(step: int, columns: int) -> float:
        a, b = [], []
        for i in range(len(pixels) - step):
            if i % width < columns:
                a.append(pixels[i])
                b.append(pixels[i + step])
        meanA, meanB = sum(a) / len(a), sum(b) / len(b)
        both = sum((x - meanA) * (y - meanB) for x, y in zip(a, b))
        spread = sum((x - meanA) ** 2 for x in a) * sum((y - meanB) ** 2 for y in b)
        return both / spread ** 0.5 if spread else 0

    return (correlation(2, width - 2) + correlation(2 * width, width)) / 2


class PictureLibrary(object):
    sharedInstance = None
    creationLock = threading.Lock()
    namePattern = re.compile(r"SSTV-(\d{6}-\d{6})(?:-(\d+))?(?:-\d+)?\.png")
    # Pictures with less than this have nothing to see in them
    CLEAR = 0.22
    # Size to compare the points at
    WIDTH = 64
    HEIGHT = 48

    @staticmethod
    def getSharedInstance():
        with PictureLibrary.creationLock:
            if PictureLibrary.sharedInstance is None:
                PictureLibrary.sharedInstance = PictureLibrary()
        return PictureLibrary.sharedInstance

    def __init__(self):
        self.lock = threading.Lock()
        self.file = os.path.join(CoreConfig().get_data_directory(), "pictures.json")
        try:
            with open(self.file, "r") as f:
                self.pictures = json.load(f)
        except FileNotFoundError:
            self.pictures = {}
        except ValueError:
            logger.exception("Can not read '%s'", self.file)
            self.pictures = {}

    # Newest first
    def list(self) -> list:
        with self.lock:
            stored = [f for f in Storage.getSharedInstance().getStoredFiles() if self.namePattern.fullmatch(f)]
            pictures = {f: self.pictures.get(f) or self._examine(f) for f in stored}
            pictures = {f: p for f, p in pictures.items() if p is not None}
            if pictures != self.pictures:
                self.pictures = pictures
                self._save()
            return sorted(
                (dict(p, name=f) for f, p in pictures.items()), key=lambda p: (p["received"], p["name"]), reverse=True
            )

    def update(self, name: str, values: dict) -> None:
        with self.lock:
            # May be deleted by now
            if name in self.pictures:
                self.pictures[name].update(values)
                self._save()

    def _save(self) -> None:
        try:
            with open(self.file + ".part", "w") as f:
                json.dump(self.pictures, f)
            os.replace(self.file + ".part", self.file)
        except OSError:
            logger.exception("Can not write '%s'", self.file)

    def _examine(self, name: str):
        path = Storage.getFilePath(name)
        try:
            # May still be written
            if time.time() - os.path.getmtime(path) < 5:
                return None
            with open(path, "rb") as f:
                header = f.read(24)
            # The first lines often name the program that sent the picture,
            # and say nothing about the rest
            pixels = subprocess.run(
                [
                    "convert", path, "-gravity", "South", "-crop", "100%x93%+0+0", "+repage", "-colorspace", "Gray",
                    "-resize", "{0}x{1}!".format(self.WIDTH, self.HEIGHT), "-depth", "8", "gray:-",
                ],
                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=20, check=True,
            ).stdout
            if len(pixels) != self.WIDTH * self.HEIGHT:
                return None
        except (OSError, subprocess.SubprocessError):
            logger.exception("Can not examine '%s'", name)
            return None
        received, frequency = self.namePattern.fullmatch(name).groups()
        received = datetime.strptime(received, "%y%m%d-%H%M%S").replace(tzinfo=timezone.utc)
        return {
            "received": int(received.timestamp()),
            "frequency": int(frequency) * 1000 if frequency else 0,
            "width": int.from_bytes(header[16:20], "big"),
            "height": int.from_bytes(header[20:24], "big"),
            "clear": getClarity(pixels, self.WIDTH) >= self.CLEAR,
        }


class PictureReader(object):
    """Finds the call signs in the pictures, and notes them down as stations."""

    sharedInstance = None
    # Seconds until looking for new pictures, or trying again
    INTERVAL = 15
    RETRY = 60
    # It takes most of a minute on a small computer
    TIMEOUT = 600

    @staticmethod
    def start() -> None:
        PictureReader.sharedInstance = PictureReader()
        threading.Thread(target=PictureReader.sharedInstance._run, name="picture-reader", daemon=True).start()

    @staticmethod
    def stop() -> None:
        if PictureReader.sharedInstance is not None:
            PictureReader.sharedInstance.stopped.set()

    def __init__(self):
        self.stopped = threading.Event()

    def _run(self) -> None:
        wait = self.INTERVAL
        while not self.stopped.wait(wait):
            wait = self.INTERVAL
            try:
                url = Config.get()["reader_url"]
                # Without the licenses there is no telling what is a call sign
                if url and Stations.getSharedInstance().licenses.getAge() is not None:
                    for picture in PictureLibrary.getSharedInstance().list():
                        if picture["clear"] and "callsigns" not in picture and not self.stopped.is_set():
                            self._work(picture, url)
            except (OSError, ValueError) as e:
                logger.warning("Can not read pictures, trying again later: %s", e)
                wait = self.RETRY
            except Exception:
                logger.exception("Error reading pictures")
                wait = self.RETRY

    def _work(self, picture: dict, url: str) -> None:
        stations = Stations.getSharedInstance()
        callsigns = readCallsigns(self._read(picture["name"], url), stations.licenses)
        stations.add({
            "name": picture["name"],
            "started": picture["received"],
            "frequency": picture["frequency"],
            "modulation": "sstv",
            "callsigns": callsigns,
        })
        PictureLibrary.getSharedInstance().update(picture["name"], {"callsigns": [c["callsign"] for c in callsigns]})

    def _read(self, name: str, url: str) -> list:
        try:
            with open(Storage.getFilePath(name), "rb") as file:
                request = urllib.request.Request(url, data=file.read(), headers={"Content-Type": "image/png"})
        except FileNotFoundError:
            # Deleted to make room
            return []
        try:
            with urllib.request.urlopen(request, timeout=self.TIMEOUT) as response:
                return json.load(response)["passes"]
        except urllib.error.HTTPError as e:
            if e.code != 400:
                raise
            logger.warning("Can not read picture '%s': %s", name, e.read(200))
            return []
