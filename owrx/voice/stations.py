"""
Remembers which stations were heard, or seen in a picture, and when. Recordings
and pictures get deleted to make room for new ones, this stays.
"""

from owrx.config.core import CoreConfig
from owrx.lookup import HamCallsign
from owrx.voice.countries import COUNTRIES
from owrx.voice.library import VoiceLibrary
from owrx.voice.licenses import Licenses

import os
import sqlite3
import threading


class Stations(object):
    sharedInstance = None
    creationLock = threading.Lock()

    @staticmethod
    def getSharedInstance():
        with Stations.creationLock:
            if Stations.sharedInstance is None:
                Stations.sharedInstance = Stations(
                    os.path.join(CoreConfig().get_data_directory(), "stations.db"),
                    Licenses(VoiceLibrary.getSharedInstance().getPath("licenses.db"))
                )
        return Stations.sharedInstance

    def __init__(self, path: str, licenses: Licenses):
        self.licenses = licenses
        self.lock = threading.Lock()
        self.db = sqlite3.connect(path, check_same_thread=False)
        with self.db:
            self.db.execute(
                "CREATE TABLE IF NOT EXISTS heard ("
                "callsign TEXT NOT NULL, recording TEXT NOT NULL, started REAL NOT NULL, frequency INTEGER NOT NULL,"
                " modulation TEXT NOT NULL, times INTEGER NOT NULL, sure INTEGER NOT NULL,"
                " PRIMARY KEY (callsign, recording)) WITHOUT ROWID"
            )

    # Note down the call signs in a recording or picture, instead of the ones it had
    def add(self, recording: dict) -> None:
        with self.lock, self.db:
            self.db.execute("DELETE FROM heard WHERE recording = ?", (recording["name"],))
            self.db.executemany("INSERT INTO heard VALUES (?, ?, ?, ?, ?, ?, ?)", [
                (
                    c["callsign"], recording["name"], recording["started"], recording["frequency"],
                    recording["modulation"], c["times"], c["sure"]
                ) for c in recording["callsigns"]
            ])

    # Everyone, the ones that were heard last first
    def list(self) -> list:
        with self.lock:
            rows = self.db.execute(
                "SELECT callsign, recording, started, frequency, modulation, times, sure FROM heard ORDER BY started DESC"
            ).fetchall()
        stations = {}
        for callsign, recording, started, frequency, modulation, times, sure in rows:
            station = stations.setdefault(callsign, {"callsign": callsign, "confidence": "low", "heard": []})
            # Mistakes rarely repeat
            if times > 1 or station["heard"]:
                station["confidence"] = "high"
            elif sure:
                station["confidence"] = "medium"
            station["heard"].append(
                {"name": recording, "started": started, "frequency": frequency, "modulation": modulation}
            )
        return [dict(s, **self._locate(s["callsign"])) for s in stations.values()]

    def _locate(self, callsign: str) -> dict:
        if self.licenses.getAge() is not None:
            row = self.licenses.locate(callsign)
            if row is not None:
                city, state, lat, lon = row
                return {"place": "{0}, {1}".format(city, state), "lat": lat, "lon": lon, "exact": True}
            state = self.licenses.find(callsign)
            if state is not None:
                return {"place": state}
        code, country = HamCallsign.getCountry(callsign) or (None, "")
        if code not in COUNTRIES:
            return {"place": country}
        lat, lon = COUNTRIES[code]
        return {"place": country, "lat": lat, "lon": lon, "exact": False}
