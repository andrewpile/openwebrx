from owrx.config.core import CoreConfig
from owrx.files import writeSafely
from owrx.config import Config
from owrx.reporting import ReportingEngine
from datetime import datetime, timezone
from random import randint

import random
import urllib.request
import threading
import logging
import json
import math
import os
import time

logger = logging.getLogger(__name__)

class WebAgent(object):
    # Seconds until giving up on a server that does not answer
    TIMEOUT = 60
    # The largest list has some ten megabytes
    MAX_BYTES = 128 * 1024 * 1024
    # Seconds until trying again after too many errors
    RETRY_PERIOD = 60*60*23
    # A list without entries usually means that the site has changed
    MAY_BE_EMPTY = False

    # Compute distance, in kilometers, between two latlons.
    @staticmethod
    def distKm(p1, p2):
        # Earth radius in km
        earthR = 6371
        # Convert degrees to radians
        rlat1 = p1[0] * (math.pi/180)
        rlat2 = p2[0] * (math.pi/180)
        # Compute difference in radians
        difflat = rlat2 - rlat1
        difflon = (p2[1] - p1[1]) * (math.pi/180)
        # Compute distance
        return round(2 * earthR * math.asin(math.sqrt(
            math.sin(difflat/2) * math.sin(difflat/2) +
            math.cos(rlat1) * math.cos(rlat2) * math.sin(difflon/2) * math.sin(difflon/2)
        )))

    def __init__(self, dataName: str):
        self.refreshPeriod = 60*60*24
        self.lock = threading.Lock()
        self.event = threading.Event()
        self.thread = None
        self.dataName = dataName
        self.errorCount = 0
        self.maxErrors = 5
        self.lastAttempt = 0
        self.data = self.loadData(self._getCachedDatabaseFile())
        self.freshData = False

    # Get name of the cached database file
    def _getCachedDatabaseFile(self):
        return "{0}/{1}".format(CoreConfig().get_data_directory(), self.dataName)

    # Get content of a URL, with a fake generic User-Agent by default, since at least KiwiSDR website likes that
    def _download(self, url: str, hdrs: dict = None) -> bytes:
        hdrs = hdrs or { "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:135.0) Gecko/20100101 Firefox/" + str(randint(100, 135)) + ".0" }
        req  = urllib.request.Request(url, headers = hdrs)
        with urllib.request.urlopen(req, timeout = self.TIMEOUT) as response:
            data = response.read(self.MAX_BYTES + 1)
        if len(data) > self.MAX_BYTES:
            raise ValueError("Too much data at '{0}'".format(url))
        return data

    # Return the current data
    def getAll(self):
        with self.lock:
            return self.data.copy()

    # Check if there is freshly downloaded data
    def hasFreshData(self):
        with self.lock:
            result = self.freshData
            self.freshData = False
            return result

    # Get last downloaded timestamp or 0 for none
    def lastDownloaded(self):
        try:
            file = self._getCachedDatabaseFile()
            if os.path.isfile(file) and os.path.getsize(file) > 0:
                return os.path.getmtime(file)
            else:
                return 0
        except Exception as e:
            return 0

    # Start the main thread
    def startThread(self):
        if self.thread is None:
            logger.info("Starting {0} database thread.".format(type(self).__name__))
            self.event.clear()
            self.thread = threading.Thread(target=self._refreshThread, name=type(self).__name__)
            self.thread.start()

    # Stop the main thread
    def stopThread(self):
        if self.thread is not None:
            logger.info("Stopping {0} database thread.".format(type(self).__name__))
            self.thread = None
            self.event.set()

    # This is the actual thread function
    def _refreshThread(self):
        # Random time to refresh data
        refreshMinute = random.randint(5, 49)
        # Main Loop
        while self.thread is not None and not self.event.is_set():
            # Wait until the check-and-update time
            waitMinutes = refreshMinute - datetime.now(timezone.utc).minute
            waitMinutes = waitMinutes + 60 if waitMinutes <= 0 else waitMinutes
            self.event.wait(waitMinutes * 60)
            # Check and refresh cached database as needed
            if self.thread is not None and not self.event.is_set():
                try:
                    self.refresh()
                except Exception:
                    logger.exception("Error refreshing {0} database".format(type(self).__name__))
        # Done with the thread
        self.thread = None
        logger.info("Stopped {0} database thread.".format(type(self).__name__))

    # Refresh database from the web.
    def refresh(self):
        # After too many errors, only try once a day
        mayTry = self.errorCount < self.maxErrors or time.monotonic() - self.lastAttempt >= self.RETRY_PERIOD
        # If cached database is stale...
        if mayTry and time.time() - self.lastDownloaded() >= self.refreshPeriod:
            logger.info("Updating {0} database from web (attempt {1})...".format(type(self).__name__, self.errorCount + 1))
            self.lastAttempt = time.monotonic()
            # Load database from the web
            data = self._loadFromWeb()
            if data is None or not (data or self.MAY_BE_EMPTY):
                # Count continuous errors
                self.errorCount += 1
            else:
                # Clear error count
                self.errorCount = 0
                # Optionally sort loaded data
                data = self._sortData(data)
                # Save parsed data into a file
                self.saveData(self._getCachedDatabaseFile(), data)
                # Update current database
                with self.lock:
                    self.data = data
                    self.freshData = True
                return True
        # No refresh done
        return False

    # Save database to a given JSON file.
    def saveData(self, file: str, data):
        logger.info("Saving {0} items to '{1}'...".format(len(data), file))
        try:
            writeSafely(file, json.dumps(data, indent=2))
        except Exception as e:
            logger.error("saveData() exception: {0}".format(e))

    # Load database from a given JSON file.
    def loadData(self, file: str):
        logger.info("Loading items from '{0}'...".format(file))
        if not os.path.isfile(file):
            result = []
        else:
            try:
                with open(file, "r") as f:
                    result = json.load(f)
                    f.close()
            except Exception as e:
                logger.error("loadData() exception: {0}".format(e))
                result = []
        # Optionally sort loaded data
        result = self._sortData(result)
        # Done
        logger.info("Loaded {0} items from '{1}'...".format(len(result), file))
        return result

    # Report data download
    def report(self, source: str, numEntries: int):
        pm = Config.get()
        if pm["report_radio"]:
            out = {
                "mode"      : "RX",
                "timestamp" : round(datetime.now().timestamp() * 1000),
                "source"    : source,
                "entries"   : numEntries,
                "state"     : "DataDownloaded"
            }
            ReportingEngine.getSharedInstance().spot(out)

    # Optionally sort data after loading it
    def _sortData(self, data):
        # Fill in with your own method
        return data

    # Scrape web site(s) for data
    def _loadFromWeb(self):
        # Fill in your own method
        return []

    # Search sorted frequency list via bisection
    def _bisect_left(self, freq):
        lo = 0
        hi = len(self.data)
        while lo < hi:
            x = (lo + hi) // 2
            if self.data[x]["freq"] < freq:
                lo = x + 1
            else:
                hi = x
        return lo

    # Search sorted frequency list via bisection
    def _bisect_right(self, freq):
        lo = 0
        hi = len(self.data)
        while lo < hi:
            x = (lo + hi) // 2
            if freq < self.data[x]["freq"]:
                hi = x
            else:
                lo = x + 1
        return lo
