"""
The amateur radio licenses that the FCC has issued. Run as a program, this
builds the list that Licenses reads:

    python3 -m owrx.voice.licenses <file>
"""

from io import TextIOWrapper

import os
import shutil
import sqlite3
import sys
import tempfile
import time
import urllib.request
import zipfile

URL = "https://data.fcc.gov/download/pub/uls/complete/l_amat.zip"


class Licenses(object):
    def __init__(self, path: str):
        self.path = path

    # Seconds since the list was made, None if there is none
    def getAge(self):
        try:
            return time.time() - os.path.getmtime(self.path)
        except FileNotFoundError:
            return None

    # The state that the holder of an active license lives in, which may be
    # empty. None if there is no such license.
    def find(self, callsign: str):
        db = sqlite3.connect("file:{0}?mode=ro".format(self.path), uri=True)
        try:
            row = db.execute("SELECT state FROM licenses WHERE callsign = ?", (callsign,)).fetchone()
        finally:
            db.close()
        return None if row is None else row[0]


def build(source: str, path: str) -> int:
    # Records are lines of fields, see "ULS data file formats" at the FCC
    def rows(archive, name):
        with archive.open(name) as file:
            for line in TextIOWrapper(file, encoding="latin-1", newline="\n"):
                yield line.split("|")

    with zipfile.ZipFile(source) as archive:
        active = {r[1]: r[4] for r in rows(archive, "HD.dat") if r[0] == "HD" and len(r) > 5 and r[5] == "A"}
        states = {r[1]: r[17].upper() for r in rows(archive, "EN.dat") if r[0] == "EN" and len(r) > 17 and r[1] in active}
    if len(active) < 100000:
        raise ValueError("only {0} licenses, something is wrong with the list".format(len(active)))

    # Replaces the old list in one go
    new = path + ".new"
    if os.path.exists(new):
        os.unlink(new)
    db = sqlite3.connect(new)
    db.execute("CREATE TABLE licenses (callsign TEXT PRIMARY KEY, state TEXT NOT NULL) WITHOUT ROWID")
    db.executemany(
        "INSERT OR REPLACE INTO licenses VALUES (?, ?)",
        sorted((callsign, states.get(i, "")) for i, callsign in active.items())
    )
    db.commit()
    db.close()
    os.replace(new, path)
    return len(active)


def download(path: str) -> int:
    with tempfile.NamedTemporaryFile(dir=os.path.dirname(path), suffix=".part") as file:
        with urllib.request.urlopen(URL, timeout=60) as response:
            shutil.copyfileobj(response, file)
        file.flush()
        return build(file.name, path)


if __name__ == "__main__":
    print(download(sys.argv[1]), "licenses")
