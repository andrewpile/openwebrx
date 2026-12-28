from owrx.web import WebAgent

import threading
import logging
import json
import re

logger = logging.getLogger(__name__)

class Receivers(WebAgent):
    sharedInstance = None
    creationLock = threading.Lock()

    @staticmethod
    def getSharedInstance():
        with Receivers.creationLock:
            if Receivers.sharedInstance is None:
                Receivers.sharedInstance = Receivers("receivers.json")
        return Receivers.sharedInstance

    @staticmethod
    def start():
        Receivers.getSharedInstance().startThread()

    @staticmethod
    def stop():
        Receivers.getSharedInstance().stopThread()

    def __init__(self, dataName: str):
        super().__init__(dataName)

    def _loadFromWeb(self):
        # Cached receivers database stale, update it
        receivers = {}
        success = False
        for source, scrape in [
            ("OpenWebRX", self.scrapeOWRX), ("KiwiSDR", self.scrapeKiwiSDR), ("WebSDR", self.scrapeWebSDR)
        ]:
            logger.info("Scraping {0} website...".format(source))
            result = scrape()
            if result:
                success = True
                receivers.update({ k: { **v, "source": source } for k, v in result.items() })
            else:
                # Keep what we have got from there before. Older files only have the mode.
                logger.warning("No receivers from {0} website, keeping the old ones.".format(source))
                for x in self.data:
                    if x.get("source", x.get("mode")) == source:
                        receivers.setdefault(x["id"], { **x, "source": source })
        return list(receivers.values()) if success else None

    #
    # Following functions scrape data from websites
    #

    def scrapeOWRX(self, url: str = "https://www.receiverbook.de/map"):
        patternJson = re.compile(r"^\s*var\s+receivers\s+=\s+(\[.*\]);\s*$")
        result = {}
        try:
            data = None
            for line in self._download(url).splitlines():
                # Convert read bytes to a string
                line = line.decode('utf-8', 'replace')
                # When we encounter a URL...
                m = patternJson.match(line)
                if m:
                    data = json.loads(m.group(1))
                    break
            if data is not None:
                for entry in data:
                    try:
                        lat = entry["location"]["coordinates"][1]
                        lon = entry["location"]["coordinates"][0]
                        for r in entry["receivers"]:
                            id = re.sub(r"^.*://(.*?)(/.*)?$", r"\1", r["url"])
                            if "version" in r:
                                dev = r["type"] + " " + r["version"]
                            else:
                                dev = r["type"]
                            result[id] = {
                                "type"    : "latlon",
                                "mode"    : r["type"],
                                "id"      : id,
                                "lat"     : lat,
                                "lon"     : lon,
                                "comment" : r["label"],
                                "url"     : r["url"],
                                "device"  : dev
                            }
                            # Add default logo URL for OpenWebRX receivers
                            if r["type"] == "OpenWebRX":
                                logo = "" if r["url"].endswith("/") else "/"
                                logo = r["url"] + logo + "static/gfx/openwebrx-avatar.png"
                                result[id]["logourl"] = logo
                            # Offset colocated receivers by ~500m
                            lon = lon + 0.0005
                    except Exception as e:
                        logger.error("scrapeOWRX() parsing exception: {0!r}".format(e))

        except Exception as e:
            logger.error("scrapeOWRX() exception: {0}".format(e))

        # Done
        self.report(url, len(result))
        return result

    def scrapeWebSDR(self, url: str = "http://websdr.ewi.utwente.nl/~~websdrlistk?v=1&fmt=2&chseq=0"):
        result = {}
        try:
            data = self._download(url).decode('utf-8')
            data = json.loads(re.sub(r"^\s*//.*", "", data, flags=re.MULTILINE))

            for entry in data:
                try:
                    if "lat" in entry and "lon" in entry and "url" in entry:
                        # Save accumulated attributes, use hostname as key
                        id  = re.sub(r"^.*://(.*?)(/.*)?$", r"\1", entry["url"])
                        lat = entry["lat"]
                        lon = entry["lon"]
                        result[id] = {
                            "type"    : "latlon",
                            "mode"    : "WebSDR",
                            "id"      : id,
                            "lat"     : lat,
                            "lon"     : lon,
                            "comment" : entry["desc"],
                            "url"     : entry["url"],
                            "logourl" : entry["logourl"],
                            "qth"     : entry["qth"],
                            "users"   : int(entry["users"]),
                            "device"  : "WebSDR",
                            "bands"   : [{
                                "id"      : x["c"],
                                "freql"   : int(float(x["l"]) * 1000000),
                                "freqh"   : int(float(x["h"]) * 1000000),
                                "antenna" : x["a"]
                            } for x in entry["bands"]]
                        }
                except Exception as e:
                    logger.error("scrapeWebSDR() parsing exception: {0!r}".format(e))

        except Exception as e:
            logger.error("scrapeWebSDR() exception: {0}".format(e))

        # Done
        self.report(url, len(result))
        return result

    def scrapeKiwiSDR(self, url: str = "http://kiwisdr.com/.public/"):
        result = {}
        try:
            patternAttr = re.compile(r".*<!--\s+(\S+)=(.*)\s+-->.*")
            patternUrl  = re.compile(r".*<a\s+href=['\"](\S+?)['\"].*>.*</a>.*")
            patternGps  = re.compile(r"\(\s*(-?\d+\.\d+)\s*,\s*(-?\d+\.\d+)\s*\)")
            patternFreq = re.compile(r"(\d+)\s*-\s*(\d+)")
            entry = {}

            for line in self._download(url).splitlines():
                # Convert read bytes to a string
                line = line.decode('utf-8', 'replace')
                # When we encounter a URL...
                m = patternUrl.match(line)
                if m is not None:
                    try:
                        # Add URL attribute
                        entry["url"] = m.group(1)
                        # Must have "gps" attribute with latitude / longitude
                        if "gps" in entry and "url" in entry:
                            m = patternGps.match(entry["gps"])
                            if m is not None:
                                # Use hostname as key
                                id  = re.sub(r"^.*://(.*?)(/.*)?$", r"\1", entry["url"])
                                # Get location
                                lat = float(m.group(1))
                                lon = float(m.group(2))
                                # Save accumulated attributes
                                result[id] = {
                                    "type"    : "latlon",
                                    "mode"    : "KiwiSDR",
                                    "id"      : id,
                                    "lat"     : lat,
                                    "lon"     : lon,
                                    "comment" : entry["name"],
                                    "url"     : entry["url"],
                                    "users"   : int(entry["users"]),
                                    "maxusers": int(entry["users_max"]),
                                    "loc"     : entry["loc"],
                                    "altitude": int(entry["asl"]),
                                    "antenna" : entry["antenna"],
                                    "device"  : re.sub("_v", " ", entry["sw_version"])
                                }
                                # Get frequency range
                                m = patternFreq.match(entry["bands"])
                                if m is not None:
                                    result[id]["freql"] = int(m.group(1))
                                    result[id]["freqh"] = int(m.group(2))
                    except Exception as e:
                        logger.error("scrapeKiwiSDR() parsing exception: {0!r}".format(e))
                    # Clear current entry
                    entry = {}
                else:
                    # Save all parsed attributes in the current entry
                    m = patternAttr.match(line)
                    if m is not None:
                        # Save attribute in the current entry
                        entry[m.group(1).lower()] = m.group(2)

        except Exception as e:
            logger.error("scrapeKiwiSDR() exception: {0}".format(e))

        # Done
        self.report(url, len(result))
        return result
