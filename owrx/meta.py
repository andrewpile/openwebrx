import json
import logging
import threading
import pickle
import re
import time
from abc import ABC, ABCMeta, abstractmethod
from urllib import request
from urllib.error import HTTPError

from csdr.module import PickleModule
from owrx.aprs import AprsParser, AprsLocation
from owrx.config import Config
from owrx.map import Map, LatLngLocation
from owrx.bands import Bandplan

logger = logging.getLogger(__name__)


class Enricher(ABC):
    def __init__(self, parser):
        self.parser = parser

    @abstractmethod
    def enrich(self, meta, callback):
        pass


class RadioIDCache(object):
    # Seconds until asking again
    TIMEOUT = 86400
    MAX_ENTRIES = 10000

    sharedInstance = None

    @staticmethod
    def getSharedInstance():
        if RadioIDCache.sharedInstance is None:
            RadioIDCache.sharedInstance = RadioIDCache()
        return RadioIDCache.sharedInstance

    def __init__(self):
        self.cache = {}
        self.lock = threading.Lock()

    def isValid(self, mode, radio_id):
        entry = self.cache.get(self.__key(mode, radio_id))
        return entry is not None and entry["expires"] > time.monotonic()

    def __key(self, mode, radio_id):
        return "{}-{}".format(mode, radio_id)

    def put(self, mode, radio_id, value, seconds=TIMEOUT):
        key = self.__key(mode, radio_id)
        with self.lock:
            # Oldest entries come first
            self.cache.pop(key, None)
            self.cache[key] = {"expires": time.monotonic() + seconds, "data": value}
            if len(self.cache) > self.MAX_ENTRIES:
                del self.cache[next(iter(self.cache))]

    def get(self, mode, radio_id):
        entry = self.cache.get(self.__key(mode, radio_id))
        return entry["data"] if entry is not None else None


class RadioIDEnricher(Enricher):
    # Seconds until trying again after a failure
    RETRY = 300
    MAX_LOOKUPS = 4

    def __init__(self, mode, parser):
        super().__init__(parser)
        self.mode = mode
        self.lock = threading.Lock()
        # What to do with the result of each lookup under way
        self.callbacks = {}

    def _fillCache(self, id):
        data = None
        seconds = self.RETRY
        try:
            data = self._downloadRadioIdData(id)
            seconds = RadioIDCache.TIMEOUT
        except Exception as e:
            logger.warning("radioid lookup failed for mode=%s and id=%s: %s", self.mode, id, str(e))
        RadioIDCache.getSharedInstance().put(self.mode, id, data, seconds)
        with self.lock:
            callback = self.callbacks.pop(id)
        callback(data)

    def _downloadRadioIdData(self, id):
        logger.debug("requesting radioid metadata for mode=%s and id=%s", self.mode, id)
        url = "https://www.radioid.net/api/{0}/user/?id={1}".format(self.mode, id)
        try:
            with request.urlopen(url, timeout=30) as res:
                data = json.loads(res.read().decode("utf-8"))
        except HTTPError as e:
            if e.code == 404:
                return None
            raise
        if "count" in data and data["count"] > 0 and "results" in data:
            for item in data["results"]:
                if "radio_id" in item and item["radio_id"] == id:
                    return item
        return None

    def enrich(self, meta, callback):
        config_key = "digital_voice_{}_id_lookup".format(self.mode)
        if not Config.get()[config_key]:
            return meta
        if "source" not in meta:
            return meta
        id = int(meta["source"])
        cache = RadioIDCache.getSharedInstance()
        if not cache.isValid(self.mode, id):
            def onFinish(data):
                if data is not None:
                    meta["additional"] = data
                callback(meta)

            with self.lock:
                if id in self.callbacks:
                    # Only the latest metadata is of interest
                    self.callbacks[id] = onFinish
                elif len(self.callbacks) < self.MAX_LOOKUPS:
                    self.callbacks[id] = onFinish
                    threading.Thread(target=self._fillCache, args=[id], daemon=True).start()
            return meta
        data = cache.get(self.mode, id)
        if data is not None:
            meta["additional"] = data
        return meta


class DigihamEnricher(Enricher, metaclass=ABCMeta):
    def parseCoordinate(self, meta, mode):
        for key in ["lat", "lon"]:
            if key in meta:
                meta[key] = float(meta[key])
        callsign = self.getCallsign(meta)
        if callsign is not None and "lat" in meta and "lon" in meta:
            loc = LatLngLocation(meta["lat"], meta["lon"])
            Map.getSharedInstance().updateLocation(callsign, loc, mode, self.parser.getBand())
        return meta

    @abstractmethod
    def getCallsign(self, meta):
        pass


class DmrEnricher(DigihamEnricher, RadioIDEnricher):
    # callsign must be uppercase alphanumeric and at the beginning
    # if there's anything after the callsign, it must be separated by a whitespace
    talkerAliasRegex = re.compile("^([A-Z0-9]+)(\\s.*)?$")

    def __init__(self, parser):
        super().__init__("dmr", parser)

    def getCallsign(self, meta):
        # there's no explicit callsign data in dmr, so we can only rely on one of the following:
        # a) a callsign provided by a radioid lookup
        if "additional" in meta and "callsign" in meta["additional"]:
            return meta["additional"]["callsign"]
        # b) a callsign in the talker alias
        if "talkeralias" in meta:
            matches = DmrEnricher.talkerAliasRegex.match(meta["talkeralias"])
            if matches:
                return matches.group(1)

    def enrich(self, meta, callback):
        def asyncParse(meta):
            self.parseCoordinate(meta, "DMR")
            callback(meta)
        meta = super().enrich(meta, asyncParse)
        meta = self.parseCoordinate(meta, "DMR")
        return meta


class YsfMetaEnricher(DigihamEnricher):
    def getCallsign(self, meta):
        if "source" in meta:
            return meta["source"]

    def enrich(self, meta, callback):
        meta = self.parseCoordinate(meta, "YSF")
        return meta


class P25MetaEnricher(DigihamEnricher):
    algorithms = {
        0x00: "ACCORDION-3",
        0x01: "BATON-AUTO-EVEN",
        0x02: "FIREFLY",
        0x03: "MAYFLY",
        0x04: "SAVILLE",
        0x05: "PADSTONE",
        0x41: "BATON-AUTO-ODD",
        0x80: "CLEARTEXT",
        0x81: "DES-OFB",
        0x82: "3DES-2K",
        0x83: "3DES-3K",
        0x84: "AES-256",
        0x86: "AES-128",
        0x88: "AES-CBC",
        0x89: "AES-128-OFB",
        0x9F: "DES-XL",
        0xA0: "DVI-XL",
        0xA1: "DVP-XL",
        0xA2: "DVP-SPFL",
        0xA3: "HAYSTACK",
        0xAA: "ADP-40-RC4",
        0xAB: "CFX-256",
        0xAF: "AES-256-GCM",
        0xB0: "DVP",
    }

    manufacturers = {
        0x00: "Generic pre-2001",
        0x01: "Generic post-2001",
        0x09: "Aselsan",
        0x10: "Relm / BK Radio",
        0x18: "EADS Public Safety",
        0x20: "Cycomm",
        0x28: "Efratom Time and Frequency Products",
        0x30: "Com-Net Ericsson",
        0x34: "Etherstack",
        0x38: "Datron",
        0x40: "Icom",
        0x48: "Garmin",
        0x50: "GTE",
        0x55: "IFR Systems",
        0x5A: "INIT Innovations in Transportation",
        0x60: "GEC-Marconi",
        0x64: "Harris",
        0x68: "Kenwood Communications",
        0x70: "Glenayre Electronics",
        0x74: "Japan Radio",
        0x78: "Kokusai",
        0x7C: "Maxon",
        0x80: "Midland",
        0x86: "Daniels Electronics",
        0x90: "Motorola",
        0xA0: "Thales",
        0xA4: "M/A-COM",
        0xB0: "Raytheon",
        0xC0: "SEA",
        0xC8: "Securicor",
        0xD0: "ADI",
        0xD8: "Tait Electronics",
        0xE0: "Teletec",
        0xF0: "Transcrypt International",
        0xF8: "Vertex Standard",
        0xFC: "Zetron",
    }

    def getCallsign(self, meta):
        if "source" in meta:
            return meta["source"]

    def enrich(self, meta, callback):
        meta = self.parseCoordinate(meta, "P25")
        if "algid" in meta:
            algid = int(meta["algid"])
            if algid in self.algorithms:
                meta["algorithm"] = self.algorithms[algid]
        if "mfid" in meta:
            mfid = int(meta["mfid"])
            if mfid in self.manufacturers:
                meta["manufacturer"] = self.manufacturers[mfid]
        return meta


class DStarEnricher(DigihamEnricher):
    def getCallsign(self, meta):
        if "ourcall" in meta:
            return meta["ourcall"]

    def enrich(self, meta, callback):
        meta = self.parseCoordinate(meta, "D-Star")
        meta = self.parseDprs(meta)
        return meta

    def parseDprs(self, meta):
        if "dprs" in meta:
            try:
                # we can send the DPRS stuff through our APRS parser to extract the information
                # TODO: only third-party parsing accepts this format right now
                parser = AprsParser()
                dprsData = parser.parseThirdpartyAprsData(meta["dprs"])
                if "forwarded" in dprsData:
                    data = dprsData["forwarded"]
                    if "lat" in data and "lon" in data:
                        # TODO: we could actually get the symbols from the parsed APRS data and show that on the meta panel
                        meta["lat"] = data["lat"]
                        meta["lon"] = data["lon"]

                        if "ourcall" in meta:
                            # send location info to map as well (it will show up with the correct symbol there!)
                            loc = AprsLocation(data)
                            Map.getSharedInstance().updateLocation(meta["ourcall"], loc, "DPRS", self.parser.getBand())
            except Exception:
                logger.exception("Error while parsing DPRS data")

        return meta


class MetaParser(PickleModule):
    def __init__(self):
        self.enrichers = {
            "DMR": DmrEnricher(self),
            "YSF": YsfMetaEnricher(self),
            "P25": P25MetaEnricher(self),
            "DSTAR": DStarEnricher(self),
            "NXDN": RadioIDEnricher("nxdn", self),
        }
        self.currentMetaData = None
        self.band = None
        super().__init__()

    def process(self, meta):
        self.currentMetaData = None
        if "protocol" in meta:
            protocol = meta["protocol"]
            if protocol in self.enrichers:
                self.currentMetaData = meta = self.enrichers[protocol].enrich(meta, self.receive)
        return meta

    def receive(self, meta):
        # we may have moved on in the meantime
        if meta is not self.currentMetaData:
            return
        self.writer.write(pickle.dumps(meta))

    def setDialFrequency(self, freq):
        self.band = Bandplan.getSharedInstance().findBand(freq)

    def getBand(self):
        return self.band
