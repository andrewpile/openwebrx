"""
Keeps the recorded conversations: an MP3 file and a description for each.
"""

from owrx.config.core import CoreConfig
from owrx.config import Config

import json
import os
import re
import threading

import logging

logger = logging.getLogger(__name__)


class VoiceLibrary(object):
    sharedInstance = None
    creationLock = threading.Lock()
    namePattern = r"[0-9]{8}-[0-9]{6}-[0-9]+"

    @staticmethod
    def getSharedInstance():
        with VoiceLibrary.creationLock:
            if VoiceLibrary.sharedInstance is None:
                VoiceLibrary.sharedInstance = VoiceLibrary()
        return VoiceLibrary.sharedInstance

    def __init__(self):
        self.lock = threading.Lock()
        self.folder = os.path.join(CoreConfig().get_temporary_directory(), "voice")
        os.makedirs(self.folder, exist_ok=True)
        # Leftovers of recordings that were cut short by a restart
        for f in os.listdir(self.folder):
            if f.endswith(".part"):
                os.unlink(self.getPath(f))
        self.recordings = self._load()

    def _load(self) -> dict:
        recordings = {}
        for f in os.listdir(self.folder):
            name, ext = os.path.splitext(f)
            if ext != ".json" or not os.path.exists(self.getPath(name + ".mp3")):
                continue
            try:
                with open(self.getPath(f), "r") as file:
                    recordings[name] = json.load(file)
            except Exception:
                logger.exception("Can not read recording '%s'", f)
        return recordings

    def getPath(self, file: str) -> str:
        return os.path.join(self.folder, file)

    # Newest first
    def list(self) -> list:
        with self.lock:
            return sorted(self.recordings.values(), key=lambda r: r["started"], reverse=True)

    # The MP3 file has to be in place already
    def add(self, name: str, details: dict) -> None:
        details = dict(details, name=name, bytes=os.path.getsize(self.getPath(name + ".mp3")))
        with self.lock:
            self._write(name, details)
        self._cleanUp()

    # Add to the description of a recording, unless it is gone by now
    def update(self, name: str, details: dict) -> None:
        with self.lock:
            if name in self.recordings:
                self._write(name, dict(self.recordings[name], **details))

    def _write(self, name: str, details: dict) -> None:
        path = self.getPath(name + ".json")
        with open(path + ".part", "w") as file:
            json.dump(details, file)
        os.replace(path + ".part", path)
        self.recordings[name] = details

    # None if there is no such recording
    def get(self, name: str):
        with self.lock:
            return self.recordings.get(name)

    def delete(self, name: str) -> None:
        with self.lock:
            if self.recordings.pop(name, None) is None:
                return
        for ext in [".mp3", ".json"]:
            try:
                os.unlink(self.getPath(name + ext))
            except FileNotFoundError:
                pass

    # Delete the oldest recordings once there are too many
    def _cleanUp(self) -> None:
        room = Config.get()["voice_max_size"] * 1024 * 1024
        for r in self.list():
            room -= r["bytes"]
            if room < 0:
                logger.info("Deleting old recording '%s'", r["name"])
                self.delete(r["name"])
