from .receiverid import ReceiverIdController
from owrx.version import openwebrx_version
from owrx.sdr import SdrService
from owrx.config import Config
from owrx.jsons import Encoder
import importlib.resources
import json
import os
import zlib

import logging

logger = logging.getLogger(__name__)


class StatusController(ReceiverIdController):
    def getProfileStats(self, profile):
        return {
            "name": profile["name"],
            "center_freq": profile["center_freq"],
            "sample_rate": profile["samp_rate"],
        }

    def getReceiverStats(self, receiver):
        stats = {
            "name": receiver.getName(),
            # TODO would be better to have types from the config here
            "type": type(receiver).__name__,
            "profiles": [self.getProfileStats(p) for p in receiver.getProfiles().values()],
        }
        return stats

    # Changes whenever any of the page's files does
    def getPageVersion(self):
        files = [
            (path, name, os.path.getmtime(os.path.join(path, name)))
            for path, _, names in os.walk(str(importlib.resources.files("htdocs")))
            for name in names
            # Installations may have links to files that nobody made
            if os.path.exists(os.path.join(path, name))
        ]
        return zlib.crc32(repr(sorted(files)).encode())

    def indexAction(self):
        pm = Config.get()
        status = {
            "receiver": {
                "name": pm["receiver_name"],
                "admin": pm["receiver_admin"],
                "gps": pm["receiver_gps"],
                "asl": pm["receiver_asl"],
                "location": pm["receiver_location"],
            },
            "max_clients": pm["max_clients"],
            "version": openwebrx_version,
            "page": self.getPageVersion(),
            "sdrs": [self.getReceiverStats(r) for r in SdrService.getActiveSources().values()],
        }
        self.send_response(json.dumps(status, cls=Encoder), content_type="application/json")
