from owrx.aircraft import AircraftManager
from owrx.client import ClientRegistry
from owrx.map import Map, LocatorLocation
from owrx.meshtastic import MeshtasticParser
from owrx.sonde import SondeParser
from owrx.aprs import AprsParser
from owrx.bands import Bandplan
from owrx.config import Config
from datetime import datetime, timezone

import logging

logger = logging.getLogger(__name__)

class MqttSubscriber(object):
    def __init__(self, mqttReporter):
        pm = Config.get()
        if pm["mqtt_chat"]:
            mqttReporter.addWatch("CLIENT", self._handleChat)
        if pm["mqtt_wsjt"]:
            for mode in ["JT9", "Q65", "FT8", "FT4", "FST4", "WSPR", "JT65", "FST4W", "MSK144"]:
                mqttReporter.addWatch(mode, self._handleWSJT)
        if pm["mqtt_aircraft"]:
            for mode in ["ACARS", "ADSB", "HFDL", "VDL2", "UAT"]:
                mqttReporter.addWatch(mode, self._handleAircraft)
        if pm["mqtt_aprs"]:
            mqttReporter.addWatch("APRS", self._handleAPRS)
        if pm["mqtt_ais"]:
            mqttReporter.addWatch("AIS", self._handleAPRS)
        if pm["mqtt_sonde"]:
            mqttReporter.addWatch("SONDE", self._handleSONDE)
        if pm["mqtt_meshtastic"]:
            mqttReporter.addWatch("Meshtastic", self._handleMeshtastic)

    # Get band and timestamp of a message, if available
    def _getBandAndTime(self, data):
        band = None
        ts   = None
        if "freq" in data:
            band = Bandplan.getSharedInstance().findBand(data["freq"])
        if "timestamp" in data:
            ts = datetime.fromtimestamp(data["timestamp"] / 1000, timezone.utc)
        return band, ts

    def _handleChat(self, source, data):
        # Relay received chat messages to all connected users
        if data["state"] == "ChatMessage":
            ClientRegistry.getSharedInstance().relayChatMessage(
                data["name"] + "@" + source, data["message"]
            )

    def _handleAircraft(self, source, data):
        # Remove original data from the message
        if "data" in data:
            del data["data"]
        # Update aircraft database with the received data
        AircraftManager.getSharedInstance().update(data)

    def _handleWSJT(self, source, data):
        band, ts = self._getBandAndTime(data)
        # Put callsigns with locators on the map
        if "callsign" in data and "locator" in data:
            Map.getSharedInstance().updateLocation(
                data["callsign"], LocatorLocation(data["locator"]),
                data["mode"], band, hops=[source], timestamp=ts
            )
        # Put calls between callsigns on the map
        if "callsign" in data and "callee" in data:
            Map.getSharedInstance().updateCall(
                data["callsign"], data["callee"],
                data["mode"], band, timestamp=ts
            )

    def _handleAPRS(self, source, data):
        band, ts = self._getBandAndTime(data)
        # Put APRS/AIS marker on the map
        AprsParser.updateMap(data, band, ts)

    def _handleSONDE(self, source, data):
        band, ts = self._getBandAndTime(data)
        # Put radiosonde marker on the map
        SondeParser.updateMap(data, band, ts)

    def _handleMeshtastic(self, source, data):
        band, ts = self._getBandAndTime(data)
        # Put Meshtastic marker on the map
        MeshtasticParser.updateMap(data, band, ts)
