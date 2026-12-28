from . import Controller
from owrx.config.core import CoreConfig
from datetime import datetime, timezone
from functools import lru_cache
import mimetypes
import os
import re
import importlib.resources
from abc import ABCMeta, abstractmethod
import gzip
import hashlib

import logging

logger = logging.getLogger(__name__)


class GzipMixin(object):
    # Pass the content in compressed form, too, if it is at hand
    def send_response(
        self, content, code=200, headers=None, content_type="text/html", compressed=None, *args, **kwargs
    ):
        if content and self.zipable(content_type):
            headers = dict(headers or {}, Vary="Accept-Encoding")
            if isinstance(content, str):
                content = content.encode()
            if self.acceptsGzip():
                content = compressed or self.gzip(content)
                headers["Content-Encoding"] = "gzip"
            # Lets browsers notice, rather than keep, what did not arrive in full
            headers["Content-Length"] = len(content)
        super().send_response(content, code, headers=headers, content_type=content_type, *args, **kwargs)

    def acceptsGzip(self):
        accepted = self.request.headers.get("accept-encoding", "").split(",")
        return "gzip" in [s.strip().lower() for s in accepted]

    def zipable(self, content_type):
        types = ["application/json", "application/javascript", "text/javascript", "text/css", "text/html", "image/svg+xml"]
        return content_type in types

    def gzip(self, content):
        return gzip.compress(content)


# Browsers may keep files, but have to ask if there is a newer one
MAX_AGE = 0

# Unless the address has the version of the file, as given by addVersions()
MAX_AGE_VERSIONED = 365 * 24 * 60 * 60


@lru_cache(maxsize=256)
def _readText(files):
    contents = []
    for path, _, _ in files:
        with open(path, "rb") as f:
            contents.append(f.read())
    content = b"\n".join(contents)
    return content, gzip.compress(content), hashlib.sha256(content).hexdigest()[:16]


# Joined text of given files from htdocs, the same compressed, and its version.
# Stays in memory until one of the files changes.
def readText(names):
    files = []
    for name in names:
        path = str(importlib.resources.files("htdocs").joinpath(name))
        stat = os.stat(path)
        files.append((path, stat.st_mtime_ns, stat.st_size))
    return _readText(tuple(files))


# Add versions to the links to scripts and style sheets of a page. The version
# comes from the content, so there is never anything else to be had under it.
def addVersions(html):
    def add(match):
        folder, name = match.groups()
        try:
            names = CompiledAssetsController.profiles[name] if folder == "compiled" else [name]
            return '{}?v={}"'.format(match.group(0)[:-1], readText(names)[2])
        except (KeyError, OSError):
            return match.group(0)

    return re.sub(r'\b(?:src|href)="(?:\.\./)*(static|compiled)/([^"?]+\.(?:js|css))"', add, html)


class ModificationAwareController(Controller):
    def getLastModified(self, paths):
        return datetime.fromtimestamp(max(os.path.getmtime(p) for p in paths), timezone.utc)

    def wasModified(self, modified):
        if "If-Modified-Since" not in self.handler.headers:
            return True
        try:
            client_modified = datetime.strptime(
                self.handler.headers["If-Modified-Since"], "%a, %d %b %Y %H:%M:%S %Z"
            ).replace(tzinfo=timezone.utc)
        except ValueError:
            return True
        return modified.replace(microsecond=0) > client_modified


class AssetsController(GzipMixin, ModificationAwareController, metaclass=ABCMeta):
    def openFile(self, file):
        return open(self.getFilePath(file), "rb")

    @abstractmethod
    def getFilePath(self, file):
        pass

    def serve_file(self, file, content_type=None):
        try:
            modified = self.getLastModified([self.getFilePath(file)])

            if not self.wasModified(modified):
                self.send_response("", code=304, content_type=None)
                return

            f = self.openFile(file)
            data = f.read()
            f.close()

            if content_type is None:
                (content_type, encoding) = mimetypes.guess_type(self.getFilePath(file))
            self.send_response(data, content_type=content_type, last_modified=modified, max_age=MAX_AGE)
        except (FileNotFoundError, IsADirectoryError):
            self.send_response("file not found", code=404)

    def indexAction(self):
        filename = self.request.matches.group(1)
        self.serve_file(filename)


# Text files that come with the receiver
class TextAssetsController(GzipMixin, ModificationAwareController):
    def serve_text(self, names, content_type):
        modified = self.getLastModified([importlib.resources.files("htdocs").joinpath(n) for n in names])

        if not self.wasModified(modified):
            self.send_response("", code=304, content_type=None)
            return

        content, compressed, version = readText(names)
        versioned = self.request.query.get("v") == [version]
        self.send_response(
            content,
            compressed=compressed,
            content_type=content_type,
            last_modified=modified,
            max_age=MAX_AGE_VERSIONED if versioned else MAX_AGE,
        )


class OwrxAssetsController(TextAssetsController, AssetsController):
    def serve_file(self, file, content_type=None):
        if content_type is None:
            (content_type, encoding) = mimetypes.guess_type(file)
        if not self.zipable(content_type):
            super().serve_file(file, content_type)
            return
        try:
            self.serve_text([file], content_type)
        except (FileNotFoundError, IsADirectoryError):
            self.send_response("file not found", code=404)

    def getFilePath(self, file):
        mappedFiles = {
            "gfx/openwebrx-avatar.png": "receiver_avatar",
            "gfx/openwebrx-top-photo.jpg": "receiver_top_photo",
        }
        if file in mappedFiles and ("mapped" not in self.request.query or self.request.query["mapped"][0] != "false"):
            config = CoreConfig()
            for ext in ["png", "jpg", "webp"]:
                user_file = "{}/{}.{}".format(config.get_data_directory(), mappedFiles[file], ext)
                if os.path.exists(user_file) and os.path.isfile(user_file):
                    return user_file
        return importlib.resources.files("htdocs").joinpath(file)


class AprsSymbolsController(AssetsController):
    def __init__(self, handler, request, options):
        path = CoreConfig().get_aprs_symbols_path()
        if not path.endswith("/"):
            path += "/"
        self.path = path
        super().__init__(handler, request, options)

    def getFilePath(self, file):
        return self.path + file


class CompiledAssetsController(TextAssetsController):
    profiles = {
        "receiver.js": [
            "lib/chroma.min.js",
            "openwebrx.js",
            "lib/jquery-3.7.1.min.js",
            "lib/jquery.nanoscroller.min.js",
            "lib/Header.js",
            "lib/Demodulator.js",
            "lib/DemodulatorPanel.js",
            "lib/BookmarkLocalStorage.js",
            "lib/BookmarkBar.js",
            "lib/BookmarkDialog.js",
            "lib/AudioEngine.js",
            "lib/ProgressBar.js",
            "lib/Measurement.js",
            "lib/FrequencyDisplay.js",
            "lib/MessagePanel.js",
            "lib/Js8Threads.js",
            "lib/Modes.js",
            "lib/MetaPanel.js",
            "lib/Waterfall.js",
            "lib/Shortcuts.js",
            "lib/Bandplan.js",
            "lib/Spectrum.js",
            "lib/WakeLock.js",
            "lib/Scanner.js",
            "lib/Plugins.js",
            "lib/Lookup.js",
            "lib/Utils.js",
            "lib/Clock.js",
            "lib/Chat.js",
            "lib/SoundTurn.js",
            "lib/UI.js",
            "lib/Palette.js",
            "lib/Output.js",
            "lib/SignalTag.js",
            "lib/CommandMenu.js",
            "lib/Mobile.js",
            "plugins.js",
        ],
        "map-google.js": [
            "lib/jquery-3.7.1.min.js",
            "lib/chroma.min.js",
            "lib/Header.js",
            "lib/MapCalls.js",
            "lib/MapLocators.js",
            "lib/MapMarkers.js",
            "lib/MapManager.js",
            "lib/Plugins.js",
            "lib/Lookup.js",
            "lib/Utils.js",
            "lib/Clock.js",
            "map-google.js",
        ],
        "map-leaflet.js": [
            "lib/jquery-3.7.1.min.js",
            "lib/chroma.min.js",
            "lib/Header.js",
            "lib/MapCalls.js",
            "lib/MapLocators.js",
            "lib/MapMarkers.js",
            "lib/MapManager.js",
            "lib/Plugins.js",
            "lib/Lookup.js",
            "lib/Utils.js",
            "lib/Clock.js",
            "map-leaflet.js",
        ],
        "settings.js": [
            "lib/jquery-3.7.1.min.js",
            "lib/bootstrap.bundle.min.js",
            "lib/location-picker.min.js",
            "lib/Header.js",
            "lib/settings/MapInput.js",
            "lib/settings/ImageUpload.js",
            "lib/BookmarkLocalStorage.js",
            "lib/settings/BookmarkTable.js",
            "lib/settings/WsjtDecodingDepthsInput.js",
            "lib/settings/WaterfallDropdown.js",
            "lib/settings/GainInput.js",
            "lib/settings/OptionalSection.js",
            "lib/settings/SchedulerInput.js",
            "lib/settings/ExponentialInput.js",
            "lib/settings/LogMessages.js",
            "lib/settings/ClientList.js",
            "lib/settings/Profiles.js",
            "settings.js",
        ],
    }

    def indexAction(self):
        profileName = self.request.matches.group(1)
        if profileName not in CompiledAssetsController.profiles:
            self.send_response("profile not found", code=404)
            return

        (content_type, encoding) = mimetypes.guess_type(profileName)
        self.serve_text(CompiledAssetsController.profiles[profileName], content_type)
