"""
The amateur radio licenses that the FCC has issued. Run as a program, this
builds the list that Licenses reads:

    python3 -m owrx.voice.licenses <file>
"""

from io import TextIOWrapper
from string import capwords

import os
import shutil
import sqlite3
import sys
import tempfile
import time
import urllib.request
import zipfile

URL = "https://data.fcc.gov/download/pub/uls/complete/l_amat.zip"
# Where ZIP codes are, from GeoNames.org under the CC BY 4.0 license
ZIP_CODES = "https://download.geonames.org/export/zip/{0}.zip"
TERRITORIES = ["US", "PR", "VI", "GU", "AS", "MP"]


class Licenses(object):
    def __init__(self, path: str):
        self.path = path

    def _get(self, columns: str, callsign: str):
        db = sqlite3.connect("file:{0}?mode=ro".format(self.path), uri=True)
        try:
            return db.execute("SELECT {0} FROM licenses WHERE callsign = ?".format(columns), (callsign,)).fetchone()
        finally:
            db.close()

    # Seconds since the list was made, None if there is none that can be used
    def getAge(self):
        try:
            age = time.time() - os.path.getmtime(self.path)
            self._get("city, state, lat, lon", "")
            return age
        except (FileNotFoundError, sqlite3.OperationalError):
            return None

    # The state that the holder of an active license lives in, which may be
    # empty. None if there is no such license.
    def find(self, callsign: str):
        row = self._get("state", callsign)
        return None if row is None else row[0]

    # City, state, latitude and longitude of the holder's mailing address, as
    # exact as its ZIP code. None if there is no such license, or its place is
    # not known.
    def locate(self, callsign: str):
        row = self._get("city, state, lat, lon", callsign)
        return None if row is None or row[2] is None else row


def readZipCodes(source: str, country: str) -> dict:
    with zipfile.ZipFile(source) as archive, archive.open(country + ".txt") as file:
        rows = [line.split("\t") for line in TextIOWrapper(file, encoding="utf-8")]
    return {r[1]: (round(float(r[9]), 3), round(float(r[10]), 3)) for r in rows}


def build(source: str, zipCodes: dict, path: str) -> int:
    # Records are lines of fields, see "ULS data file formats" at the FCC
    def rows(archive, name):
        with archive.open(name) as file:
            for line in TextIOWrapper(file, encoding="latin-1", newline="\n"):
                yield line.split("|")

    def licenses(archive):
        active = {r[1]: r[4] for r in rows(archive, "HD.dat") if r[0] == "HD" and len(r) > 5 and r[5] == "A"}
        if len(active) < 100000:
            raise ValueError("only {0} licenses, something is wrong with the list".format(len(active)))
        for r in rows(archive, "EN.dat"):
            # Not all at once, as that takes a lot of memory
            if r[0] == "EN" and len(r) > 18 and r[1] in active:
                lat, lon = zipCodes.get(r[18][:5], (None, None))
                yield active.pop(r[1]), capwords(r[16]), r[17].upper(), lat, lon
        for callsign in active.values():
            yield callsign, "", "", None, None

    # Replaces the old list in one go
    new = path + ".new"
    if os.path.exists(new):
        os.unlink(new)
    db = sqlite3.connect(new)
    db.execute(
        "CREATE TABLE licenses (callsign TEXT PRIMARY KEY, city TEXT NOT NULL, state TEXT NOT NULL, lat REAL, lon REAL)"
        " WITHOUT ROWID"
    )
    with zipfile.ZipFile(source) as archive:
        db.executemany("INSERT OR REPLACE INTO licenses VALUES (?, ?, ?, ?, ?)", licenses(archive))
    db.commit()
    db.execute("VACUUM")
    count = db.execute("SELECT COUNT(*) FROM licenses").fetchone()[0]
    db.close()
    os.replace(new, path)
    return count


def fetch(url: str, folder: str):
    file = tempfile.NamedTemporaryFile(dir=folder, suffix=".part")
    with urllib.request.urlopen(url, timeout=60) as response:
        shutil.copyfileobj(response, file)
    file.flush()
    return file


def download(path: str) -> int:
    folder = os.path.dirname(path)
    zipCodes = {}
    for country in TERRITORIES:
        with fetch(ZIP_CODES.format(country), folder) as file:
            zipCodes.update(readZipCodes(file.name, country))
    with fetch(URL, folder) as file:
        return build(file.name, zipCodes, path)


if __name__ == "__main__":
    print(download(sys.argv[1]), "licenses")
