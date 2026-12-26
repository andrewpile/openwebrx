from owrx.storage import Storage, DataRecorder
from csdr.module import ThreadModule
from pycsdr.types import Format
from datetime import datetime, timezone
from abc import ABCMeta, abstractmethod
import pickle

import logging

logger = logging.getLogger(__name__)


# Parses a stream of BMP images and messages in brackets
class BitmapParser(DataRecorder, ThreadModule, metaclass=ABCMeta):
    def __init__(self, mode: str, service: bool = False, **kwargs):
        self.mode    = mode
        self.service = service
        self.data    = bytearray(b'')
        self.width   = 0
        self.height  = 0
        self.line    = 0
        DataRecorder.__init__(self, mode.upper(), ".bmp", **kwargs)
        ThreadModule.__init__(self)

    def getInputFormat(self) -> Format:
        return Format.CHAR

    def getOutputFormat(self) -> Format:
        return Format.CHAR

    def myName(self) -> str:
        return "%s%s" % (
            "Service" if self.service else "Client",
            " at %dkHz" % (self.frequency // 1000) if self.frequency>0 else ""
        )

    def run(self):
        logger.debug("%s starting..." % self.myName())
        # Run while there is input data
        while self.doRun:
            # Read input data
            inp = self.reader.read()
            # Terminate if no input data
            if inp is None:
                self.doRun = False
                break
            # Add read data to the buffer
            self.data = self.data + inp.tobytes()
            # Process buffer contents
            out = self.process()
            # Keep processing while there is input to parse
            while out is not None:
                if len(out)>0:
                    self.writer.write(pickle.dumps(out))
                out = self.process()
        # Done with whatever we are decoding
        logger.debug("%s exiting..." % self.myName())
        self.finishFrame()

    # Parse some of the data. Returns None once there is nothing left to parse.
    def process(self):
        try:
            return self.parseData()
        except Exception as e:
            logger.debug("%s: Exception parsing: %s" % (self.myName(), str(e)))
            return None

    @abstractmethod
    def parseData(self):
        pass

    # Done with the image
    @abstractmethod
    def finishFrame(self):
        pass

    # Compose result, empty when running as a service
    def makeOutput(self, **values):
        return {} if self.service else { "mode": self.mode, **values }

    # Parse a message starting with " [", up to the closing bracket if it
    # comes before given position
    def parseMessage(self, end: int):
        pc = self.data.find(b']', 0, end)
        if pc < 0:
            return None
        # Extract message contents
        msg = self.data[2:pc].decode("utf-8", "replace")
        # Remove parsed data
        del self.data[0:pc+1]
        # Log message
        logger.debug("%s says [%s]" % (self.myName(), msg))
        return self.makeOutput(message=msg, frequency=self.frequency)

    # Get image size from the BMP header
    def parseSize(self):
        self.width  = int.from_bytes(self.data[18:22], "little")
        # BMP height value is negative
        self.height = 0x100000000 - int.from_bytes(self.data[22:26], "little")
        self.line   = 0

    # Start receiving an image. Additional values become a part of the result.
    def startFrame(self, headerSize: int, modeName: str, **values):
        # Find mode name and time
        timeStamp = datetime.now(timezone.utc).strftime("%H:%M:%S")
        fileName  = Storage.makeFileName(self.filePfx + "-{0}", self.frequency)
        logger.debug("%s receiving %dx%d %s frame as '%s'." % (
            self.myName(), self.width, self.height,
            modeName, fileName
        ))
        # If running as a service...
        if self.service:
            # Create a new image file and write BMP header
            self.newFile(fileName + ".bmp")
            self.writeFile(self.data[0:headerSize])
        # Remove parsed data
        del self.data[0:headerSize]
        return self.makeOutput(
            width     = self.width,
            height    = self.height,
            timestamp = timeStamp,
            filename  = fileName,
            frequency = self.frequency,
            **values
        )
